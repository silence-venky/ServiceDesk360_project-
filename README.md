# ServiceDesk360

A full-stack IT helpdesk and ticket management system built with **Python, Django, Django REST Framework, MySQL, SimpleJWT, Bootstrap 5, and Vanilla JavaScript**.

## Features
- **Role-Based Access Control (RBAC):** Custom user model supporting `EMPLOYEE`, `AGENT`, and `ADMIN` roles.
- **JWT Authentication:** Token obtain/refresh endpoints, user registration (`/api/auth/register/`), and current user profile (`/api/auth/me/`).
- **Ticket Lifecycle & Workflows:** Enforced status state machine (`OPEN` → `IN_PROGRESS` → `RESOLVED` → `CLOSED`) with audit logs (`TicketStatusHistory` and `TicketAssignment`).
- **Comments & Internal Notes:** Public comments and agent/admin-only internal notes.
- **Search, Filtering & CSV Export:** Query tickets by status, priority, or keyword, and export filtered results to CSV (`/api/tickets/export/`).
- **Analytics Dashboard:** Role-scoped ticket counts by status/priority and agent workload metrics (`/api/analytics/summary/`).

## Local Setup

1. **Clone the repository and create a virtual environment:**
   ```bash
   git clone [https://github.com/silence-venky/ServiceDesk360.git](https://github.com/silence-venky/ServiceDesk360.git)
   cd ServiceDesk360
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt