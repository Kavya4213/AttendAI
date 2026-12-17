import logging
import time
import uuid


logger = logging.getLogger("attendance.requests")


class RequestLoggingMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        request_id = uuid.uuid4().hex
        start = time.perf_counter()

        response = self.get_response(request)

        duration = (
            time.perf_counter() - start
        ) * 1000

        match = request.resolver_match

        route = (
            match.url_name
            if match and match.url_name
            else "unresolved"
        )

        logger.info(
            "request_id=%s method=%s route=%s "
            "status=%s duration_ms=%.2f",
            request_id,
            request.method,
            route,
            response.status_code,
            duration,
        )

        response["X-Request-ID"] = request_id

        return response
        