def detect_context(text: str):
    text = text.lower()

    contexts = {
        "trabajo": [
            "trabajo",
            "empresa",
            "entrevista",
            "cv",
            "curriculum",
            "currículum",
            "oferta laboral",
            "selección",
            "seleccion",
            "rrhh",
            "recursos humanos",
            "contrato",
            "nómina",
            "nomina",
        ],
        "estudios": [
            "universidad",
            "uah",
            "matrícula",
            "matricula",
            "campus",
            "asignatura",
            "examen",
            "profesor",
            "beca",
            "grado",
            "master",
            "máster",
            "prácticas",
            "practicas",
        ],
        "finanzas": [
            "banco",
            "santander",
            "bbva",
            "caixabank",
            "bizum",
            "transferencia",
            "factura",
            "pago",
            "recibo",
            "deuda",
            "tarjeta",
            "cuenta bancaria",
        ],
        "seguridad": [
            "contraseña",
            "password",
            "verificación",
            "verificacion",
            "código",
            "codigo",
            "inicio de sesión",
            "login",
            "seguridad",
            "alerta",
            "acceso",
            "recuperar cuenta",
        ],
        "compras": [
            "amazon",
            "pedido",
            "envío",
            "envio",
            "paquete",
            "entrega",
            "seguimiento",
            "compra",
            "aliexpress",
            "wallapop",
            "ebay",
        ],
        "promociones": [
            "descuento",
            "oferta",
            "rebajas",
            "newsletter",
            "promoción",
            "promocion",
            "cupón",
            "cupon",
            "black friday",
            "unsubscribe",
            "cancelar suscripción",
        ],
        "personal": [
            "familia",
            "amigo",
            "quedamos",
            "cena",
            "cumpleaños",
            "cumple",
            "planes",
        ],
    }

    detected = []

    for context, keywords in contexts.items():
        if any(keyword in text for keyword in keywords):
            detected.append(context)

    if not detected:
        detected.append("general")

    return detected


def build_email_text(email: dict):
    return f"""
De: {email.get("from", "")}
Para: {email.get("to", "")}
Asunto: {email.get("subject", "")}
Resumen: {email.get("snippet", "")}
Cuerpo: {email.get("body", "")}
"""