# Python Email Sender

A small Flask web app that sends plain-text email using an SMTP account.

## 1. Requirements

- Python 3.10 or newer
- A Gmail account with 2-Step Verification enabled and a Gmail **App Password**, or another SMTP provider's credentials.

## 2. Install

Open a terminal in this folder and run:

```bash
python -m venv .venv
```

Activate the environment:

- Windows PowerShell: `.venv\Scripts\Activate.ps1`
- Windows Command Prompt: `.venv\Scripts\activate.bat`
- macOS/Linux: `source .venv/bin/activate`

Then install dependencies:

```bash
python -m pip install -r requirements.txt
```

## 3. Configure credentials

Copy `.env.example` to a file named `.env`. Fill in `FROM_EMAIL`, `FROM_MAIL_PASSWORD`, and `SECRET_KEY`.

For Gmail, create an App Password in your Google Account security settings. Do not use your normal Gmail password. If a real password was included in an earlier copy of this project, revoke it and create a new one.

Use port `587` for STARTTLS or `465` for SSL. Never commit `.env` to source control.

## 4. Run

```bash
python main.py
```

Open <http://127.0.0.1:5000> in your browser.

## Notes

- This is a local development app, not a production-ready public email service.
- The built-in Flask server is intended for local testing only. Do not expose it directly to the internet.
- If sending fails, check your SMTP settings, network access, and app password. The application intentionally avoids displaying raw SMTP errors to visitors.
