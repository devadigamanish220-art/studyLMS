import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from email.utils import parseaddr

from django.core.mail.backends.base import BaseEmailBackend


class BrevoEmailBackend(BaseEmailBackend):
    API_URL = "https://api.brevo.com/v3/smtp/email"

    def __init__(self, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently)
        self.api_key = os.getenv("BREVO_API_KEY", "")

    def send_messages(self, email_messages):
        if not email_messages:
            return 0

        if not self.api_key:
            raise RuntimeError("BREVO_API_KEY is not configured.")

        sent_count = 0

        for message in email_messages:
            try:
                self._send_message(message)
                sent_count += 1
            except Exception:
                if not self.fail_silently:
                    raise

        return sent_count

    def _send_message(self, message):
        sender_name, sender_email = parseaddr(message.from_email)

        if not sender_email:
            raise ValueError("A valid sender email is required.")

        payload = {
            "sender": {
                "name": sender_name or "StudyFlow",
                "email": sender_email,
            },
            "to": [{"email": email} for email in message.to],
            "subject": message.subject,
        }

        if message.cc:
            payload["cc"] = [
                {"email": email} for email in message.cc
            ]

        if message.bcc:
            payload["bcc"] = [
                {"email": email} for email in message.bcc
            ]

        # Include HTML content when Django provides it.
        html_content = None

        for alternative in getattr(message, "alternatives", []):
            content, mimetype = alternative
            if mimetype == "text/html":
                html_content = content
                break

        if html_content:
            payload["htmlContent"] = html_content
            payload["textContent"] = message.body
        elif message.content_subtype == "html":
            payload["htmlContent"] = message.body
        else:
            payload["textContent"] = message.body

        request = Request(
            self.API_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "accept": "application/json",
                "api-key": self.api_key,
                "content-type": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=20) as response:
                response.read()

        except HTTPError as error:
            details = error.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"Brevo API returned HTTP {error.code}: {details}"
            ) from error

        except URLError as error:
            raise RuntimeError(
                f"Could not connect to Brevo API: {error}"
            ) from error