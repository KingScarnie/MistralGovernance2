from datetime import timedelta

from django.utils import timezone

from apps.actions.models import RemediationAction
from apps.controls.models import Control
from apps.core.models import record_audit
from apps.risks.models import Risk

from .base import BaseDataTestCase


class ScoringTests(BaseDataTestCase):
    def test_score_is_likelihood_times_impact(self):
        risk = Risk.objects.create(
            title="Phishing compromise", description="d", category=self.category,
            subcategory=self.subcategory, likelihood=4, impact=5, owner=self.admin,
        )
        self.assertEqual(risk.inherent_score, 20)
        self.assertEqual(risk.inherent_rating, "Critical")
        self.assertEqual(risk.risk_id, "IT-001")

    def test_residual_mirrors_inherent_when_blank(self):
        risk = Risk.objects.create(
            title="Mirror test", description="d", category=self.category,
            likelihood=3, impact=3, owner=self.admin,
        )
        self.assertEqual((risk.residual_likelihood, risk.residual_impact), (3, 3))
        self.assertEqual(risk.residual_score, 9)
        self.assertEqual(risk.residual_rating, "Medium")

    def test_threshold_reconfiguration_rerates(self):
        risk = Risk.objects.create(
            title="Re-rate test", description="d", category=self.category,
            likelihood=3, impact=2, owner=self.admin,
        )
        self.assertEqual(risk.residual_rating, "Medium")
        self.org.threshold_low_max = 6
        self.org.threshold_medium_max = 10
        self.org.threshold_high_max = 15
        self.org.save()
        risk.save(recalculate=True)
        self.assertEqual(risk.residual_rating, "Low")

    def test_risk_ids_increment(self):
        for i in range(3):
            Risk.objects.create(
                title=f"Risk {i}", description="d", category=self.category,
                likelihood=1, impact=1, owner=self.admin,
            )
        ids = list(Risk.objects.values_list("risk_id", flat=True))
        self.assertEqual(ids, ["IT-001", "IT-002", "IT-003"])


class ControlTests(BaseDataTestCase):
    def test_control_ids_and_risk_link(self):
        control = Control.objects.create(name="EDR", owner=self.admin)
        risk = Risk.objects.create(
            title="R", description="d", category=self.category,
            likelihood=4, impact=4, owner=self.admin,
        )
        risk.controls.add(control)
        self.assertEqual(control.control_id, "CTL-001")
        self.assertEqual(control.risks.first(), risk)


class ActionTests(BaseDataTestCase):
    def make_action(self, **overrides):
        risk = Risk.objects.create(
            title="Parent risk", description="d", category=self.category,
            likelihood=3, impact=4, owner=self.admin,
        )
        data = dict(risk=risk, description="Deploy EDR", owner=self.admin, due_date=timezone.localdate())
        data.update(overrides)
        return RemediationAction.objects.create(**data)

    def test_overdue_flag(self):
        overdue = self.make_action(due_date=timezone.localdate() - timedelta(days=2))
        future = self.make_action(due_date=timezone.localdate() + timedelta(days=5))
        completed = self.make_action(
            due_date=timezone.localdate() - timedelta(days=9), status="Completed", progress=100,
        )
        self.assertTrue(overdue.is_overdue)
        self.assertFalse(future.is_overdue)
        self.assertFalse(completed.is_overdue)

    def test_completion_sets_date_and_progress(self):
        action = self.make_action(status="Completed", progress=70)
        self.assertEqual(action.progress, 100)
        self.assertIsNotNone(action.completion_date)

    def test_audit_trail_written(self):
        from apps.core.models import AuditLog

        action = self.make_action()
        record_audit(action, self.admin, "create")
        self.assertTrue(AuditLog.objects.filter(model_name="RemediationAction", action="create").exists())
