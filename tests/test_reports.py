from datetime import timedelta

from django.utils import timezone

from apps.actions.models import RemediationAction
from apps.risks.models import Risk

from .base import BaseDataTestCase


class ReportTests(BaseDataTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.risk = Risk.objects.create(
            title="Ransomware exposure", description="d", category=cls.category,
            subcategory=cls.subcategory, likelihood=4, impact=5,
            residual_likelihood=2, residual_impact=4,
            owner=cls.admin, treatment="Mitigate", status="In Progress",
            review_frequency="Quarterly", next_review_date=timezone.localdate() + timedelta(days=7),
        )
        RemediationAction.objects.create(
            risk=cls.risk, description="Patch appliance", owner=cls.standard,
            priority="Critical", status="In Progress", progress=40,
            due_date=timezone.localdate() - timedelta(days=3),
        )

    def setUp(self):
        self.client.force_login(self.admin)

    def test_all_report_pages_render(self):
        for url in (
            "/reports/", "/reports/executive-summary/", "/reports/heatmap/",
            "/reports/by-category/", "/reports/critical-high/",
            "/reports/overdue-actions/", "/reports/inherent-residual/",
        ):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_pdf_report(self):
        response = self.client.get("/reports/executive-summary.pdf")
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))

    def test_csv_reports(self):
        response = self.client.get("/reports/overdue-actions.csv")
        self.assertIn(b"Patch appliance", response.content)
        response = self.client.get("/reports/by-category.csv")
        self.assertIn(b"Cybersecurity", response.content)

    def test_dashboard_counts_live_data(self):
        page = self.client.get("/").content.decode()
        self.assertIn("Total risks", page)
        self.assertIn("Ransomware exposure", page)
        self.assertIn("Overdue", page)


class SettingsTests(BaseDataTestCase):
    def setUp(self):
        self.client.force_login(self.admin)

    def test_threshold_change_rerates_all_risks(self):
        risk = Risk.objects.create(
            title="Threshold test", description="d", category=self.category,
            likelihood=3, impact=2, owner=self.admin,
        )
        self.assertEqual(risk.residual_rating, "Medium")
        response = self.client.post("/settings/", {
            "org_name": "Acme Ltd", "org_unit": "IT", "risk_id_prefix": "ACME",
            "threshold_low_max": "6", "threshold_medium_max": "10", "threshold_high_max": "15",
        })
        self.assertEqual(response.status_code, 302)
        risk.refresh_from_db()
        self.assertEqual(risk.residual_rating, "Low")
        new_risk = Risk.objects.create(
            title="Prefix test", description="d", category=self.category,
            likelihood=1, impact=1, owner=self.admin,
        )
        self.assertTrue(new_risk.risk_id.startswith("ACME-"))
