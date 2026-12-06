from rest_framework import permissions

class IsDataProtectionOfficer(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'DPO'

class IsCountyOfficer(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'COUNTY_OFFICER'

    def has_object_permission(self, request, view, obj):
        return getattr(obj, 'county_code', None) == request.user.county_code

class IsAnalystOrAbove(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in [
            'ANALYST', 'DPO', 'ADMIN'
        ]

class IsAuditor(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'AUDITOR'