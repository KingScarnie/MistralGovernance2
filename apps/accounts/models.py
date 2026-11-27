from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user with a simple role used for role-based access control.

    The role field keeps RBAC self-contained and portable. A future Entra ID
    (Azure AD / Microsoft Entra) integration can map group membership onto
    these roles at login time without schema changes.
    """

    class Roles(models.TextChoices):
        ADMINISTRATOR = "administrator", "Administrator"
        STANDARD = "standard", "Standard user"

    role = models.CharField(max_length=20, choices=Roles.choices, default=Roles.STANDARD)

    class Meta:
        ordering = ["username"]

    @property
    def is_administrator(self):
        return self.role == self.Roles.ADMINISTRATOR or self.is_superuser

    def __str__(self):
        return self.get_full_name() or self.get_username()
