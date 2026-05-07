import json
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from app.database import get_training_rows


BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_PATH = BASE_DIR / "dataset.jsonl"
MODEL_PATH = BASE_DIR / "model.pkl"
VECTORIZER_PATH = BASE_DIR / "vectorizer.pkl"


def read_dataset_jsonl():
    rows = []

    if not DATASET_PATH.exists():
        return rows

    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue

            try:
                item = json.loads(line)
            except Exception:
                continue

            text = item.get("text") or item.get("message") or item.get("email") or ""
            label = item.get("label") or item.get("priority") or ""

            if text and label:
                rows.append(
                    {
                        "text": text,
                        "label": label,
                    }
                )

    return rows


def append_feedback_to_dataset(text: str, label: str):
    item = {
        "text": text,
        "label": label,
    }

    with open(DATASET_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")


def retrain_model():
    dataset_rows = read_dataset_jsonl()
    feedback_rows = get_training_rows()

    rows = dataset_rows + feedback_rows

    if len(rows) < 5:
        raise RuntimeError("No hay suficientes datos para reentrenar el modelo.")

    texts = [row["text"] for row in rows]
    labels = [row["label"] for row in rows]

    vectorizer = TfidfVectorizer(
        lowercase=True,
        max_features=8000,
        ngram_range=(1, 2),
    )

    x = vectorizer.fit_transform(texts)

    model = LogisticRegression(
        max_iter=1000,
        class_weight="balanced",
    )

    model.fit(x, labels)

    joblib.dump(model, MODEL_PATH)
    joblib.dump(vectorizer, VECTORIZER_PATH)

    return {
        "total_samples": len(rows),
        "labels": sorted(list(set(labels))),
    }