from django.urls import path
from .views import TicketAnalyticsSummaryView

urlpatterns = [
    path("summary/", TicketAnalyticsSummaryView.as_view(), name="analytics-summary"),
]