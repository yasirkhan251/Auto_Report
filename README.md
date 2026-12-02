# Instawork Auto Reporter

Capture full-page screenshots of the Kolhapur FO and IFO inventory dashboards using a dedicated persistent Chrome profile.

## Dashboard targets
- FO: https://inventorydb-eta.vercel.app/attention?type=&role=FO&city=Kolhapur
- IFO: https://inventorydb-eta.vercel.app/attention?type=&role=IFO&city=Kolhapur

## Requirements
Windows 10/11, Python 3.11+, Google Chrome, and company-approved dashboard access.

## Install
\`\`\`bat
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
\`\`\`

## Create and sign into the dedicated automation profile

This version creates a brand-new Chrome user-data directory. It does NOT copy
your everyday office Chrome profile and does not modify it.

Run:
\`\`\`bat
python setup_profile.py
\`\`\`

A separate Chrome window opens using \`automation_user_data/\`. Complete the
normal company-approved Okta sign-in and verify that the FO dashboard loads.
Then close that Chrome window completely. The login session is stored in the
dedicated automation profile for subsequent runs.

If the login flow requires additional company approval or device verification,
complete it normally. Do not put passwords, OTPs, cookies, or tokens in code.

## Test screenshots once
\`\`\`bat
python main.py --once
\`\`\`

Screenshots are saved locally under \`screenshots/FO/\` and \`screenshots/IFO/\`.
Verify that both captures show the dashboards rather than a login page.

## Run hourly
\`\`\`bat
python main.py
\`\`\`

Captures immediately, then every hour at minute 00 using Windows local time.
Keep the PC awake, powered on, and online. Stop with Ctrl+C.

## WhatsApp
WhatsApp Desktop delivery is not implemented yet. It will be added after
screenshot capture is verified and an approved group-delivery method is selected.

## Security
Never commit \`automation_user_data/\`, browser cookies, passwords, OTPs,
screenshots, or tokens. Runtime data is excluded by .gitignore. Share reports
only with an approved company destination and follow company data-handling policy.
