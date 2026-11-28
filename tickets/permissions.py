from rest_framework import permissions


class TicketAccessPermission(permissions.BasePermission):
    """
    - Admins and Agents can access any ticket object.
    - Employees can only access tickets they created.
    """

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_admin or user.is_agent:
            return True
        if user.is_employee:
            return obj.created_by_id == user.id
        return False


class CanAssignOrManageTicket(permissions.BasePermission):
    """
    Only Agents and Admins can assign tickets or change operational status.
    """

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and (user.is_agent or user.is_admin))

    def has_object_permission(self, request, view, obj):
        return self.has_permission(request, view)