import json
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score

DATASET_PATH = "dataset.jsonl"

def load_dataset(path):
    texts = []
    labels = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            item = json.loads(line)
            text = (item["subject"] + " " + item["body"]).strip()
            texts.append(text)
            labels.append(item["label"])
    return texts, labels

def train_model():
    print("📥 Cargando dataset...")
    X, y = load_dataset(DATASET_PATH)

    print(f"Total de ejemplos: {len(X)}")

    print("📊 Dividiendo en train/test...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print("🔤 Creando vectorizador TF-IDF...")
    vectorizer = TfidfVectorizer(
        lowercase=True,
        stop_words="english",
        max_features=5000,
        ngram_range=(1, 2)
    )

    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    print("🤖 Entrenando modelo Logistic Regression...")
    model = LogisticRegression(max_iter=300)
    model.fit(X_train_vec, y_train)

    print("📈 Evaluando modelo...")
    y_pred = model.predict(X_test_vec)

    print("\n=== RESULTADOS ===")
    print(classification_report(y_test, y_pred))
    print("Accuracy:", accuracy_score(y_test, y_pred))

    print("💾 Guardando modelo...")
    joblib.dump(model, "model.pkl")
    joblib.dump(vectorizer, "vectorizer.pkl")

    print("\n🎉 Modelo entrenado y guardado correctamente.")

if __name__ == "__main__":
    train_model()