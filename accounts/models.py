from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        EMPLOYEE = "EMPLOYEE", "Employee"
        AGENT = "AGENT", "Agent"
        ADMIN = "ADMIN", "Admin"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.EMPLOYEE,
    )

    @property
    def is_employee(self):
        return self.role == self.Role.EMPLOYEE

    @property
    def is_agent(self):
        return self.role == self.Role.AGENT

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN