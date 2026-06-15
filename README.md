# FinShield | Credit Card Fraud Detection Center 🛡️

FinShield is an enterprise-grade, end-to-end MLOps and Modern Data Stack solution designed to ingest, transform, evaluate, serve, and explain credit card transaction frauds. It bridges the gap between raw data storage and real-time inference using modern orchestration, tracking, and serving frameworks.

---

## 🏛️ Architecture & System Design

FinShield's modern stack is composed of five decoupled layers:

```mermaid
flowchart TD

    csv[Raw CSV File] -->|Ingestion: Python/DuckDB| db[(DuckDB Warehouse)]
    db -->|Transformations: dbt| stg[Staging Views]
    stg -->|Scaling & Log/Ratio| int[Intermediate Scaled Features]
    int -->|Aggregations| marts[Fraud Analytics Marts]
    int -->|Training: PyTest/mlflow| ml[MLflow Registry]
    ml -->|Best Model & Scaler Stats| api[FastAPI microservice]
    marts -->|Analytics BI| dashboard[Streamlit UI Dashboard]
    api -->|Real-Time Inference & SHAP| dashboard
    
    dashboard -->|MLOps Triggers| orchestrator[Prefect Pipeline Orchestrator]
    orchestrator -->|Triggers ETL & Train| csv

```

1. **Data Warehouse & ETL (`DuckDB` + `dbt`)**: duckdb handles ultra-fast in-process querying. dbt scales, standardizes, and organizes raw transaction feeds into analytics-ready marts.
2. **Orchestration (`Prefect`)**: Schedules and coordinates ingestion, dbt builds, and model retraining tasks in a unified DAG pipeline.
3. **ML Lifecycle (`MLflow`)**: Compares multiple classifiers (Logistic Regression, Random Forest, XGBoost, LightGBM, CatBoost) under stratified validation, logs evaluation metrics (PR-AUC, ROC-AUC, F1), and saves serialization artifacts.
4. **Serving Interface (`FastAPI` & `SHAP`)**: High-performance prediction endpoints coupled with SHAP tree explainer engine to deliver real-time risk percentages and model decision drivers.
5. **Visual Control Center (`Streamlit`)**: Richly styled visual dashboard utilizing interactive Plotly charts, risk gauges, SHAP bar charts, and a system executor panel.

---

## 📁 Repository Structure

The project has been refactored into a modular Python package:

```text
.
├── Dockerfile                  # API deployment build
├── README.md                   # This comprehensive manual
├── docker-compose.yml          # Local multi-service orchestrator (API, Streamlit, MLflow)
├── requirements.txt            # Project dependencies & testing tools
│
├── data/                       # Local database storage
│   ├── creditcard.duckdb       # DuckDB analytical warehouse
│   └── raw/                    # Raw source datasets (CSV)
│
├── dbt_project/                # dbt configuration & models
│   ├── dbt_project.yml         # dbt settings
│   ├── profiles.yml            # DuckDB adapter profile
│   └── models/                 # staging, intermediate, and marts schemas
│
├── models/                     # Registered models & scaler states
│   ├── best_model.joblib       # Best serialized model object (joblib)
│   └── scaler_stats.json       # Decoupled scaling metadata (Time/Amount)
│
├── notebooks/                  # Historical analysis & Jupyter notebooks
│
├── src/                        # Core codebase package
│   ├── config.py               # Constants, columns, paths, and fallbacks
│   ├── api/                    # FastAPI microservice
│   │   ├── app.py              # Endpoint routing and lifespan events
│   │   └── schemas.py          # Pydantic input/output schemas
│   ├── dashboard/              # Streamlit UI application
│   │   └── dashboard.py        # Analytics visualisations and MLOps triggers
│   ├── pipeline/               # MLOps pipelines
│   │   ├── ingest.py           # DuckDB Ingestion step
│   │   ├── train.py            # MLflow Multi-model training step
│   │   └── orchestrator.py     # Prefect pipeline runner
│   └── processing/             # Shared processing package
│       └── data_processing.py  # Centralized scaling and feature mapping
│
└── tests/                      # Automated test suite (pytest)
    ├── test_api.py             # FastAPI endpoints & validations
    └── test_pipeline.py        # Prefect tasks & dbt runners
```

---

## 🚀 Setup & Execution

### 1. Installation

Create a python environment and install all packages:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Ensure you have your raw dataset at `data/raw/creditcard.csv`. If it is missing, placing it in your standard `Downloads` folder will let the ingest script locate it.

### 2. Running Services Locally

Start the prediction API backend:
```bash
uvicorn src.api.app:app --reload --port 8000
```

Start the Streamlit analytics interface:
```bash
streamlit run src/dashboard/dashboard.py
```

### 3. Docker Compose Orchestration

Spin up the entire stack including the FastAPI prediction service, the Streamlit dashboard, and the MLflow dashboard with a single command:
```bash
docker compose up --build
```
- **Streamlit Interface**: `http://localhost:8501`
- **FastAPI Endpoints**: `http://localhost:8000`
- **MLflow Server**: `http://localhost:5000`

---

## ☁️ Azure Cloud Deployment

FinShield is pre-configured for deployment on Microsoft Azure via **Azure Container Apps** and **Azure Files** (for DuckDB database persistence) using Bicep.

1. **Deploy Bicep Infrastructure**:
   ```bash
   az group create --name finshield-mlops-rg --location westeurope
   az deployment group create --resource-group finshield-mlops-rg --template-file infra/main.bicep
   ```
2. **GitHub Actions CD**: Configure your `AZURE_CREDENTIALS` repository secret on GitHub to enable automated container building and releases to Container Apps on every push to the `main` branch. See details in the project walkthrough.

---

## 🧪 Testing Suite

Automated tests are written with `pytest` and mock backend database connections:

To execute the test suite:
```bash
pytest tests/ --cov=src -v
```