import logging

from celery import shared_task

from integrations.models import GmailAccount
from integrations.services.sync_service import sync_gmail_account

logger = logging.getLogger(__name__)


@shared_task
def sync_all_gmail_accounts():
    """Runs hourly (see CELERY_BEAT_SCHEDULE in settings). Syncs every
    active connected account; one account's failure doesn't block others."""
    results = {}
    for account in GmailAccount.objects.filter(is_active=True):
        try:
            results[account.email_address] = sync_gmail_account(account)
        except Exception:
            logger.exception("Gmail sync failed for account %s", account.id)
            results[account.email_address] = {"error": True}
    logger.info("Gmail sync run complete: %s", results)
    return results
