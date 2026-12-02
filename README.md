# Instawork Auto Reporter

Capture full-page screenshots of the Kolhapur FO and IFO inventory dashboards using a dedicated persistent Chrome profile.

## Dashboard targets
- FO: https://inventorydb-eta.vercel.app/attention?type=&role=FO&city=Kolhapur
- IFO: https://inventorydb-eta.vercel.app/attention?type=&role=IFO&city=Kolhapur

## Requirements
Windows 10/11, Python 3.11+, Google Chrome, and company-approved dashboard access.

## Install
```bat
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

## Create and sign into the dedicated automation profile

Run:
```bat
python setup_profile.py
```

A separate Chrome window opens using `automation_user_data/`. Complete the
normal company-approved Okta sign-in and verify that the FO dashboard loads.
Then close that Chrome window and press Enter in the setup terminal. The login
session is stored in the dedicated automation profile.

## Test screenshots once
```bat
python main.py --once
```

Screenshots are saved under `screenshots/FO/` and `screenshots/IFO/` with
a date/time watermark. Verify both captures show the dashboards, not a login page.

## Manual update command
Run this whenever you want an update between the hourly runs:
```bat
python main.py update
```

This immediately runs the same FO + IFO screenshot capture cycle and exits.
It does not change or reset the hourly schedule. The older `--once` command
continues to work as an alias.

**Current status:** this command currently captures and saves the two screenshots.
WhatsApp attachment/message delivery has not yet been integrated, so it does
not send anything to WhatsApp yet.

## Run hourly screenshots
```bat
python main.py
```

Captures immediately, then every hour at minute 00 using Windows local time.
Keep the PC awake, powered on, and online. Stop with Ctrl+C.

## WhatsApp Desktop recipient-chat test

WhatsApp sending is not enabled yet. First, test that Windows can open the
correct recipient chat in your already signed-in Microsoft Store WhatsApp app
and that Python can inspect its visible UI controls.

Create a local file named `whatsapp_recipient.txt` in the project folder.
Put the recipient number in international format, digits only, for example:
`919876543210`. This file is excluded from Git and must not be committed.

Run:
```bat
python whatsapp_test.py
```

The test opens the recipient chat and prints WhatsApp UI Automation controls.
It does not send any message or attach any files.

## Security
Never commit `automation_user_data/`, browser cookies, passwords, OTPs,
screenshots, logs, or `whatsapp_recipient.txt`. Share reports only with an
approved company destination and follow company data-handling policy.
