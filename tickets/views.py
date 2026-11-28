import csv
from django.http import HttpResponse

from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import render
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Ticket, TicketComment
from .notifications import (
    notify_ticket_assigned,
    notify_ticket_created,
    notify_ticket_status_changed,
)
from .permissions import CanAssignOrManageTicket, TicketAccessPermission
from .serializers import (
    TicketAssignSerializer,
    TicketCommentSerializer,
    TicketSerializer,
    TicketStatusUpdateSerializer,
)


def dashboard_view(request):
    return render(request, "index.html")


class TicketViewSet(viewsets.ModelViewSet):
    serializer_class = TicketSerializer
    permission_classes = [IsAuthenticated, TicketAccessPermission]
    filterset_fields = ["status", "priority", "assigned_to"]
    search_fields = ["title", "description"]
    ordering_fields = ["created_at", "updated_at", "priority", "status"]
    ordering = ["-created_at"]

    def get_queryset(self):
        user = self.request.user
        base_qs = Ticket.objects.select_related("created_by", "assigned_to").prefetch_related(
            "comments__author",
            "assignment_history__assigned_by",
            "assignment_history__assigned_to",
            "status_history__changed_by",
        )
        if user.is_admin or user.is_agent:
            return base_qs
        return base_qs.filter(created_by=user)

    def perform_create(self, serializer):
        assignee = serializer.validated_data.get("assigned_to")
        ticket = serializer.save(created_by=self.request.user, assigned_to=None)
        if assignee is not None:
            ticket.assign_to(assignee=assignee, actor=self.request.user, reason="Initial assignment")
            notify_ticket_assigned(ticket, self.request.user)
        notify_ticket_created(ticket)

    @action(
        detail=True,
        methods=["post"],
        url_path="status",
        permission_classes=[IsAuthenticated, TicketAccessPermission, CanAssignOrManageTicket],
    )
    def change_status(self, request, pk=None):
        ticket = self.get_object()
        serializer = TicketStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        old_status = ticket.status
        new_status = serializer.validated_data["status"]
        note = serializer.validated_data.get("note", "")

        try:
            ticket.transition_status(new_status=new_status, actor=request.user, note=note)
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages}, status=status.HTTP_400_BAD_REQUEST)

        if ticket.status != old_status:
            notify_ticket_status_changed(ticket, old_status, ticket.status, request.user)

        return Response(TicketSerializer(ticket, context={"request": request}).data)

    @action(
        detail=True,
        methods=["post"],
        url_path="assign",
        permission_classes=[IsAuthenticated, TicketAccessPermission, CanAssignOrManageTicket],
    )
    def assign(self, request, pk=None):
        ticket = self.get_object()
        serializer = TicketAssignSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        assignee = serializer.validated_data["assigned_to_id"]
        reason = serializer.validated_data.get("reason", "")

        ticket.assign_to(assignee=assignee, actor=request.user, reason=reason)
        if assignee is not None:
            notify_ticket_assigned(ticket, request.user)

        return Response(TicketSerializer(ticket, context={"request": request}).data)

    @action(detail=True, methods=["post"], url_path="comments")
    def add_comment(self, request, pk=None):
        ticket = self.get_object()
        serializer = TicketCommentSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        comment = TicketComment.objects.create(
            ticket=ticket,
            author=request.user,
            body=serializer.validated_data["body"],
            is_internal=serializer.validated_data.get("is_internal", False),
        )
        return Response(
            TicketCommentSerializer(comment, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )
    @action(detail=False, methods=["get"], url_path="export")
    def export_csv(self, request):
        queryset = self.filter_queryset(self.get_queryset())

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="servicedesk360_tickets.csv"'

        writer = csv.writer(response)
        writer.writerow([
            "ID",
            "Title",
            "Priority",
            "Status",
            "Created By",
            "Assigned To",
            "Created At",
            "Updated At",
        ])

        for ticket in queryset:
            writer.writerow([
                ticket.id,
                ticket.title,
                ticket.priority,
                ticket.status,
                ticket.created_by.username,
                ticket.assigned_to.username if ticket.assigned_to else "",
                ticket.created_at.isoformat(),
                ticket.updated_at.isoformat(),
            ])

        return response