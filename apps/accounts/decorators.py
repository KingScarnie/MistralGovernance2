from functools import wraps

from django.contrib.auth.views import redirect_to_login


def admin_required(view):
    """Allow only administrators; standard users get a 403 page."""

    @wraps(view)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not request.user.is_administrator:
            from django.core.exceptions import PermissionDenied

            raise PermissionDenied
        return view(request, *args, **kwargs)

    return _wrapped
