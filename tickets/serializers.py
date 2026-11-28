from django.contrib.auth import get_user_model
from rest_framework import serializers
from .models import Ticket, TicketAssignment, TicketComment, TicketStatusHistory

User = get_user_model()


class UserSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "email", "role")


class TicketCommentSerializer(serializers.ModelSerializer):
    author = UserSummarySerializer(read_only=True)

    class Meta:
        model = TicketComment
        fields = ("id", "ticket", "author", "body", "is_internal", "created_at")
        read_only_fields = ("id", "ticket", "author", "created_at")

    def validate_is_internal(self, value):
        request = self.context.get("request")
        if value and request and request.user.is_employee:
            raise serializers.ValidationError("Employees cannot post internal comments.")
        return value


class TicketAssignmentSerializer(serializers.ModelSerializer):
    assigned_by = UserSummarySerializer(read_only=True)
    assigned_to = UserSummarySerializer(read_only=True)

    class Meta:
        model = TicketAssignment
        fields = ("id", "assigned_by", "assigned_to", "reason", "assigned_at")


class TicketStatusHistorySerializer(serializers.ModelSerializer):
    changed_by = UserSummarySerializer(read_only=True)

    class Meta:
        model = TicketStatusHistory
        fields = ("id", "changed_by", "from_status", "to_status", "note", "changed_at")


class TicketSerializer(serializers.ModelSerializer):
    created_by = UserSummarySerializer(read_only=True)
    assigned_to = UserSummarySerializer(read_only=True)
    assigned_to_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role__in=[User.Role.AGENT, User.Role.ADMIN]),
        source="assigned_to",
        write_only=True,
        required=False,
        allow_null=True,
    )
    comments = serializers.SerializerMethodField()
    assignment_history = TicketAssignmentSerializer(many=True, read_only=True)
    status_history = TicketStatusHistorySerializer(many=True, read_only=True)

    class Meta:
        model = Ticket
        fields = (
            "id",
            "title",
            "description",
            "priority",
            "status",
            "created_by",
            "assigned_to",
            "assigned_to_id",
            "comments",
            "assignment_history",
            "status_history",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "status",
            "created_by",
            "assigned_to",
            "comments",
            "assignment_history",
            "status_history",
            "created_at",
            "updated_at",
        )

    def get_comments(self, obj):
        request = self.context.get("request")
        qs = obj.comments.select_related("author").all()
        if request and request.user.is_employee:
            qs = qs.filter(is_internal=False)
        return TicketCommentSerializer(qs, many=True, context=self.context).data


class TicketStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Ticket.Status.choices)
    note = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class TicketAssignSerializer(serializers.Serializer):
    assigned_to_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role__in=[User.Role.AGENT, User.Role.ADMIN]),
        allow_null=True,
    )
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")