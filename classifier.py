import pickle

# Cargar vectorizador
with open("vectorizer.pkl", "rb") as f:
    vectorizer = pickle.load(f)

# Cargar modelo
with open("model.pkl", "rb") as f:
    model = pickle.load(f)

def classify_email(subject, body):
    text = subject + " " + body
    X = vectorizer.transform([text])
    pred = model.predict(X)[0]

    # Ajusta si tu modelo usa otras etiquetas
    mapping = {
        0: "low",
        1: "medium",
        2: "high"
    }

    return mapping.get(pred, "unknown")