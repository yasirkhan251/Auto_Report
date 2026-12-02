# Instawork Auto Reporter

Capture full-page screenshots of the Kolhapur FO and IFO inventory dashboards, add a date/time watermark, and submit both images to a configured WhatsApp Desktop chat.

## Dashboard targets
- FO: https://inventorydb-eta.vercel.app/attention?type=&role=FO&city=Kolhapur
- IFO: https://inventorydb-eta.vercel.app/attention?type=&role=IFO&city=Kolhapur

## Requirements
Windows 10/11, Python 3.11+, Google Chrome, signed-in WhatsApp Desktop, and company-approved dashboard access.

## Install
```bat
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

## Configure the browser profile

Run:
```bat
python setup_profile.py
```

A separate Chrome window opens using `automation_user_data/`. Complete the
normal company-approved Okta sign-in and verify that the FO dashboard loads.
Then close that Chrome window and press Enter in the setup terminal.

## Configure the WhatsApp recipient

Create a local file named `whatsapp_recipient.txt` beside `main.py`.
Put the recipient number in international format, digits only. For the self-chat
test, use your own number, for example `919876543210`.

This file is excluded from Git. Never commit it. The sender opens the number
configured in this file using the WhatsApp Desktop `whatsapp://` link.

## Run a manual update

```bat
python main.py update
```

The command captures FO and IFO, adds date/time watermarks, then pastes both
image files into the configured WhatsApp chat and submits them with a timestamped
caption. The older `python main.py --once` command does the same thing.

## Run hourly

```bat
python main.py
```

Runs one report immediately, then every hour at minute 00 using Windows local
time. Manual `update` commands run in a separate process and do not reset the
hourly schedule.

## Important operating notes

- Keep WhatsApp Desktop signed in, the PC awake, unlocked, and online.
- This uses Windows desktop UI/clipboard automation, not the official WhatsApp
  Business API. UI changes or focus issues can interrupt sending.
- WhatsApp Desktop does not provide this script with a reliable delivery
  receipt. A successful run means the send action was submitted; verify the
  first test in the chat before relying on unattended runs.
- The app must remain available in the interactive Windows session. This is
  not a reliable service when Windows is logged out, locked, asleep, or at the
  sign-in screen.
- Use only a company-approved recipient/chat and follow dashboard data-sharing
  policy.

## Security

Never commit `automation_user_data/`, browser cookies, passwords, OTPs,
screenshots, logs, or `whatsapp_recipient.txt`.
