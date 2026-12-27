import logging
import os
import re

from dotenv import load_dotenv

load_dotenv()
from html import escape


def send_failure_call(message: str) -> bool:
    """
    Place an automated voice call using Twilio.
    Configure TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN,
    TWILIO_PHONE_NUMBER and ALERT_PHONE_NUMBER in .env.
    Returns False when credentials are not configured.
    """
    sid = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
    token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
    caller = os.getenv("TWILIO_PHONE_NUMBER", "").strip()
    recipient = os.getenv("ALERT_PHONE_NUMBER", "").strip()

    if not all((sid, token, caller, recipient)):
        logging.warning("Twilio call skipped: required environment variables are missing.")
        return False

    try:
        from twilio.rest import Client
    except ImportError as exc:
        raise RuntimeError("Twilio package is missing. Run pip install -r requirements.txt.") from exc

    # Keep the spoken announcement concise; the complete traceback remains in WhatsApp/logs.
    lines = [line.strip() for line in message.splitlines() if line.strip()]
    spoken = " ".join(lines[:7])
    spoken = re.sub(r"[^\w\s.,:;!?()+-]", " ", spoken)
    spoken = " ".join(spoken.split())[:1100]
    twiml = (
        '<Response><Say voice="alice" language="en-IN">'
        + escape("Attention. Auto Report failure. " + spoken + " Please check immediately.")
        + "</Say></Response>"
    )

    client = Client(sid, token)
    call = client.calls.create(to=recipient, from_=caller, twiml=twiml)
    logging.info("Twilio call created. Call SID: %s", call.sid)
    return True
