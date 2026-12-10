from pathlib import Path
import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "models" / "knn_model.pkl"

def load_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError("Model belum tersedia. Jalankan: python train_model.py")
    return joblib.load(MODEL_PATH)

def recommend_slots(slots, vehicle_type, preferred_floor, preferred_distance,
                    prefer_covered, top_n=5):
    """
    Mengurutkan slot kosong yang sesuai dengan kendaraan.
    Skor rekomendasi = probabilitas prediksi kelas 'cocok' dari KNN.
    """
    candidates = slots[
        (slots["is_available"] == 1) &
        (slots["vehicle_type"] == vehicle_type)
    ].copy()

    if candidates.empty:
        return candidates.assign(recommendation_score=pd.Series(dtype=float))

    candidates["vehicle_match"] = 1
    candidates["floor_match"] = (candidates["floor"] == preferred_floor).astype(int)
    candidates["distance_match"] = (
        1 - (candidates["distance_m"] - preferred_distance).abs() / 45
    ).clip(0, 1)
    candidates["covered_match"] = (
        1 if not prefer_covered else candidates["covered"].astype(int)
    )

    features = [
        "distance_m", "floor", "vehicle_match", "covered",
        "floor_match", "distance_match", "covered_match"
    ]
    bundle = load_model()
    model = bundle["model"]

    probabilities = model.predict_proba(candidates[features])
    class_labels = list(model.named_steps["knn"].classes_)
    suitable_index = class_labels.index(1) if 1 in class_labels else None
    if suitable_index is None:
        candidates["recommendation_score"] = 0.0
    else:
        candidates["recommendation_score"] = probabilities[:, suitable_index]

    candidates = candidates.sort_values(
        ["recommendation_score", "distance_m"],
        ascending=[False, True]
    )
    return candidates.head(top_n).reset_index(drop=True)
