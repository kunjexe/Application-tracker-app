from datetime import datetime, timezone

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.urls import reverse

from integrations.models import GmailAccount
from integrations.services import gmail_client


@login_required
def connect_gmail(request):
    flow = gmail_client.build_oauth_flow(request.build_absolute_uri(reverse("gmail_oauth_callback")))
    auth_url, state = flow.authorization_url(access_type="offline", prompt="consent")
    request.session["gmail_oauth_state"] = state
    return redirect(auth_url)


@login_required
def gmail_oauth_callback(request):
    state = request.session.get("gmail_oauth_state")
    flow = gmail_client.build_oauth_flow(request.build_absolute_uri(reverse("gmail_oauth_callback")))
    flow.fetch_token(authorization_response=request.build_absolute_uri(), state=state)

    creds = flow.credentials
    GmailAccount.objects.update_or_create(
        user=request.user,
        defaults={
            "email_address": request.user.email,
            "access_token": creds.token,
            "refresh_token": creds.refresh_token,
            "token_expiry": creds.expiry.replace(tzinfo=timezone.utc) if creds.expiry else datetime.now(timezone.utc),
            "is_active": True,
        },
    )
    return redirect("/admin/integrations/gmailaccount/")
