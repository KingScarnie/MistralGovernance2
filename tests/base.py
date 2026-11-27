from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.core.models import OrganisationSettings, RiskCategory, RiskSubcategory

User = get_user_model()


class BaseDataTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = OrganisationSettings.load()
        cls.admin = User.objects.create_user(
            username="admin", password="test-pass-123", role="administrator", is_superuser=True,
        )
        cls.standard = User.objects.create_user(username="staff", password="test-pass-123")
        cls.category = RiskCategory.objects.create(name="Cybersecurity", colour="#dc2626")
        cls.subcategory = RiskSubcategory.objects.create(category=cls.category, name="Phishing")
