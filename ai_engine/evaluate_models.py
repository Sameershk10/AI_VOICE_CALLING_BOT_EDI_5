"""Evaluate saved models on the supplied held-out test sets."""
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score

ROOT = Path(__file__).resolve().parent


def evaluate(name, path, text_column, label_column):
    data = pd.read_csv(path).dropna(subset=[text_column, label_column])
    data = data[data[text_column].astype(str).str.strip().ne("")]
    model = joblib.load(ROOT / "models" / f"{name}.joblib")
    predicted = model.predict(data[text_column].astype(str))
    labels = data[label_column].astype(str)
    print(f"{name}: n={len(data)} accuracy={accuracy_score(labels, predicted):.4f} "
          f"macro_f1={f1_score(labels, predicted, average='macro', zero_division=0):.4f}")


if __name__ == "__main__":
    evaluate("conversation_intent", ROOT / "datasets/conversation_intent/test.csv", "text", "intent")
    for language in ("hindi", "marathi"):
        evaluate(f"sentiment_{language}", ROOT / f"datasets/sentiment/{language}_test.csv",
                 "INDIC REVIEW", "LABEL")
