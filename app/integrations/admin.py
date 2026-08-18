from django.contrib import admin

from .models import GmailAccount, ProcessedEmail


@admin.register(GmailAccount)
class GmailAccountAdmin(admin.ModelAdmin):
    list_display = ("email_address", "user", "is_active", "last_synced_at")
    readonly_fields = ("access_token", "refresh_token")


@admin.register(ProcessedEmail)
class ProcessedEmailAdmin(admin.ModelAdmin):
    list_display = ("subject", "sender", "is_job_related", "ai_confidence", "application", "processed_at")
    list_filter = ("is_job_related",)
    search_fields = ("subject", "sender")
