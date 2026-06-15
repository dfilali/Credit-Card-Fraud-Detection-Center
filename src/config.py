import os
from pathlib import Path

# Central Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "creditcard.duckdb"
MODEL_DIR = PROJECT_ROOT / "models"
MODEL_PATH = MODEL_DIR / "best_model.joblib"
SCALER_STATS_PATH = MODEL_DIR / "scaler_stats.json"
DBT_DIR = PROJECT_ROOT / "dbt_project"

# ML Model Columns
FEATURE_COLS = ['scaled_time', 'scaled_amount'] + [f'V{i}' for i in range(1, 29)]
TARGET_COL = 'is_fraud'

# Default scaler fallback parameters (from training data statistics)
DEFAULT_STATS = {
    "avg_time": 94813.8596,
    "std_time": 47488.1460,
    "avg_amount": 88.3496,
    "std_amount": 250.1201
}
