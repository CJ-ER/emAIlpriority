import json
import os
from pathlib import Path
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv


load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

MS_CLIENT_ID = os.getenv("MS_CLIENT_ID", "")
MS_CLIENT_SECRET = os.getenv("MS_CLIENT_SECRET", "")
MS_TENANT = os.getenv("MS_TENANT", "common")
MS_REDIRECT_URI = os.getenv(
    "MS_REDIRECT_URI",
    "http://localhost:8000/auth/outlook/callback",
)

TOKEN_PATH = BASE_DIR / "outlook_token.json"

SCOPES = [
    "offline_access",
    "User.Read",
    "Mail.Read",
]


def get_outlook_auth_url():
    if not MS_CLIENT_ID:
        raise RuntimeError("Falta MS_CLIENT_ID en el archivo .env")

    params = {
        "client_id": MS_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": MS_REDIRECT_URI,
        "response_mode": "query",
        "scope": " ".join(SCOPES),
    }

    return f"https://login.microsoftonline.com/{MS_TENANT}/oauth2/v2.0/authorize?{urlencode(params)}"


def handle_outlook_callback(code: str):
    if not MS_CLIENT_ID or not MS_CLIENT_SECRET:
        raise RuntimeError("Faltan MS_CLIENT_ID o MS_CLIENT_SECRET en .env")

    token_url = f"https://login.microsoftonline.com/{MS_TENANT}/oauth2/v2.0/token"

    data = {
        "client_id": MS_CLIENT_ID,
        "client_secret": MS_CLIENT_SECRET,
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": MS_REDIRECT_URI,
        "scope": " ".join(SCOPES),
    }

    response = requests.post(token_url, data=data, timeout=20)
    response.raise_for_status()

    TOKEN_PATH.write_text(response.text, encoding="utf-8")

    return True


def get_outlook_token():
    if not TOKEN_PATH.exists():
        raise RuntimeError("Outlook no está conectado todavía. Entra en /auth/outlook.")

    token_data = json.loads(TOKEN_PATH.read_text(encoding="utf-8"))

    if "access_token" not in token_data:
        raise RuntimeError("Token de Outlook inválido.")

    return token_data["access_token"]


def get_outlook_emails(max_results=30):
    token = get_outlook_token()

    url = "https://graph.microsoft.com/v1.0/me/mailFolders/inbox/messages"

    params = {
        "$top": max_results,
        "$select": "id,from,toRecipients,subject,bodyPreview,body,receivedDateTime,isRead",
        "$orderby": "receivedDateTime desc",
    }

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }

    response = requests.get(url, headers=headers, params=params, timeout=20)
    response.raise_for_status()

    data = response.json()
    emails = []

    for msg in data.get("value", []):
        sender_data = msg.get("from", {}).get("emailAddress", {})

        to_recipients = msg.get("toRecipients", [])
        to_addresses = []

        for recipient in to_recipients:
            email_data = recipient.get("emailAddress", {})
            address = email_data.get("address", "")
            if address:
                to_addresses.append(address)

        body_data = msg.get("body", {})
        body_content = body_data.get("content", "")

        email = {
            "provider": "outlook",
            "id": msg.get("id", ""),
            "thread_id": "",
            "from": sender_data.get("address", ""),
            "to": ", ".join(to_addresses),
            "subject": msg.get("subject", ""),
            "date": msg.get("receivedDateTime", ""),
            "snippet": msg.get("bodyPreview", ""),
            "body": body_content,
            "is_read": msg.get("isRead", False),
        }

        emails.append(email)

    return emails