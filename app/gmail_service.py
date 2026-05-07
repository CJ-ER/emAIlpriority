import base64
import os
import re
from pathlib import Path
from email.mime.text import MIMEText
from html import unescape

from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build


load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
]

CREDENTIALS_PATH = BASE_DIR / os.getenv("GOOGLE_CLIENT_SECRET_FILE", "credentials.json")
TOKEN_PATH = BASE_DIR / os.getenv("GOOGLE_TOKEN_FILE", "token.json")

REDIRECT_URI = "http://localhost:8000/auth/gmail/callback"


def create_flow():
    return Flow.from_client_secrets_file(
        str(CREDENTIALS_PATH),
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI,
        autogenerate_code_verifier=False,
    )


def get_gmail_auth_url():
    if not CREDENTIALS_PATH.exists():
        raise RuntimeError(f"No existe credentials.json en: {CREDENTIALS_PATH}")

    flow = create_flow()

    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )

    return auth_url


def handle_gmail_callback(code: str):
    if not CREDENTIALS_PATH.exists():
        raise RuntimeError(f"No existe credentials.json en: {CREDENTIALS_PATH}")

    flow = create_flow()

    try:
        flow.fetch_token(code=code)
    except Exception as e:
        raise RuntimeError(f"Error obteniendo token de Google: {e}")

    creds = flow.credentials
    TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")

    return True


def get_gmail_service():
    creds = None

    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if not creds:
        raise RuntimeError("Gmail no está conectado todavía. Entra en /auth/gmail.")

    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")

    return build("gmail", "v1", credentials=creds)


def decode_body(data):
    if not data:
        return ""

    try:
        decoded_bytes = base64.urlsafe_b64decode(data.encode("utf-8"))
        return decoded_bytes.decode("utf-8", errors="ignore")
    except Exception:
        return ""


def html_to_text(html: str):
    if not html:
        return ""

    text = html

    # Quitar scripts, estilos y comentarios
    text = re.sub(r"(?is)<script.*?>.*?</script>", "", text)
    text = re.sub(r"(?is)<style.*?>.*?</style>", "", text)
    text = re.sub(r"(?is)<!--.*?-->", "", text)

    # Convertir saltos HTML a saltos reales
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?i)</p\s*>", "\n\n", text)
    text = re.sub(r"(?i)</div\s*>", "\n", text)
    text = re.sub(r"(?i)</li\s*>", "\n", text)
    text = re.sub(r"(?i)<li\s*>", "- ", text)

    # Quitar cualquier etiqueta restante
    text = re.sub(r"<[^>]+>", "", text)

    # Decodificar entidades HTML: &nbsp; &amp; &lt; etc.
    text = unescape(text)
    text = text.replace("\xa0", " ")

    # Limpiar espacios
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text)

    return text.strip()


def extract_body(payload):
    plain_body = ""
    html_body = ""

    mime_type = payload.get("mimeType", "")

    if payload.get("body", {}).get("data"):
        decoded = decode_body(payload["body"]["data"])

        if mime_type == "text/html":
            html_body += decoded
        else:
            plain_body += decoded

    parts = payload.get("parts", [])

    for part in parts:
        part_mime = part.get("mimeType", "")

        if part.get("body", {}).get("data"):
            decoded = decode_body(part["body"]["data"])

            if part_mime == "text/plain":
                plain_body += "\n" + decoded
            elif part_mime == "text/html":
                html_body += "\n" + decoded

        if "parts" in part:
            nested = extract_body(part)
            if nested:
                plain_body += "\n" + nested

    if plain_body.strip():
        return plain_body.strip()

    if html_body.strip():
        return html_to_text(html_body)

    return ""


def get_header(headers, name):
    for header in headers:
        if header.get("name", "").lower() == name.lower():
            return header.get("value", "")
    return ""


def get_gmail_emails(max_results=30):
    service = get_gmail_service()

    result = (
        service.users()
        .messages()
        .list(
            userId="me",
            labelIds=["INBOX"],
            maxResults=max_results,
        )
        .execute()
    )

    messages = result.get("messages", [])
    emails = []

    for message in messages:
        msg = (
            service.users()
            .messages()
            .get(
                userId="me",
                id=message["id"],
                format="full",
            )
            .execute()
        )

        payload = msg.get("payload", {})
        headers = payload.get("headers", [])
        labels = msg.get("labelIds", [])

        body = extract_body(payload)

        email = {
            "provider": "gmail",
            "id": msg.get("id", ""),
            "thread_id": msg.get("threadId", ""),
            "from": get_header(headers, "From"),
            "to": get_header(headers, "To"),
            "subject": get_header(headers, "Subject"),
            "date": get_header(headers, "Date"),
            "snippet": msg.get("snippet", ""),
            "body": body,
            "is_read": "UNREAD" not in labels,
        }

        emails.append(email)

    return emails


def send_gmail_reply(to: str, subject: str, body: str, thread_id: str | None = None):
    service = get_gmail_service()

    if not subject.lower().startswith("re:"):
        subject = f"Re: {subject}"

    message = MIMEText(body, "plain", "utf-8")
    message["to"] = to
    message["subject"] = subject

    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

    payload = {
        "raw": raw,
    }

    if thread_id:
        payload["threadId"] = thread_id

    sent = (
        service.users()
        .messages()
        .send(
            userId="me",
            body=payload,
        )
        .execute()
    )

    return sent