from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class AccountAPITests(APITestCase):
    def setUp(self):
        self.register_url = reverse("auth-register")
        self.me_url = reverse("auth-me")
        self.token_url = reverse("token_obtain_pair")

    def test_register_creates_employee_by_default(self):
        payload = {
            "username": "new_emp",
            "email": "new_emp@example.com",
            "first_name": "New",
            "last_name": "Employee",
            "password": "StrongPassword123!",
            "password_confirm": "StrongPassword123!",
        }
        resp = self.client.post(self.register_url, payload, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["role"], User.Role.EMPLOYEE)

        user = User.objects.get(username="new_emp")
        self.assertEqual(user.role, User.Role.EMPLOYEE)

    def test_register_rejects_mismatched_passwords(self):
        payload = {
            "username": "bad_pass_user",
            "email": "bad@example.com",
            "password": "StrongPassword123!",
            "password_confirm": "DifferentPassword123!",
        }
        resp = self.client.post(self.register_url, payload, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_current_user_endpoint_requires_auth_and_returns_profile(self):
        unauth_resp = self.client.get(self.me_url)
        self.assertEqual(unauth_resp.status_code, status.HTTP_401_UNAUTHORIZED)

        User.objects.create_user(
            username="agent_me",
            email="agent_me@example.com",
            password="StrongPassword123!",
            role=User.Role.AGENT,
        )
        token_resp = self.client.post(
            self.token_url,
            {"username": "agent_me", "password": "StrongPassword123!"},
            format="json",
        )
        access = token_resp.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

        me_resp = self.client.get(self.me_url)
        self.assertEqual(me_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(me_resp.data["username"], "agent_me")
        self.assertEqual(me_resp.data["role"], User.Role.AGENT)