import os
import sys
import subprocess
from prefect import flow, task
from pathlib import Path

# Resolve project root and add it to sys.path to allow src.* imports
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import DBT_DIR

@task(name="1. Ingest Raw Data")
def run_ingestion():
    print("--- Starting Ingestion ---")
    from src.pipeline.ingest import ingest_raw_data
    ingest_raw_data()
    print("--- Ingestion Complete ---")

@task(name="2. Run dbt Transformations & Tests")
def run_dbt():
    print("--- Starting dbt Run ---")
    
    # Locate dbt executable
    dbt_bin = Path(sys.executable).parent / "dbt"
    if not dbt_bin.exists():
        dbt_cmd = [sys.executable, "-m", "dbt"]
    else:
        dbt_cmd = [str(dbt_bin)]

    # 1. Execute dbt Run
    run_cmd = dbt_cmd + ["run", "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)]
    print(f"Running command: {' '.join(run_cmd)}")
    
    result = subprocess.run(run_cmd, capture_output=True, text=True)
    print(result.stdout)
    if result.returncode != 0:
        print("Error during dbt run:")
        print(result.stderr)
        raise RuntimeError(f"dbt run failed with exit code {result.returncode}")
        
    print("--- dbt Run Complete ---")
    
    # 2. Execute dbt Test
    print("--- Starting dbt Test ---")
    test_cmd = dbt_cmd + ["test", "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)]
    print(f"Running command: {' '.join(test_cmd)}")
    
    test_result = subprocess.run(test_cmd, capture_output=True, text=True)
    print(test_result.stdout)
    if test_result.returncode != 0:
        print("Error during dbt test:")
        print(test_result.stderr)
        raise RuntimeError(f"dbt test failed with exit code {test_result.returncode}")
        
    print("--- dbt Test Complete ---")

@task(name="3. Train & Evaluate Models")
def run_training():
    print("--- Starting Model Training ---")
    from src.pipeline.train import train_all_models
    train_all_models()
    print("--- Model Training Complete ---")

@flow(name="Fraud Detection MLOps Pipeline")
def fraud_detection_pipeline():
    run_ingestion()
    run_dbt()
    run_training()

if __name__ == "__main__":
    fraud_detection_pipeline()
