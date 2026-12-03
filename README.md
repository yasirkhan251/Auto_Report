# Instawork Auto Reporter

Capture full-page screenshots of the Kolhapur FO and IFO inventory dashboards, validate both pages, add date/time watermarks, and send each image as a separately captioned message to the WhatsApp group **IM Team - Core**.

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

## Dashboard safety validation
Each FO and IFO navigation is checked before a screenshot is accepted:
- Final host and route must be the expected inventory dashboard and `/attention`.
- URL must retain the correct role (FO or IFO) and city (Kolhapur).
- Login/authentication prompts and blank/very short pages are rejected.
- The page must expose a table/grid or recognizable dashboard content.
- Each dashboard gets up to 3 navigation/validation attempts.

FO and IFO are treated as one report transaction. Screenshots are first saved as temporary pending files. Final screenshot files are published only after BOTH dashboards pass validation. If either one fails, temporary images are deleted and the capture raises an error. The report cycle therefore stops before WhatsApp sending; it cannot send a login page or a partial/stale report.

If validation rejects a genuine dashboard, check the reason in `logs/reporter.log` and inspect the dashboard's actual page content before changing validation markers.

## WhatsApp group delivery
Before every send, the script checks whether WhatsApp Desktop is already running.

- If the active conversation is already **IM Team - Core**, it keeps that chat open and skips search.
- If WhatsApp is open in another chat, it presses Ctrl+F, clears previous search text with Ctrl+A and Backspace, pastes **IM Team - Core** once, then presses Down and Enter.
- If WhatsApp is not running, it launches WhatsApp and performs the same group check/search.
- It verifies the group name in the active conversation header area. If verification fails, it stops without sending.

This prevents repeated search text such as `IM Team - CoreIM Team - Core` and prevents sending to an unverified chat.

## Manual update
```bat
python main.py update
```
Sends FO and IFO separately with captions:
- `KOL Fo update HH:MM AM/PM`
- `KOL IFo update HH:MM AM/PM`

## Hourly mode
```bat
python main.py
```
Waits for the next hour boundary and runs at minute 00. Type `update` for an immediate report, or `exit` to stop.

## Operating notes
- Keep WhatsApp Desktop signed in and Windows awake, unlocked, and online.
- This is Windows desktop UI/clipboard automation, not the official WhatsApp Business API.
- A submitted send action is not an independent delivery receipt. Verify messages in the group.
- Share screenshots only with an approved company group and follow company data-handling policy.

## Security
Never commit `automation_user_data/`, browser cookies, passwords, OTPs, screenshots, logs, or `whatsapp_recipient.txt`.
