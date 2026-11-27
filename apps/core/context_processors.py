from django.conf import settings

from .models import OrganisationSettings


def org_settings(request):
    org = OrganisationSettings.load()
    return {"org": org, "VENDOR_LOCAL": settings.VENDOR_LOCAL}
