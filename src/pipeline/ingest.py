import shutil
import sys
import duckdb
from pathlib import Path

# Resolve project root and add it to sys.path to allow src.* imports
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import DATA_DIR, DB_PATH

# Possible external downloads paths
SOURCE_PATHS = [
    Path("/Users/filalidhia/Downloads/creditcard.csv"),
    Path("/Users/filalidhia/Archives/Datasets/creditcard.csv"),
]

def ingest_raw_data():
    """Locates the source CSV file and loads it into the DuckDB 'raw_transactions' table.
    """
    raw_data_dir = DATA_DIR / "raw"
    raw_data_dir.mkdir(parents=True, exist_ok=True)
    dest_file = raw_data_dir / "creditcard.csv"
    
    if not dest_file.exists():
        source_file = None
        for path in SOURCE_PATHS:
            if path.exists():
                source_file = path
                break
                
        if not source_file:
            raise FileNotFoundError(
                "Source 'creditcard.csv' not found locally or in downloads/archives. "
                "Please place it under data/raw/creditcard.csv."
            )
            
        print(f"Copying raw data from {source_file} to {dest_file}...")
        shutil.copy(source_file, dest_file)
    else:
        print(f"Raw data file already exists at {dest_file}.")

    print(f"Connecting to DuckDB database at {DB_PATH}...")
    con = duckdb.connect(str(DB_PATH))
    try:
        print("Creating raw_transactions table...")
        con.execute(f"""
            CREATE OR REPLACE TABLE raw_transactions AS 
            SELECT * FROM read_csv_auto('{dest_file}');
        """)
        
        count = con.execute("SELECT COUNT(*) FROM raw_transactions;").fetchone()[0]
        print(f"Ingested {count} transactions into 'raw_transactions' table.")
    finally:
        con.close()

if __name__ == "__main__":
    ingest_raw_data()
