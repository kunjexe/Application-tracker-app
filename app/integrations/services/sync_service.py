import logging
from datetime import datetime, timezone
from difflib import SequenceMatcher

from django.db import transaction
from django.utils import timezone as dj_timezone

from core.models import Application, Company, InteractionLog
from integrations.models import ProcessedEmail
from integrations.services import gmail_client
from integrations.services.ai_extraction import classify_and_extract

logger = logging.getLogger(__name__)

# Below this confidence, we still log the email for visibility but don't
# let the AI auto-create or auto-update an Application - a wrong company
# match is worse than a missed one.
MIN_CONFIDENCE_TO_ACT = 0.6

# How similar two role titles need to be (0-1) to treat an email as being
# about an existing application rather than a new one, for the same company.
ROLE_TITLE_MATCH_THRESHOLD = 0.6


def sync_gmail_account(account) -> dict:
    """Fetch new emails for one GmailAccount, classify each, and upsert
    tracker records. Returns a summary dict for logging/observability."""
    service = gmail_client.get_gmail_service(account)
    message_ids = gmail_client.list_new_message_ids(service, after_timestamp=account.last_synced_at)

    already_seen = set(
        ProcessedEmail.objects.filter(gmail_account=account, gmail_message_id__in=message_ids)
        .values_list("gmail_message_id", flat=True)
    )
    new_ids = [mid for mid in message_ids if mid not in already_seen]

    summary = {"fetched": len(message_ids), "new": len(new_ids), "job_related": 0, "errors": 0}

    for message_id in new_ids:
        try:
            _process_single_email(account, service, message_id, summary)
        except Exception:
            logger.exception("Failed processing Gmail message %s for account %s", message_id, account.id)
            summary["errors"] += 1

    account.last_synced_at = dj_timezone.now()
    account.save(update_fields=["last_synced_at"])
    return summary


def _process_single_email(account, service, message_id: str, summary: dict) -> None:
    content = gmail_client.get_message_content(service, message_id)
    classification = classify_and_extract(
        subject=content["subject"], sender=content["sender"], body=content["body"] or content["snippet"]
    )

    processed = ProcessedEmail(
        gmail_account=account,
        gmail_message_id=message_id,
        subject=content["subject"][:500],
        sender=content["sender"][:300],
        is_job_related=classification.is_job_related,
        ai_confidence=classification.confidence,
        ai_reasoning=classification.reasoning,
    )

    if not classification.is_job_related or classification.confidence < MIN_CONFIDENCE_TO_ACT:
        processed.save()
        return

    summary["job_related"] += 1

    with transaction.atomic():
        application = _upsert_application(account, classification)
        interaction = InteractionLog.objects.create(
            application=application,
            interaction_type=InteractionLog.Type.EMAIL,
            date=_parse_email_date(content["date"]),
            notes=f"[AI] {classification.reasoning}",
        )
        processed.application = application
        processed.interaction_log = interaction
        processed.save()


def _upsert_application(account, classification) -> Application:
    company, _ = Company.objects.get_or_create(name__iexact=classification.company_name, defaults={
        "name": classification.company_name,
    })

    existing = Application.objects.filter(owner=account.user, company=company)
    match = _best_role_match(existing, classification.role_title)

    if match:
        if classification.status and classification.status != match.status:
            match.status = classification.status
            match.save(update_fields=["status", "updated_at"])
        return match

    return Application.objects.create(
        owner=account.user,
        company=company,
        role_title=classification.role_title or "Unknown role",
        status=classification.status or Application.Status.APPLIED,
        source=Application.Source.OTHER,
        applied_date=dj_timezone.now().date(),
    )


def _best_role_match(applications, role_title: str | None):
    if not role_title:
        return applications.first()
    best, best_score = None, 0.0
    for app in applications:
        score = SequenceMatcher(None, app.role_title.lower(), role_title.lower()).ratio()
        if score > best_score:
            best, best_score = app, score
    return best if best_score >= ROLE_TITLE_MATCH_THRESHOLD else None


def _parse_email_date(date_header: str):
    try:
        from email.utils import parsedate_to_datetime
        dt = parsedate_to_datetime(date_header)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return dj_timezone.now()
