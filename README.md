# Instawork Auto Reporter

Capture full-page screenshots of the Kolhapur FO and IFO inventory dashboards, add date/time watermarks, and send each image as a separately captioned message to the WhatsApp group **IM Team - Core**.

## Dashboard targets
- FO: https://inventorydb-eta.vercel.app/attention?type=&role=FO&city=Kolhapur
- IFO: https://inventorydb-eta.vercel.app/attention?type=&role=IFO&city=Kolhapur

## Requirements
Windows 11, Python 3.11+, Google Chrome, signed-in WhatsApp Desktop, and company-approved dashboard access.

## Install
```bat
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

## Configure browser profile
Run `python setup_profile.py`, complete the normal company-approved sign-in in the dedicated Chrome profile, verify the dashboard, close Chrome, and press Enter in the setup terminal.

## WhatsApp group delivery
Before every send, the script checks whether WhatsApp Desktop is already running.

- If the active conversation is already **IM Team - Core**, it keeps that chat open and skips search.
- If WhatsApp is open in another chat, it presses Ctrl+F, clears the previous search text with Ctrl+A and Backspace, pastes **IM Team - Core** once, then presses Down and Enter.
- If WhatsApp is not running, it launches WhatsApp and then performs the same group check/search.
- It verifies the group name in the active conversation header area, not merely in the left chat/search list. If verification fails, it stops without sending.

This prevents repeated searches from appending text such as `IM Team - CoreIM Team - Core` and prevents sending to an unverified chat. It uses no mouse coordinates.

## Manual update
```bat
python main.py update
``
Sends FO and IFO as separate images with captions:
- `KOL Fo update HH:MM AM/PM`
- `KOL IFo update HH:MM AM/PM`

## Hourly mode
```bat
python main.py
``
Waits for the next hour boundary and runs at minute 00. Type `update` in the running terminal for an immediate report, or `exit` to stop.

## Operating notes
- Keep WhatsApp Desktop signed in and Windows awake, unlocked, and online.
- This is Windows desktop UI/clipboard automation, not the official WhatsApp Business API.
- A submitted send action is not an independent delivery receipt. Verify messages in the group.
- Share dashboard screenshots only with an approved company group and follow company data-handling policy.

## Security
Never commit `automation_user_data/`, browser cookies, passwords, OTPs, screenshots, logs, or `whatsapp_recipient.txt`.
