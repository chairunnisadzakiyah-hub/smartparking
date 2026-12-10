from pathlib import Path
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "smart_parking.db"
SLOTS_CSV = ROOT / "dataset" / "parking_slots.csv"

def get_connection():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def initialize_database():
    if not SLOTS_CSV.exists():
        raise FileNotFoundError("Dataset slot belum ada. Jalankan generate_dataset.py.")
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS parking_slots (
                slot_id TEXT PRIMARY KEY,
                vehicle_type TEXT NOT NULL,
                floor INTEGER NOT NULL,
                distance_m INTEGER NOT NULL,
                covered INTEGER NOT NULL,
                is_available INTEGER NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS parking_history (
                history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                slot_id TEXT NOT NULL,
                vehicle_type TEXT NOT NULL,
                recommendation_score REAL NOT NULL,
                action_time TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM parking_slots").fetchone()[0]
        if count == 0:
            slots = pd.read_csv(SLOTS_CSV)
            slots.to_sql("parking_slots", conn, if_exists="append", index=False)

def get_slots():
    with get_connection() as conn:
        return pd.read_sql_query("SELECT * FROM parking_slots ORDER BY slot_id", conn)

def set_slot_status(slot_id, is_available):
    with get_connection() as conn:
        conn.execute(
            "UPDATE parking_slots SET is_available = ? WHERE slot_id = ?",
            (int(is_available), slot_id)
        )

def add_history(slot_id, vehicle_type, score):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO parking_history (slot_id, vehicle_type, recommendation_score) VALUES (?, ?, ?)",
            (slot_id, vehicle_type, float(score))
        )

def get_history():
    with get_connection() as conn:
        return pd.read_sql_query(
            "SELECT history_id, slot_id, vehicle_type, recommendation_score, action_time "
            "FROM parking_history ORDER BY history_id DESC LIMIT 100", conn
        )

def reset_demo_data():
    slots = pd.read_csv(SLOTS_CSV)
    with get_connection() as conn:
        conn.execute("DELETE FROM parking_slots")
        slots.to_sql("parking_slots", conn, if_exists="append", index=False)
