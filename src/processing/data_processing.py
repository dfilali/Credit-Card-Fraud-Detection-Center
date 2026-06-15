import json
import pandas as pd
from src.config import SCALER_STATS_PATH, DEFAULT_STATS, FEATURE_COLS

def load_scaler_stats() -> dict:
    """Loads average/std statistics for Time and Amount scaling.
    Falls back to hardcoded defaults if JSON is missing.
    """
    if SCALER_STATS_PATH.exists():
        try:
            with open(SCALER_STATS_PATH, 'r') as f:
                stats = json.load(f)
                # Quick schema integrity check
                required_keys = ["avg_time", "std_time", "avg_amount", "std_amount"]
                if all(k in stats for k in required_keys):
                    return stats
        except Exception as e:
            print(f"Warning: Failed to load scaler stats from {SCALER_STATS_PATH}: {e}")
    
    return DEFAULT_STATS

def preprocess_transaction(tx_data: dict, stats: dict = None) -> pd.DataFrame:
    """Transforms raw transaction dictionary into scaled feature DataFrame for model scoring.
    """
    if stats is None:
        stats = load_scaler_stats()
        
    avg_time = stats.get("avg_time", DEFAULT_STATS["avg_time"])
    std_time = stats.get("std_time", DEFAULT_STATS["std_time"])
    avg_amount = stats.get("avg_amount", DEFAULT_STATS["avg_amount"])
    std_amount = stats.get("std_amount", DEFAULT_STATS["std_amount"])
    
    # Extract keys safely
    raw_time = tx_data.get("transaction_time", 0.0)
    raw_amount = tx_data.get("amount", 0.0)
    
    scaled_time = (raw_time - avg_time) / std_time
    scaled_amount = (raw_amount - avg_amount) / std_amount
    
    # Initialize features mapping
    features = {
        "scaled_time": scaled_time,
        "scaled_amount": scaled_amount
    }
    
    # Map V1 - V28
    for i in range(1, 29):
        features[f"V{i}"] = tx_data.get(f"V{i}", 0.0)
        
    # Return features ordered strictly according to training FEATURE_COLS
    df = pd.DataFrame([features])
    return df[FEATURE_COLS]
