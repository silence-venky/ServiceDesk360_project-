from django.conf import settings
from django.core.mail import send_mail


def notify_ticket_created(ticket):
    recipients = [ticket.created_by.email] if ticket.created_by.email else []
    if not recipients:
        return
    send_mail(
        subject=f"[ServiceDesk360] Ticket #{ticket.id} Created: {ticket.title}",
        message=(
            f"Hi {ticket.created_by.username},\n\n"
            f"Your support ticket #{ticket.id} has been logged.\n"
            f"Priority: {ticket.get_priority_display()}\n"
            f"Status: {ticket.get_status_display()}\n"
        ),
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@servicedesk360.local"),
        recipient_list=recipients,
        fail_silently=True,
    )


def notify_ticket_assigned(ticket, actor):
    recipients = [ticket.assigned_to.email] if ticket.assigned_to and ticket.assigned_to.email else []
    if not recipients:
        return
    send_mail(
        subject=f"[ServiceDesk360] Ticket #{ticket.id} Assigned to You",
        message=(
            f"Hi {ticket.assigned_to.username},\n\n"
            f"Ticket #{ticket.id} ({ticket.title}) was assigned to you by {actor.username}.\n"
            f"Priority: {ticket.get_priority_display()}\n"
            f"Current Status: {ticket.get_status_display()}\n"
        ),
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@servicedesk360.local"),
        recipient_list=recipients,
        fail_silently=True,
    )


def notify_ticket_status_changed(ticket, old_status, new_status, actor):
    recipients = [ticket.created_by.email] if ticket.created_by.email else []
    if not recipients:
        return
    send_mail(
        subject=f"[ServiceDesk360] Ticket #{ticket.id} Status Updated: {new_status}",
        message=(
            f"Hi {ticket.created_by.username},\n\n"
            f"Ticket #{ticket.id} ({ticket.title}) changed status from {old_status} to {new_status} "
            f"by {actor.username}.\n"
        ),
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@servicedesk360.local"),
        recipient_list=recipients,
        fail_silently=True,
    )