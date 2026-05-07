import tensorflow as tf
import cv2
import numpy as np
import sys
from pathlib import Path
import json
import os

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
MODEL_PATH = PROJECT_DIR / "model" / "plant_disease_model.h5"
CLASS_NAMES_PATH = PROJECT_DIR / "model" / "class_names.json"

model = None

classes = [
"blight",
"healthy",
"powdery",
"rust"
]

DISEASE_TIPS = {
    "blight": "Remove infected leaves and avoid overwatering. Apply a copper-based fungicide if spread is visible.",
    "powdery": "Improve airflow and reduce humidity around plants. Use sulfur or neem-based treatment.",
    "rust": "Prune affected areas, avoid wet foliage at night, and use approved rust-control fungicide.",
    "healthy": "Plant appears healthy. Continue balanced irrigation and routine inspection every 3-4 days.",
}


def load_classes():
    if CLASS_NAMES_PATH.exists():
        try:
            data = json.loads(CLASS_NAMES_PATH.read_text(encoding="utf-8"))
            ordered = [name for _, name in sorted(((int(k), v) for k, v in data.items()), key=lambda x: x[0])]
            if ordered:
                return ordered
        except Exception:
            pass
    return classes

def load_model():
    global model
    if model is None:
        try:
            model = tf.keras.models.load_model(str(MODEL_PATH))
        except Exception as e:
            raise RuntimeError(f"Failed to load model: {str(e)}")
    return model

def predict(image_path):
    m = load_model()
    class_labels = load_classes()
    confidence_threshold = float(os.getenv("DISEASE_MIN_CONFIDENCE", "0.60"))
    
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError("Could not read image. Please upload a valid image file.")

    img = cv2.resize(img,(224,224))
    img = img/255.0

    img = np.reshape(img,(1,224,224,3))

    pred = m.predict(img, verbose=0)[0]
    best_idx = int(np.argmax(pred))
    best_label = class_labels[best_idx]
    best_conf = float(pred[best_idx])

    top_indices = np.argsort(pred)[::-1][:3]
    top_predictions = [
        {
            "label": class_labels[int(i)],
            "confidence": round(float(pred[int(i)]), 4),
        }
        for i in top_indices
    ]

    # Confidence gating helps avoid overconfident wrong answers on low-quality images.
    if best_conf < confidence_threshold:
        return {
            "disease": "uncertain",
            "confidence": round(best_conf, 4),
            "top_predictions": top_predictions,
            "advice": "Low confidence result. Capture a clearer close-up in daylight and retry.",
        }

    return {
        "disease": best_label,
        "confidence": round(best_conf, 4),
        "top_predictions": top_predictions,
        "advice": DISEASE_TIPS.get(best_label, "Monitor crop and consult an agronomist if symptoms worsen."),
    }


if __name__ == "__main__":
    default_image = PROJECT_DIR / "dataset" / "healthy" / "healthy.jpg"
    image_path = sys.argv[1] if len(sys.argv) > 1 else str(default_image)
    print(predict(image_path))