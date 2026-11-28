from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from tickets.models import Ticket

User = get_user_model()


class TicketAnalyticsSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        queryset = Ticket.objects.all()
        if user.is_employee:
            queryset = queryset.filter(created_by=user)

        status_counts = {
            row["status"]: row["count"]
            for row in queryset.values("status").annotate(count=Count("id"))
        }
        priority_counts = {
            row["priority"]: row["count"]
            for row in queryset.values("priority").annotate(count=Count("id"))
        }

        by_status = {choice.value: status_counts.get(choice.value, 0) for choice in Ticket.Status}
        by_priority = {choice.value: priority_counts.get(choice.value, 0) for choice in Ticket.Priority}

        payload = {
            "total_tickets": queryset.count(),
            "by_status": by_status,
            "by_priority": by_priority,
        }

        if user.is_agent or user.is_admin:
            agent_workload = (
                User.objects.filter(role__in=[User.Role.AGENT, User.Role.ADMIN])
                .annotate(
                    assigned_total=Count("assigned_tickets", distinct=True),
                    open_count=Count(
                        "assigned_tickets",
                        filter=Q(assigned_tickets__status=Ticket.Status.OPEN),
                        distinct=True,
                    ),
                    in_progress_count=Count(
                        "assigned_tickets",
                        filter=Q(assigned_tickets__status=Ticket.Status.IN_PROGRESS),
                        distinct=True,
                    ),
                    resolved_count=Count(
                        "assigned_tickets",
                        filter=Q(assigned_tickets__status=Ticket.Status.RESOLVED),
                        distinct=True,
                    ),
                )
                .values(
                    "id",
                    "username",
                    "role",
                    "assigned_total",
                    "open_count",
                    "in_progress_count",
                    "resolved_count",
                )
                .order_by("username")
            )
            payload["agent_workload"] = list(agent_workload)

        return Response(payload)
