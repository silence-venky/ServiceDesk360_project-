from django.contrib import admin
from .models import Ticket, TicketAssignment, TicketComment, TicketStatusHistory


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "priority", "status", "created_by", "assigned_to", "created_at")
    list_filter = ("status", "priority", "created_at")
    search_fields = ("title", "description", "created_by__username", "assigned_to__username")


@admin.register(TicketComment)
class TicketCommentAdmin(admin.ModelAdmin):
    list_display = ("id", "ticket", "author", "is_internal", "created_at")
    list_filter = ("is_internal", "created_at")


@admin.register(TicketAssignment)
class TicketAssignmentAdmin(admin.ModelAdmin):
    list_display = ("id", "ticket", "assigned_by", "assigned_to", "assigned_at")


@admin.register(TicketStatusHistory)
class TicketStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ("id", "ticket", "changed_by", "from_status", "to_status", "changed_at")