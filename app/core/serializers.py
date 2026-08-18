from rest_framework import serializers

from .models import Application, Company, Contact, InteractionLog, Reminder


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ["id", "name", "website", "notes", "created_at"]


class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = ["id", "company", "name", "role", "email", "notes"]


class InteractionLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = InteractionLog
        fields = ["id", "application", "interaction_type", "date", "notes"]


class ReminderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reminder
        fields = ["id", "application", "due_date", "note", "is_done"]


class ApplicationSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.name", read_only=True)
    interactions = InteractionLogSerializer(many=True, read_only=True)
    reminders = ReminderSerializer(many=True, read_only=True)

    class Meta:
        model = Application
        fields = [
            "id", "owner", "company", "company_name", "role_title", "status",
            "source", "job_url", "salary_range", "applied_date",
            "created_at", "updated_at", "interactions", "reminders",
        ]
        read_only_fields = ["owner"]
