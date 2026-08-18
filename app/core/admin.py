from django.contrib import admin

from .models import Application, Company, Contact, InteractionLog, Reminder


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "website")
    search_fields = ("name",)


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("role_title", "company", "status", "source", "applied_date")
    list_filter = ("status", "source")
    search_fields = ("role_title", "company__name")
    date_hierarchy = "applied_date"


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "role", "email")
    search_fields = ("name", "company__name")


@admin.register(InteractionLog)
class InteractionLogAdmin(admin.ModelAdmin):
    list_display = ("application", "interaction_type", "date")
    list_filter = ("interaction_type",)


@admin.register(Reminder)
class ReminderAdmin(admin.ModelAdmin):
    list_display = ("note", "application", "due_date", "is_done")
    list_filter = ("is_done",)
