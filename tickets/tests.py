from django.contrib.auth import get_user_model
from django.core import mail
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from tickets.models import Ticket, TicketAssignment, TicketStatusHistory

User = get_user_model()


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class TicketAPITests(APITestCase):
    def setUp(self):
        self.employee_a = User.objects.create_user(
            username="emp_a",
            email="emp_a@example.com",
            password="StrongPassword123!",
            role=User.Role.EMPLOYEE,
        )
        self.employee_b = User.objects.create_user(
            username="emp_b",
            email="emp_b@example.com",
            password="StrongPassword123!",
            role=User.Role.EMPLOYEE,
        )
        self.agent = User.objects.create_user(
            username="agent_1",
            email="agent_1@example.com",
            password="StrongPassword123!",
            role=User.Role.AGENT,
        )
        self.admin = User.objects.create_user(
            username="admin_1",
            email="admin_1@example.com",
            password="StrongPassword123!",
            role=User.Role.ADMIN,
        )

        self.token_url = reverse("token_obtain_pair")
        self.tickets_url = reverse("ticket-list")

    def get_jwt_access(self, username, password):
        resp = self.client.post(
            self.token_url,
            {"username": username, "password": password},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        return resp.data["access"]

    def authenticate_as(self, user, password="StrongPassword123!"):
        access = self.get_jwt_access(user.username, password)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    def test_unauthenticated_request_rejected(self):
        resp = self.client.get(self.tickets_url)
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_employee_creates_ticket_and_sends_email(self):
        self.authenticate_as(self.employee_a)
        payload = {
            "title": "VPN disconnect on office Wi-Fi",
            "description": "VPN drops every 10 minutes on laptop.",
            "priority": Ticket.Priority.HIGH,
        }
        resp = self.client.post(self.tickets_url, payload, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Ticket.objects.count(), 1)
        ticket = Ticket.objects.first()
        self.assertEqual(ticket.created_by, self.employee_a)
        self.assertEqual(ticket.status, Ticket.Status.OPEN)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(f"#{ticket.id}", mail.outbox[0].subject)

    def test_employee_cannot_view_another_employees_ticket(self):
        other_ticket = Ticket.objects.create(
            title="Printer jam",
            description="Floor 2 printer paper jam.",
            priority=Ticket.Priority.LOW,
            created_by=self.employee_b,
        )
        self.authenticate_as(self.employee_a)

        list_resp = self.client.get(self.tickets_url)
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(list_resp.data["count"], 0)

        detail_url = reverse("ticket-detail", args=[other_ticket.id])
        detail_resp = self.client.get(detail_url)
        self.assertEqual(detail_resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_status_workflow_validation_and_history_audit(self):
        ticket = Ticket.objects.create(
            title="Email client sync issue",
            description="Mailbox not syncing new messages.",
            priority=Ticket.Priority.MEDIUM,
            created_by=self.employee_a,
        )
        self.authenticate_as(self.agent)
        status_url = reverse("ticket-change-status", args=[ticket.id])

        bad_resp = self.client.post(
            status_url,
            {"status": Ticket.Status.RESOLVED, "note": "Skipping work"},
            format="json",
        )
        self.assertEqual(bad_resp.status_code, status.HTTP_400_BAD_REQUEST)

        r1 = self.client.post(
            status_url,
            {"status": Ticket.Status.IN_PROGRESS, "note": "Investigating"},
            format="json",
        )
        self.assertEqual(r1.status_code, status.HTTP_200_OK)

        r2 = self.client.post(
            status_url,
            {"status": Ticket.Status.RESOLVED, "note": "Reconfigured profile"},
            format="json",
        )
        self.assertEqual(r2.status_code, status.HTTP_200_OK)

        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.Status.RESOLVED)
        self.assertEqual(TicketStatusHistory.objects.filter(ticket=ticket).count(), 2)

    def test_assignment_creates_audit_log_and_blocks_employee(self):
        ticket = Ticket.objects.create(
            title="Database access request",
            description="Need read-only staging access.",
            priority=Ticket.Priority.HIGH,
            created_by=self.employee_a,
        )
        assign_url = reverse("ticket-assign", args=[ticket.id])

        self.authenticate_as(self.employee_a)
        emp_resp = self.client.post(
            assign_url,
            {"assigned_to_id": self.agent.id, "reason": "Self-assign attempt"},
            format="json",
        )
        self.assertEqual(emp_resp.status_code, status.HTTP_403_FORBIDDEN)

        self.authenticate_as(self.admin)
        admin_resp = self.client.post(
            assign_url,
            {"assigned_to_id": self.agent.id, "reason": "Routed to support agent"},
            format="json",
        )
        self.assertEqual(admin_resp.status_code, status.HTTP_200_OK)
        ticket.refresh_from_db()
        self.assertEqual(ticket.assigned_to, self.agent)
        self.assertEqual(TicketAssignment.objects.filter(ticket=ticket).count(), 1)

    def test_filter_search_pagination_and_internal_comment_hiding(self):
        t1 = Ticket.objects.create(
            title="Laptop battery drain",
            description="Battery drains in 45 minutes.",
            priority=Ticket.Priority.CRITICAL,
            created_by=self.employee_a,
        )
        Ticket.objects.create(
            title="Monitor stand missing",
            description="Desk setup incomplete.",
            priority=Ticket.Priority.LOW,
            created_by=self.employee_a,
        )

        self.authenticate_as(self.agent)
        comments_url = reverse("ticket-add-comment", args=[t1.id])
        self.client.post(
            comments_url,
            {"body": "Internal escalation to hardware team", "is_internal": True},
            format="json",
        )
        self.client.post(
            comments_url,
            {"body": "We are checking replacement stock.", "is_internal": False},
            format="json",
        )

        self.authenticate_as(self.employee_a)
        detail_resp = self.client.get(reverse("ticket-detail", args=[t1.id]))
        self.assertEqual(detail_resp.status_code, status.HTTP_200_OK)
        comments = detail_resp.data["comments"]
        self.assertEqual(len(comments), 1)
        self.assertEqual(comments[0]["body"], "We are checking replacement stock.")

        filtered_resp = self.client.get(
            f"{self.tickets_url}?priority=CRITICAL&search=battery&page=1"
        )
        self.assertEqual(filtered_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(filtered_resp.data["count"], 1)
        self.assertIn("results", filtered_resp.data)

    def test_export_csv_respects_ownership_and_filters(self):
        Ticket.objects.create(
            title="Employee A ticket",
            description="Own ticket",
            priority=Ticket.Priority.HIGH,
            created_by=self.employee_a,
        )
        Ticket.objects.create(
            title="Employee B ticket",
            description="Other user ticket",
            priority=Ticket.Priority.HIGH,
            created_by=self.employee_b,
        )

        self.authenticate_as(self.employee_a)
        export_url = reverse("ticket-export-csv")
        resp = self.client.get(f"{export_url}?priority=HIGH")

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp["Content-Type"], "text/csv")
        content = resp.content.decode("utf-8")
        self.assertIn("Employee A ticket", content)
        self.assertNotIn("Employee B ticket", content)