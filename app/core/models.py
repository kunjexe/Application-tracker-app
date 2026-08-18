from django.conf import settings
from django.db import models


class Company(models.Model):
    name = models.CharField(max_length=200)
    website = models.URLField(blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "companies"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Application(models.Model):
    class Status(models.TextChoices):
        APPLIED = "applied", "Applied"
        PHONE_SCREEN = "phone_screen", "Phone Screen"
        INTERVIEWING = "interviewing", "Interviewing"
        OFFER = "offer", "Offer"
        REJECTED = "rejected", "Rejected"
        WITHDRAWN = "withdrawn", "Withdrawn"

    class Source(models.TextChoices):
        JOB_BOARD = "job_board", "Job Board"
        REFERRAL = "referral", "Referral"
        COMPANY_SITE = "company_site", "Company Site"
        RECRUITER = "recruiter", "Recruiter Outreach"
        OTHER = "other", "Other"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="applications")
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="applications")
    role_title = models.CharField(max_length=200)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.APPLIED)
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.JOB_BOARD)
    job_url = models.URLField(blank=True)
    salary_range = models.CharField(max_length=100, blank=True)
    applied_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-applied_date"]

    def __str__(self):
        return f"{self.role_title} @ {self.company.name}"


class Contact(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="contacts")
    name = models.CharField(max_length=200)
    role = models.CharField(max_length=200, blank=True)
    email = models.EmailField(blank=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.name} ({self.company.name})"


class InteractionLog(models.Model):
    class Type(models.TextChoices):
        EMAIL = "email", "Email"
        CALL = "call", "Call"
        INTERVIEW = "interview", "Interview"
        NOTE = "note", "Note"

    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="interactions")
    interaction_type = models.CharField(max_length=20, choices=Type.choices, default=Type.NOTE)
    date = models.DateTimeField()
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.get_interaction_type_display()} - {self.application}"


class Reminder(models.Model):
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="reminders")
    due_date = models.DateField()
    note = models.CharField(max_length=300)
    is_done = models.BooleanField(default=False)

    class Meta:
        ordering = ["due_date"]

    def __str__(self):
        return f"{self.note} (due {self.due_date})"
