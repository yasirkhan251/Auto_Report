# Instawork Auto Reporter

Capture and validate the Kolhapur FO and IFO inventory dashboards, add timestamp watermarks, and send the reports to the **IM Team - Core** WhatsApp group. Failed report cycles can send a personal WhatsApp alert with recent logs and initiate an automated voice call.

## Requirements

Windows 11, Python 3.11+, Google Chrome, signed-in WhatsApp Desktop, approved dashboard access, and (optional) Twilio voice credentials.

## Install

```bat
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

## Configure browser profile

Run `python setup_profile.py`, complete the company-approved sign-in in the dedicated Chrome profile, verify the dashboard, close Chrome, and press Enter.

## Reporting schedule

The reporter uses India Standard Time (`Asia/Kolkata`) and runs every day at:

- 12:00 AM
- 03:00 AM
- 06:00 AM
- 09:00 AM
- 12:00 PM
- 03:00 PM
- 06:00 PM
- 09:00 PM

Run `python main.py`. Type `update` for an immediate report or `exit` to stop.

## Personal WhatsApp failure alerts

Create a local file named `whatsapp_recipient.txt` beside `main.py`. Put your personal WhatsApp number in international format on its only line (for example, `+91XXXXXXXXXX`). This file is ignored by Git and must never be committed.

On a failed report cycle, the application:
1. Logs the full Python exception and traceback to `logs/reporter.log`.
2. Attempts to open and verify the personal WhatsApp conversation using the configured number.
3. Sends a failure summary with recent log lines.
4. Attaches `reporter.log` when available.

WhatsApp Desktop must be signed in, openable, and the PC must be awake and online. Desktop UI automation is best-effort; verify alerts during initial testing.

## Optional automated phone calls (Twilio)

Phone calls are not active until you configure a Twilio account and a caller ID that is permitted to call your destination. Copy `.env.example` to `.env` and fill in:

- `TWILIO_ACCOUNT_SID`
- `TWILIO_AUTH_TOKEN`
- `TWILIO_PHONE_NUMBER` (your Twilio caller ID)
- `ALERT_PHONE_NUMBER` (your destination in E.164 format)

Twilio account verification, billing, India destination permissions, and caller-ID rules may apply. The call reads a concise English failure announcement. Full error details and the log are sent via WhatsApp. Never commit `.env` or credentials.

If Twilio values are absent, the phone call is skipped and logged; WhatsApp alerting is still attempted.

## Dashboard safety validation

Each dashboard is checked for the expected host, route, role, configured city, authentication prompts, and recognizable dashboard content. Each gets up to three attempts. FO and IFO screenshots are published only after both pass validation.

## Operating notes

- Keep Windows awake, online, and WhatsApp Desktop signed in.
- This uses Windows desktop UI automation, not the official WhatsApp Business API.
- A visible WhatsApp submission is not a delivery/read receipt.
- If the PC is off or disconnected, local failure notifications cannot be sent.

## Security

Never commit `automation_user_data/`, browser cookies, passwords, OTPs, screenshots, logs, `.env`, or `whatsapp_recipient.txt`.
