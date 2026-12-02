# Instawork Auto Reporter

Capture full-page screenshots of the Kolhapur FO and IFO inventory dashboards using a dedicated persistent Chrome profile.

## Targets
- FO: https://inventorydb-eta.vercel.app/attention?type=&role=FO&city=Kolhapur
- IFO: https://inventorydb-eta.vercel.app/attention?type=&role=IFO&city=Kolhapur

## Requirements
Windows 10/11, Python 3.11+, Chrome, and company-approved dashboard access.

## Install
```bat
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

## Prepare the automation profile
This project copies Chrome Profile 1 into a dedicated automation directory. Save your work and close every Chrome window, including background processes, then run:

```bat
python setup_profile.py
```

The copied session may require you to complete normal company-approved Google/Okta sign-in once in the automation browser. The original Chrome profile is not modified.

## Test once
```bat
python main.py --once
```

Screenshots are stored locally under `screenshots/FO/` and `screenshots/IFO/`. Check that each final page URL is the dashboard, not a login redirect.

## Run hourly
```bat
python main.py
```

Captures immediately, then every hour at minute 00 using Windows local time. Keep the PC awake, powered on, and online. Stop with Ctrl+C.

## WhatsApp
WhatsApp Desktop delivery is not included yet; it will be added after validating screenshot capture and an approved group delivery method.

## Security
Never commit `automation_user_data/`, browser cookies, passwords, OTPs, screenshots, or tokens. Browser state and runtime output are excluded by `.gitignore`. Follow company data handling policy.
