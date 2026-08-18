from django.urls import path

from . import views

urlpatterns = [
    path("gmail/connect/", views.connect_gmail, name="gmail_connect"),
    path("gmail/callback/", views.gmail_oauth_callback, name="gmail_oauth_callback"),
]
