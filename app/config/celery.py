import os

from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("config")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

app.conf.beat_schedule = {
    "sync-gmail-hourly": {
        "task": "integrations.tasks.sync_all_gmail_accounts",
        "schedule": crontab(minute=0),  # top of every hour
    },
}
