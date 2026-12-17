import logging
from time import perf_counter

from django.db import DatabaseError

from .models import ApiRequestLog


logger = logging.getLogger(__name__)




# ذا ميدل وير لتسجيل الطلبات 
class ApiLoggingMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start_time = perf_counter()

        response = self.get_response(request)

        if request.path.startswith('/api/v1/'):
            duration = int((perf_counter() - start_time) * 1000)

            route = request.resolver_match
            endpoint = route.route if route else 'Unknown API endpoint'

            try:
                ApiRequestLog.objects.create(
                    endpoint=endpoint[:200],
                    method=request.method[:10],
                    status_code=response.status_code,
                    duration_ms=duration
                )

            except DatabaseError:
                logger.warning('Unable to save API request log.')

        return response