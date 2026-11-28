from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from tickets.models import Ticket

User = get_user_model()


class AnalyticsAPITests(APITestCase):
    def setUp(self):
        self.employee = User.objects.create_user(
            username="emp_test",
            email="emp_test@example.com",
            password="StrongPassword123!",
            role=User.Role.EMPLOYEE,
        )
        self.agent = User.objects.create_user(
            username="agent_test",
            email="agent_test@example.com",
            password="StrongPassword123!",
            role=User.Role.AGENT,
        )

        Ticket.objects.create(
            title="Ticket 1",
            description="Desc 1",
            priority=Ticket.Priority.HIGH,
            status=Ticket.Status.OPEN,
            created_by=self.employee,
            assigned_to=self.agent,
        )
        Ticket.objects.create(
            title="Ticket 2",
            description="Desc 2",
            priority=Ticket.Priority.LOW,
            status=Ticket.Status.OPEN,
            created_by=self.agent,
            assigned_to=self.agent,
        )
        self.summary_url = reverse("analytics-summary")

    def authenticate_as(self, user, password="StrongPassword123!"):
        token_resp = self.client.post(
            reverse("token_obtain_pair"),
            {"username": user.username, "password": password},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")

    def test_employee_sees_only_own_ticket_counts_and_no_workload(self):
        self.authenticate_as(self.employee)
        resp = self.client.get(self.summary_url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["total_tickets"], 1)
        self.assertEqual(resp.data["by_status"]["OPEN"], 1)
        self.assertNotIn("agent_workload", resp.data)

    def test_agent_sees_global_counts_and_agent_workload(self):
        self.authenticate_as(self.agent)
        resp = self.client.get(self.summary_url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["total_tickets"], 2)
        self.assertEqual(resp.data["by_status"]["OPEN"], 2)
        self.assertIn("agent_workload", resp.data)
