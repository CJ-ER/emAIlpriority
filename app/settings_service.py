DEFAULT_SETTINGS = {
    "onboarding_completed": False,
    "vip_senders": [],
    "high_keywords": [
        "urgente",
        "importante",
        "plazo",
        "deadline",
        "entrevista",
        "reunión",
        "reunion",
        "contraseña",
        "seguridad",
        "verificación",
        "verificacion",
        "pago pendiente",
    ],
    "medium_keywords": [
        "universidad",
        "uah",
        "trabajo",
        "factura",
        "pedido",
        "documento",
        "matrícula",
        "matricula",
        "prácticas",
        "practicas",
    ],
    "low_keywords": [
        "recordatorio",
        "notificación",
        "notificacion",
        "actualización",
        "actualizacion",
    ],
    "spam_keywords": [
        "newsletter",
        "promoción",
        "promocion",
        "descuento",
        "rebajas",
        "unsubscribe",
        "publicidad",
        "oferta exclusiva",
    ],
    "priority_contexts": {
        "trabajo": "media",
        "estudios": "media",
        "finanzas": "alta",
        "seguridad": "alta",
        "compras": "baja",
        "promociones": "spam",
        "personal": "media",
        "general": "media",
    },
}


def normalize_list(value):
    if value is None:
        return []

    if isinstance(value, list):
        return [str(item).strip().lower() for item in value if str(item).strip()]

    if isinstance(value, str):
        return [item.strip().lower() for item in value.split(",") if item.strip()]

    return []


def merge_settings(user_settings: dict | None):
    settings = DEFAULT_SETTINGS.copy()

    if not user_settings:
        return settings

    for key, value in user_settings.items():
        if key in settings:
            settings[key] = value

    return settings