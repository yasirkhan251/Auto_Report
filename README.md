# Instawork Auto Reporter

Capture full-page screenshots of the Kolhapur FO and IFO inventory dashboards, add date/time watermarks, and send each image as a separately captioned message to the WhatsApp group **IM Team - Core**.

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

Complete the normal company-approved Okta sign-in in the dedicated Chrome profile, verify the dashboard, close Chrome, and press Enter in the setup terminal.

## WhatsApp destination

The sender now searches WhatsApp Desktop for the group named **IM Team - Core** and opens the matching chat. The personal-number file `whatsapp_recipient.txt` is no longer used by the group sender.

The group name is configured near the top of `whatsapp_sender.py` as `GROUP_NAME`.

## Manual update

```bat
python main.py update
```

Captures FO and IFO, adds watermarks, then sends two separate image messages:
- `KOL Fo update HH:MM AM/PM`
- `KOL IFo update HH:MM AM/PM`

## Hourly mode

```bat
python main.py
```

Runs once immediately and then every hour at minute 00. Manual `update` commands do not reset the hourly schedule.

## First group test and operating notes

- For the first run, watch WhatsApp and verify that the header says **IM Team - Core** before the images are sent. The desktop app's chat search is UI automation and can be affected by layout or app updates.
- Keep WhatsApp Desktop signed in, and keep Windows awake, unlocked, and online.
- This uses Windows desktop UI/clipboard automation, not the official WhatsApp Business API. A successful script run means the send action was submitted, not that delivery was independently confirmed.
- Only share dashboard screenshots with an approved company group and follow company data-handling policy.

## Security

Never commit `automation_user_data/`, browser cookies, passwords, OTPs, screenshots, logs, or `whatsapp_recipient.txt`.
