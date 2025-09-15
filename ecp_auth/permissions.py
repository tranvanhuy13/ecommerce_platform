from rest_framework.permissions import BasePermission
class IsCustomer(BasePermission):
    """
    Custom permission to only allow users with the 'Customer' role.
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.groups.filter(name="Customer").exists()

class IsVendor(BasePermission):
    """
    Custom permission to only allow users with the 'Vendor' role.
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.groups.filter(name="Vendor").exists()

class IsAdminOrReadOnly(BasePermission):
    """
    Custom permission to only allow admins to edit objects, others can only read.
    """

    def has_permission(self, request, view):
        # Read permissions are allowed to any request
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        # Write permissions are only allowed to admin users
        return request.user and request.user.is_staff


class IsOwnerOrAdmin(BasePermission):
    """
    Custom permission to only allow owners of an object or admins to edit it.
    """

    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        # Write permissions are only allowed to the owner or admin
        return obj.user == request.user or request.user.is_staff

class IsAdmin(BasePermission):
    """
    Custom permission to only allow admin users.
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_staff