import time
from django.conf import settings
from django.http import HttpResponse
from django.utils.deprecation import MiddlewareMixin
from django.core.cache import cache


class RateLimitMiddleware(MiddlewareMixin):
    
    def __call__(self, request):
        if not getattr(settings, 'RATELIMIT_ENABLE', True) or not request.path.startswith('/api/'):
            return self.get_response(request)

        ip = request.META.get('REMOTE_ADDR', 'unknown')
        endpoint = request.path
        key = f"ratelimit:{ip}:{endpoint}"
        now = time.time()

        # Get existing request timestamps from cache
        request_times = cache.get(key, [])

        # Clean old requests (older than 5 minutes)
        request_times = [ts for ts in request_times if now - ts < 300]

        # Check rate limit (100 requests per 5 minutes per endpoint per IP)
        if len(request_times) >= 100:
            return HttpResponse(
                '{"error": "Rate limit exceeded."}',
                status=429,
                content_type='application/json'
            )

        # Add current request and save back to cache (expire after 5 minutes)
        request_times.append(now)
        cache.set(key, request_times, timeout=300)

        return self.get_response(request)