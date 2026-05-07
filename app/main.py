from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.classifier import classify_text
from app.database import (
    init_db,
    migrate_db,
    save_email,
    get_saved_emails,
    get_email_by_provider_id,
    add_feedback,
    get_all_settings,
    save_many_settings,
)
from app.email_logic import detect_context, build_email_text
from app.gmail_service import (
    get_gmail_auth_url,
    handle_gmail_callback,
    get_gmail_emails,
    send_gmail_reply,
)
from app.outlook_service import (
    get_outlook_auth_url,
    handle_outlook_callback,
    get_outlook_emails,
)
from app.priority_engine import apply_user_priority_rules
from app.settings_service import DEFAULT_SETTINGS, merge_settings, normalize_list
from app.training_service import retrain_model, append_feedback_to_dataset


BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"

app = FastAPI(title="EmailPriority Launcher")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()
migrate_db()

app.mount("/web", StaticFiles(directory=str(WEB_DIR)), name="web")


@app.get("/")
def home():
    return FileResponse(WEB_DIR / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/settings")
def get_settings():
    saved = get_all_settings()
    settings = merge_settings(saved)

    return {
        "settings": settings,
        "onboarding_completed": bool(settings.get("onboarding_completed", False)),
    }


@app.post("/settings")
def save_settings(payload: dict):
    settings = {
        "onboarding_completed": True,
        "vip_senders": normalize_list(payload.get("vip_senders")),
        "high_keywords": normalize_list(payload.get("high_keywords")),
        "medium_keywords": normalize_list(payload.get("medium_keywords")),
        "low_keywords": normalize_list(payload.get("low_keywords")),
        "spam_keywords": normalize_list(payload.get("spam_keywords")),
        "priority_contexts": payload.get(
            "priority_contexts",
            DEFAULT_SETTINGS["priority_contexts"],
        ),
    }

    for key, default_value in DEFAULT_SETTINGS.items():
        if key not in settings:
            settings[key] = default_value

    save_many_settings(settings)

    return {
        "ok": True,
        "settings": settings,
    }


@app.post("/settings/reset")
def reset_settings():
    save_many_settings(DEFAULT_SETTINGS)

    return {
        "ok": True,
        "settings": DEFAULT_SETTINGS,
    }


@app.get("/auth/gmail")
def auth_gmail():
    url = get_gmail_auth_url()
    return RedirectResponse(url)


@app.get("/auth/gmail/callback")
def auth_gmail_callback(code: str):
    try:
        handle_gmail_callback(code)
        return RedirectResponse("/")
    except Exception as e:
        return {
            "error": "Error conectando Gmail",
            "detail": str(e),
        }


@app.get("/auth/outlook")
def auth_outlook():
    try:
        url = get_outlook_auth_url()
        return RedirectResponse(url)
    except Exception as e:
        return {
            "error": "Outlook todavía no está configurado",
            "detail": str(e),
        }


@app.get("/auth/outlook/callback")
def auth_outlook_callback(code: str):
    try:
        handle_outlook_callback(code)
        return RedirectResponse("/")
    except Exception as e:
        return {
            "error": "Error conectando Outlook",
            "detail": str(e),
        }


@app.post("/sync")
def sync_emails(
    gmail: bool = Query(True),
    outlook: bool = Query(False),
    limit: int = Query(30),
):
    all_emails = []
    errors = []

    settings = merge_settings(get_all_settings())

    if gmail:
        try:
            gmail_emails = get_gmail_emails(max_results=limit)
            all_emails.extend(gmail_emails)
        except Exception as e:
            errors.append(f"Gmail: {str(e)}")

    if outlook:
        try:
            outlook_emails = get_outlook_emails(max_results=limit)
            all_emails.extend(outlook_emails)
        except Exception as e:
            errors.append(f"Outlook: {str(e)}")

    processed = []

    for email in all_emails:
        text = build_email_text(email)

        model_priority = classify_text(text)
        context = detect_context(text)

        email["model_priority"] = model_priority
        email["context"] = context

        final_priority = apply_user_priority_rules(
            email=email,
            model_priority=model_priority,
            settings=settings,
        )

        email["priority"] = final_priority

        save_email(email)
        processed.append(email)

    return {
        "total": len(processed),
        "emails": processed,
        "errors": errors,
    }


@app.get("/emails")
def list_emails(
    priority: str = Query("todas"),
    context: str = Query("todos"),
):
    emails = get_saved_emails(priority=priority, context=context)

    return {
        "total": len(emails),
        "emails": emails,
    }


@app.post("/reply")
def reply_email(payload: dict):
    provider = payload.get("provider")
    email_id = payload.get("id")
    body = payload.get("body", "")

    if not provider or not email_id:
        return {
            "ok": False,
            "error": "Faltan provider o id",
        }

    if not body.strip():
        return {
            "ok": False,
            "error": "El cuerpo de la respuesta está vacío",
        }

    email = get_email_by_provider_id(provider, email_id)

    if not email:
        return {
            "ok": False,
            "error": "No se encontró el correo en la base de datos",
        }

    if provider == "gmail":
        sent = send_gmail_reply(
            to=email["from"],
            subject=email["subject"],
            body=body,
            thread_id=email.get("thread_id"),
        )

        return {
            "ok": True,
            "provider": "gmail",
            "sent": sent,
        }

    return {
        "ok": False,
        "error": f"Responder con {provider} todavía no está implementado",
    }


@app.post("/feedback")
def feedback_email(payload: dict):
    provider = payload.get("provider")
    email_id = payload.get("id")
    label = payload.get("label")

    allowed_labels = {"alta", "media", "baja", "spam"}

    if label not in allowed_labels:
        return {
            "ok": False,
            "error": "Etiqueta no válida. Usa alta, media, baja o spam.",
        }

    email = get_email_by_provider_id(provider, email_id)

    if not email:
        return {
            "ok": False,
            "error": "No se encontró el correo",
        }

    text = build_email_text(email)

    add_feedback(
        provider=provider,
        provider_email_id=email_id,
        text=text,
        label=label,
    )

    append_feedback_to_dataset(text, label)

    return {
        "ok": True,
        "message": f"Correo marcado como {label}",
    }


@app.post("/retrain")
def retrain():
    try:
        result = retrain_model()
        return {
            "ok": True,
            "message": "Modelo reentrenado correctamente",
            "result": result,
        }
    except Exception as e:
        return {
            "ok": False,
            "error": str(e),
        }


@app.post("/classify")
def classify_manual(payload: dict):
    text = payload.get("text", "")

    priority = classify_text(text)
    context = detect_context(text)

    return {
        "priority": priority,
        "context": context,
    }