from django.conf import settings
from django.db import models


class GmailAccount(models.Model):
    """One Gmail connection per user, storing OAuth tokens."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="gmail_account")
    email_address = models.EmailField()
    access_token = models.TextField()
    refresh_token = models.TextField()
    token_expiry = models.DateTimeField()
    # Gmail "history" cursor - lets us fetch only new messages since last sync
    # instead of re-scanning the whole mailbox every time.
    last_history_id = models.CharField(max_length=100, blank=True)
    last_synced_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.email_address} ({self.user})"


class ProcessedEmail(models.Model):
    """Dedup ledger: every Gmail message we've already looked at, so the
    hourly sync never re-processes or double-charges the AI classification
    call for the same email."""

    gmail_account = models.ForeignKey(GmailAccount, on_delete=models.CASCADE, related_name="processed_emails")
    gmail_message_id = models.CharField(max_length=100)
    subject = models.CharField(max_length=500, blank=True)
    sender = models.CharField(max_length=300, blank=True)
    received_at = models.DateTimeField(null=True, blank=True)

    is_job_related = models.BooleanField(default=False)
    ai_confidence = models.FloatField(null=True, blank=True)
    ai_reasoning = models.TextField(blank=True)

    application = models.ForeignKey(
        "core.Application", on_delete=models.SET_NULL, null=True, blank=True, related_name="source_emails"
    )
    interaction_log = models.ForeignKey(
        "core.InteractionLog", on_delete=models.SET_NULL, null=True, blank=True
    )

    processed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["gmail_account", "gmail_message_id"], name="unique_message_per_account")
        ]
        ordering = ["-processed_at"]

    def __str__(self):
        return f"{self.subject[:50]} ({'job' if self.is_job_related else 'skipped'})"
