from __future__ import print_function
import base64
import os.path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from bs4 import BeautifulSoup
from classifier import classify_email   # 🔥 integración con tu modelo

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

def get_gmail_service():
    print("Iniciando lector de Gmail...")

    creds = None

    if os.path.exists("token.json"):
        print("Cargando token existente...")
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    if not creds or not creds.valid:
        print("No hay credenciales válidas, iniciando OAuth...")

        if creds and creds.expired and creds.refresh_token:
            print("Refrescando token...")
            creds.refresh(Request())
        else:
            print("Abriendo flujo OAuth...")
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=8080, open_browser=True)

        with open("token.json", "w") as token:
            token.write(creds.to_json())

    service = build("gmail", "v1", credentials=creds)
    return service


def get_last_emails(n=10):
    service = get_gmail_service()

    results = service.users().messages().list(userId="me", maxResults=n).execute()
    messages = results.get("messages", [])

    emails = []

    for msg in messages:
        msg_data = service.users().messages().get(
            userId="me", id=msg["id"], format="full"
        ).execute()

        payload = msg_data.get("payload", {})
        headers = payload.get("headers", [])

        subject = ""
        for h in headers:
            if h["name"] == "Subject":
                subject = h["value"]

        body = ""

        if "parts" in payload:
            for part in payload["parts"]:
                if part["mimeType"] in ["text/plain", "text/html"]:
                    data = part["body"].get("data")
                    if data:
                        raw_html = base64.urlsafe_b64decode(data).decode("utf-8")
                        soup = BeautifulSoup(raw_html, "html.parser")
                        body = soup.get_text(separator="\n")
        else:
            data = payload["body"].get("data")
            if data:
                raw_html = base64.urlsafe_b64decode(data).decode("utf-8")
                soup = BeautifulSoup(raw_html, "html.parser")
                body = soup.get_text(separator="\n")

        # 🔥 Clasificar prioridad
        priority = classify_email(subject, body)

        emails.append({
            "subject": subject,
            "body": body,
            "priority": priority
        })

    return emails


if __name__ == "__main__":
    print(">>> EJECUTANDO gmail_reader.py <<<")
    correos = get_last_emails(5)
    print(correos)