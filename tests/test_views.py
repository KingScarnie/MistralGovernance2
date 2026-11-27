from apps.risks.models import Risk

from .base import BaseDataTestCase


class AuthTests(BaseDataTestCase):
    def test_dashboard_requires_login(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("accounts/login", response.url)

    def test_login_redirects_to_dashboard(self):
        self.client.force_login(self.standard)
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_standard_user_cannot_access_admin_pages(self):
        self.client.force_login(self.standard)
        for url in ("/settings/", "/settings/users/", "/settings/audit-log/", "/risks/1/delete/"):
            self.assertEqual(self.client.get(url).status_code, 403, url)

    def test_admin_can_access_admin_pages(self):
        self.client.force_login(self.admin)
        for url in ("/settings/", "/settings/users/", "/settings/audit-log/"):
            self.assertEqual(self.client.get(url).status_code, 200, url)


class RiskViewTests(BaseDataTestCase):
    def create_risk(self, **overrides):
        data = dict(
            title="Unpatched VPN appliance", description="Critical CVE pending.",
            category=self.category, subcategory=self.subcategory,
            date_identified="2025-01-10", likelihood=4, impact=5,
            residual_likelihood=3, residual_impact=4,
            owner=self.admin, treatment="Mitigate", status="Open",
            review_frequency="Quarterly",
        )
        data.update(overrides)
        return Risk.objects.create(**data)

    def test_register_lists_and_filters(self):
        self.create_risk()
        self.create_risk(title="Minor printer issue", likelihood=1, impact=1, residual_likelihood=None, residual_impact=None)
        self.client.force_login(self.admin)
        page = self.client.get("/risks/").content.decode()
        self.assertIn("Unpatched VPN appliance", page)
        filtered = self.client.get("/risks/?rating=High").content.decode()
        self.assertIn("Unpatched VPN appliance", filtered)
        self.assertNotIn("Minor printer issue", filtered)
        search = self.client.get("/risks/?q=printer").content.decode()
        self.assertIn("Minor printer issue", search)
        self.assertNotIn("Unpatched VPN appliance", search)

    def test_create_via_form_assigns_id_and_scores(self):
        self.client.force_login(self.admin)
        response = self.client.post("/risks/new/", {
            "title": "Form created risk", "description": "d", "category": self.category.pk,
            "date_identified": "2025-02-01", "likelihood": "3", "impact": "4",
            "residual_likelihood": "", "residual_impact": "",
            "owner": self.admin.pk, "treatment": "Mitigate", "status": "Open",
            "review_frequency": "Quarterly",
        })
        self.assertEqual(response.status_code, 302)
        risk = Risk.objects.get(title="Form created risk")
        self.assertEqual(risk.risk_id, "IT-001")
        self.assertEqual((risk.inherent_score, risk.residual_score), (12, 12))
        self.assertEqual(risk.created_by, self.admin)

    def test_edit_updates_audit_history(self):
        risk = self.create_risk()
        self.client.force_login(self.admin)
        self.client.post(f"/risks/{risk.pk}/edit/", {
            "title": risk.title, "description": risk.description,
            "category": self.category.pk, "subcategory": self.subcategory.pk,
            "date_identified": "2025-01-10", "likelihood": "4", "impact": "5",
            "residual_likelihood": "2", "residual_impact": "2",
            "owner": self.admin.pk, "treatment": "Mitigate", "status": "In Progress",
            "review_frequency": "Quarterly",
        })
        risk.refresh_from_db()
        self.assertEqual(risk.status, "In Progress")
        self.assertEqual(risk.residual_score, 4)
        detail = self.client.get(f"/risks/{risk.pk}/").content.decode()
        self.assertIn("status", detail)  # change rendered in audit table

    def test_delete_by_admin(self):
        risk = self.create_risk()
        self.client.force_login(self.admin)
        response = self.client.post(f"/risks/{risk.pk}/delete/")
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Risk.objects.filter(pk=risk.pk).exists())

    def test_exports(self):
        self.create_risk()
        self.client.force_login(self.admin)
        csv = self.client.get("/risks/export/csv/")
        self.assertEqual(csv["Content-Type"].split(";")[0], "text/csv")
        self.assertIn(b"IT-001", csv.content)
        xlsx = self.client.get("/risks/export/xlsx/")
        self.assertIn("spreadsheetml", xlsx["Content-Type"])
        self.assertGreater(len(xlsx.content), 4000)

    def test_htmx_returns_partial(self):
        self.create_risk()
        self.client.force_login(self.admin)
        response = self.client.get("/risks/", HTTP_HX_REQUEST="true")
        self.assertTemplateUsed(response, "risks/partials/risk_table.html")
