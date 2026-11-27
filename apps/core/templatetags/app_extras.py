import json

from django import template
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def safe_json(value):
    return mark_safe(json.dumps(value, cls=DjangoJSONEncoder))


@register.filter
def changes_json(value):
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return {}

BADGE_CLASSES = {
    "Low": "badge-rating badge-low",
    "Medium": "badge-rating badge-medium",
    "High": "badge-rating badge-high",
    "Critical": "badge-rating badge-critical",
}

STATUS_CLASSES = {
    "Open": "badge-status status-open",
    "In Progress": "badge-status status-inprogress",
    "Monitoring": "badge-status status-monitoring",
    "Accepted": "badge-status status-accepted",
    "Closed": "badge-status status-closed",
    "Not Started": "badge-status status-open",
    "On Hold": "badge-status status-monitoring",
    "Completed": "badge-status status-closed",
    "Implemented": "badge-status status-closed",
    "Partially Implemented": "badge-status status-inprogress",
    "Planned": "badge-status status-open",
    "In Design": "badge-status status-inprogress",
    "Not Implemented": "badge-status status-open",
    "Active": "badge-status status-closed",
    "Planned Replacement": "badge-status status-monitoring",
    "End of Life": "badge-status status-accepted",
    "Retired": "badge-status status-closed",
}

PRIORITY_CLASSES = {
    "Critical": "badge-rating badge-critical",
    "High": "badge-rating badge-high",
    "Medium": "badge-rating badge-medium",
    "Low": "badge-rating badge-low",
}


@register.filter
def badge_class(value):
    return BADGE_CLASSES.get(value, "badge-status status-open")


@register.filter
def status_class(value):
    return STATUS_CLASSES.get(value, "badge-status status-open")


@register.filter
def priority_class(value):
    return PRIORITY_CLASSES.get(value, "badge-status status-open")


@register.filter
def qs_merge(querydict, extra):
    """Merge a QueryDict with 'key=value' extra params for pagination links."""
    params = querydict.copy()
    for part in str(extra).split("&"):
        if "=" in part:
            k, v = part.split("=", 1)
            params[k] = v
    return params.urlencode()


@register.simple_tag
def querystring(request, **kwargs):
    params = request.GET.copy()
    for k, v in kwargs.items():
        params[k] = v
    return params.urlencode()
