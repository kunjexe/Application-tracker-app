"""
AI classification + extraction using the Claude API.

Design choices worth defending in an interview:
- Structured output is validated with Pydantic, never trusted as raw text -
  the AI's job is to fill in a schema, not to freely generate JSON we hope
  parses correctly.
- Low-confidence extractions are surfaced (not silently auto-applied) so a
  bad classification doesn't quietly corrupt the tracker - "fully automatic"
  still means "logged with enough info to catch a mistake."
- One Claude call per email does BOTH classification and extraction, since
  splitting them into two calls would double cost/latency for no accuracy
  benefit here - the model can decide "not job related" and skip fields.
"""
import json
import os
from typing import Literal, Optional

import anthropic
from pydantic import BaseModel, Field, ValidationError

ApplicationStatus = Literal["applied", "phone_screen", "interviewing", "offer", "rejected", "withdrawn"]

_client = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    return _client


class EmailClassification(BaseModel):
    is_job_related: bool
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str = Field(description="One short sentence explaining the classification")

    company_name: Optional[str] = None
    role_title: Optional[str] = None
    status: Optional[ApplicationStatus] = None


EXTRACTION_PROMPT = """You are classifying an email to help track job applications the recipient has SUBMITTED to prospective employers.

is_job_related should be TRUE only if this email is part of a job application process - i.e. the \
recipient applied or is being recruited for a NEW role somewhere, and this email is a status update \
in that process (application confirmation, recruiter/interview scheduling, assessment, offer, rejection).

is_job_related must be FALSE for anything else, including but not limited to:
- Payroll, payslips, salary statements, tax documents, or benefits admin from an employer the \
person ALREADY works for (this is the most common false positive - a payslip is NOT a job application)
- General HR announcements, timesheet reminders, or internal company newsletters
- Job alert digests, job board newsletters, or recruiter cold outreach with no application already submitted
- Marketing emails, receipts, or anything unrelated to a specific job application

If the sender's company matches an employer the person currently works for AND the email is about pay, \
benefits, or internal admin - classify as NOT job related, regardless of any status-sounding language.

If yes (genuinely job-application related): what company, what role title, and what status does this \
email represent? Status must be one of: applied, phone_screen, interviewing, offer, rejected, withdrawn.

Respond with ONLY a JSON object matching this exact shape, no other text:
{{
  "is_job_related": true/false,
  "confidence": 0.0-1.0,
  "reasoning": "one short sentence",
  "company_name": "string or null",
  "role_title": "string or null",
  "status": "one of the status values or null"
}}

Email subject: {subject}
Email sender: {sender}
Email body:
{body}
"""


def classify_and_extract(subject: str, sender: str, body: str) -> EmailClassification:
    client = _get_client()

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=300,
        messages=[{
            "role": "user",
            "content": EXTRACTION_PROMPT.format(subject=subject, sender=sender, body=body),
        }],
    )

    raw_text = response.content[0].text.strip()
    # Models occasionally wrap JSON in ```json fences despite instructions -
    # strip defensively rather than letting parsing fail on an easy case.
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`")
        raw_text = raw_text.removeprefix("json").strip()

    try:
        data = json.loads(raw_text)
        return EmailClassification(**data)
    except (json.JSONDecodeError, ValidationError) as exc:
        # Fail safe: treat unparseable responses as "not job related" rather
        # than crashing the whole sync run over one bad email.
        return EmailClassification(
            is_job_related=False,
            confidence=0.0,
            reasoning=f"AI response could not be parsed: {exc}",
        )
