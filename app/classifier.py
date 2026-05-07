from pathlib import Path
import pickle
import joblib


BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = BASE_DIR / "model.pkl"
VECTORIZER_PATH = BASE_DIR / "vectorizer.pkl"

model = None
vectorizer = None


def safe_load(path: Path):
    if not path.exists():
        return None

    try:
        return joblib.load(path)
    except Exception:
        pass

    try:
        with open(path, "rb") as f:
            return pickle.load(f)
    except Exception as e:
        raise RuntimeError(f"No se pudo cargar {path.name}: {e}")


def load_model():
    global model, vectorizer

    if model is not None and vectorizer is not None:
        return model, vectorizer

    model = safe_load(MODEL_PATH)
    vectorizer = safe_load(VECTORIZER_PATH)

    return model, vectorizer


def normalize_priority(prediction):
    value = str(prediction).lower().strip()

    if value in {
        "alta",
        "alto",
        "high",
        "urgent",
        "urgente",
        "importante",
        "important",
        "2",
    }:
        return "alta"

    if value in {
        "media",
        "medio",
        "medium",
        "normal",
        "1",
    }:
        return "media"

    if value in {
        "baja",
        "bajo",
        "low",
        "0",
    }:
        return "baja"

    if value in {
        "spam",
        "promo",
        "promocion",
        "promoción",
        "publicidad",
    }:
        return "spam"

    return "media"


def fallback_priority(text: str):
    text = text.lower()

    high_keywords = [
        "urgente",
        "importante",
        "plazo",
        "deadline",
        "pago pendiente",
        "factura vencida",
        "contraseña",
        "password",
        "seguridad",
        "verificación",
        "verificacion",
        "código",
        "codigo",
        "recuperar cuenta",
        "entrevista",
        "reunión",
        "reunion",
        "cita",
        "acción requerida",
        "accion requerida",
    ]

    medium_keywords = [
        "universidad",
        "uah",
        "trabajo",
        "factura",
        "pedido",
        "documento",
        "matrícula",
        "matricula",
        "clase",
        "prácticas",
        "practicas",
        "oferta",
        "envío",
        "envio",
        "confirmación",
        "confirmacion",
    ]

    spam_keywords = [
        "newsletter",
        "promoción",
        "promocion",
        "descuento",
        "publicidad",
        "rebajas",
        "unsubscribe",
        "cancelar suscripción",
        "oferta exclusiva",
        "black friday",
        "cupón",
        "cupon",
    ]

    low_keywords = [
        "notificación",
        "notificacion",
        "recordatorio",
        "actualización",
        "actualizacion",
    ]

    if any(word in text for word in high_keywords):
        return "alta"

    if any(word in text for word in medium_keywords):
        return "media"

    if any(word in text for word in spam_keywords):
        return "spam"

    if any(word in text for word in low_keywords):
        return "baja"

    return "media"


def classify_text(text: str):
    try:
        loaded_model, loaded_vectorizer = load_model()
    except Exception as e:
        print(f"[AVISO] No se pudo cargar el modelo. Usando fallback. Error: {e}")
        return fallback_priority(text)

    if loaded_model is None or loaded_vectorizer is None:
        return fallback_priority(text)

    try:
        x = loaded_vectorizer.transform([text])
        prediction = loaded_model.predict(x)[0]
        return normalize_priority(prediction)
    except Exception as e:
        print(f"[AVISO] Error clasificando con el modelo. Usando fallback. Error: {e}")
        return fallback_priority(text)


class EmailClassifier:
    def __init__(self):
        load_model()

    def classify(self, text: str):
        return classify_text(text)

    def predict(self, text: str):
        return classify_text(text)