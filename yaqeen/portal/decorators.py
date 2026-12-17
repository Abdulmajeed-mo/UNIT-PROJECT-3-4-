from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

# يمنع المستخدمين العاديين من الدخول إلى البوابة
def admin_required(view_func):

    @login_required
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not request.user.is_superuser:
            raise PermissionDenied

        return view_func(request, *args, **kwargs)

    return wrapper