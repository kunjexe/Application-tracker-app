from django.core.management.base import BaseCommand

from integrations.tasks import sync_all_gmail_accounts


class Command(BaseCommand):
    help = "Manually trigger a Gmail sync for all connected accounts (runs synchronously, not via Celery)."

    def handle(self, *args, **options):
        results = sync_all_gmail_accounts.run()  # .run() executes locally, bypassing the queue
        for email, summary in results.items():
            self.stdout.write(f"{email}: {summary}")
