"""HTTPS email delivery via the Brevo API (api.brevo.com).

Some hosts (Railway on certain plans, and serverless platforms like Vercel)
block or don't reliably support outbound SMTP ports (25/465/587), which shows
up as "OSError: [Errno 101] Network is unreachable" or a timeout when Django
tries to reach smtp.gmail.com. Brevo's REST API runs over HTTPS :443, which
always works. Activated by setting BREVO_API_KEY (see config/settings.py);
without the key, Django's normal SMTP backend stays in use.
"""
import json
import logging
import urllib.error
import urllib.request

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)

API_URL = 'https://api.brevo.com/v3/smtp/email'


def _address(value):
    """Accept 'Name <a@b.c>' or a plain address; return Brevo's format."""
    value = (value or '').strip()
    if '<' in value and value.endswith('>'):
        name, _, addr = value.partition('<')
        entry = {'email': addr[:-1].strip()}
        name = name.strip().strip('"')
        if name:
            entry['name'] = name
        return entry
    return {'email': value}


class BrevoApiBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        sent = 0
        for message in email_messages:
            try:
                self._send(message)
                sent += 1
            except Exception:
                if not self.fail_silently:
                    raise
                logger.exception('Brevo send failed: %s', message.subject)
        return sent

    def _send(self, message):
        payload = {
            'sender': _address(message.from_email or settings.DEFAULT_FROM_EMAIL),
            'to': [_address(a) for a in message.to],
            'subject': message.subject,
            'textContent': message.body,
        }
        req = urllib.request.Request(
            API_URL,
            data=json.dumps(payload).encode('utf-8'),
            headers={
                'api-key': settings.BREVO_API_KEY,
                'Content-Type': 'application/json',
                'Accept': 'application/json',
            },
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                resp.read()
        except urllib.error.HTTPError as exc:
            # Surface Brevo's JSON error body — it names the exact problem
            # (bad key, unverified sender, …) in the admin test banner.
            try:
                detail = exc.read().decode('utf-8', 'replace')[:300]
            except Exception:
                detail = ''
            raise RuntimeError(f'Brevo API {exc.code}: {detail}') from exc
