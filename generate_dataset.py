from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "dataset"
DATA_DIR.mkdir(exist_ok=True)

def create_slots(n_slots=50, seed=42):
    """Membuat 50 slot simulasi untuk area parkir kampus."""
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(1, n_slots + 1):
        # Membagi slot untuk mobil dan motor, sehingga keduanya didukung.
        vehicle_type = "Mobil" if i <= n_slots // 2 else "Motor"
        floor = int(rng.choice([1, 2, 3], p=[0.50, 0.30, 0.20]))
        distance = int(rng.integers(3, 46))
        covered = int(rng.choice([0, 1], p=[0.35, 0.65]))
        # Status adalah data simulasi; nantinya dapat berubah melalui aplikasi.
        available = int(rng.choice([0, 1], p=[0.30, 0.70]))
        rows.append({
            "slot_id": f"{'M' if vehicle_type == 'Mobil' else 'R'}{i:02d}",
            "vehicle_type": vehicle_type,
            "floor": floor,
            "distance_m": distance,
            "covered": covered,
            "is_available": available
        })
    return pd.DataFrame(rows)

def create_training_pairs(slots, n_pairs=3000, seed=123):
    """
    Membuat data latih pasangan preferensi pengguna-slot.
    Label 1 = slot cocok, 0 = slot kurang cocok.
    Label dibuat memakai aturan simulasi yang transparan.
    """
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(n_pairs):
        slot = slots.iloc[int(rng.integers(0, len(slots)))]
        requested_vehicle = str(rng.choice(["Mobil", "Motor"]))
        preferred_floor = int(rng.choice([1, 2, 3]))
        preferred_distance = int(rng.choice([5, 10, 15, 20, 30, 40]))
        prefer_covered = int(rng.choice([0, 1]))

        vehicle_match = int(slot["vehicle_type"] == requested_vehicle)
        floor_match = int(slot["floor"] == preferred_floor)
        # Nilai 1 berarti slot berada dalam jarak yang diharapkan pengguna.
        distance_match = max(0.0, 1.0 - abs(float(slot["distance_m"]) - preferred_distance) / 45.0)
        covered_match = int((not prefer_covered) or int(slot["covered"]) == 1)

        # Aturan label untuk membangun contoh pelatihan.
        suitability = (
            0.45 * vehicle_match
            + 0.20 * floor_match
            + 0.20 * distance_match
            + 0.15 * covered_match
        )
        label = int(suitability >= 0.62 and vehicle_match == 1)

        rows.append({
            "distance_m": int(slot["distance_m"]),
            "floor": int(slot["floor"]),
            "vehicle_match": vehicle_match,
            "covered": int(slot["covered"]),
            "floor_match": floor_match,
            "distance_match": round(distance_match, 4),
            "covered_match": covered_match,
            "label_suitable": label
        })
    return pd.DataFrame(rows)

if __name__ == "__main__":
    slots = create_slots()
    pairs = create_training_pairs(slots)
    slots.to_csv(DATA_DIR / "parking_slots.csv", index=False)
    pairs.to_csv(DATA_DIR / "training_pairs.csv", index=False)
    print("Dataset berhasil dibuat.")
    print(f"Jumlah slot: {len(slots)}")
    print(f"Jumlah pasangan data latih: {len(pairs)}")
    print(f"Distribusi label:\n{pairs['label_suitable'].value_counts().to_string()}")
    print(f"File tersimpan di: {DATA_DIR}")
