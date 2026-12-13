from functools import wraps
from secrets import compare_digest

from django.conf import settings
from django.http import JsonResponse


def require_api_key(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        api_key = request.headers.get('X-API-KEY', '')

        if not api_key or not compare_digest(
            api_key.encode(),
            settings.YAQEEN_API_KEY.encode()
        ):
            return JsonResponse(
                {'error': 'Unauthorized'},
                status=401
            )

        return view_func(request, *args, **kwargs)

    return wrapper