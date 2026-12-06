from django.utils.deprecation import MiddlewareMixin
from .models import AccessAuditLog


class AuditMiddleware(MiddlewareMixin):
    """
    Automatically logs sensitive API requests.
    Only logs paths that match known sensitive prefixes.
    """
    SENSITIVE_PREFIXES = (
        '/api/v1/beneficiaries/',
        '/api/v1/vault/',
        '/api/v1/consent/',
        '/api/v1/cooperatives/',
        '/api/v1/interventions/',
        '/api/v1/agtechs/',
        '/api/v1/advisories/',
        '/api/v1/callcenter/',
        '/api/v1/reports/',
    )

    def process_response(self, request, response):
        if not self._should_log(request):
            return response

        try:
            user = request.user if request.user.is_authenticated else None
            AccessAuditLog.objects.create(
                actor_email=user.email if user else 'anonymous',
                actor_role=user.role if user else '',
                action=self._infer_action(request.method),
                resource_type=self._infer_resource(request.path),
                sensitivity=self._infer_sensitivity(request.path),
                request_path=request.path,
                request_method=request.method,
                response_status=response.status_code,
                ip_address=self._get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')[:255],
            )
        except Exception:
            # Never let audit failures break the API
            pass
        return response

    def _should_log(self, request):
        if request.method not in ('GET', 'POST', 'PUT', 'PATCH', 'DELETE'):
            return False
        return any(request.path.startswith(p) for p in self.SENSITIVE_PREFIXES)

    def _infer_action(self, method):
        return {
            'GET': 'VIEW', 'POST': 'CREATE', 'PUT': 'UPDATE',
            'PATCH': 'UPDATE', 'DELETE': 'DELETE',
        }.get(method, 'VIEW')

    def _infer_resource(self, path):
        parts = [p for p in path.split('/') if p and p != 'api' and not p.startswith('v')]
        return parts[1] if len(parts) > 1 else 'unknown'

    def _infer_sensitivity(self, path):
        if '/vault/' in path or '/consent/' in path:
            return 'CRITICAL'
        if '/beneficiaries/' in path or '/reports/' in path:
            return 'HIGH'
        return 'MEDIUM'

    def _get_client_ip(self, request):
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        if xff:
            return xff.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR')