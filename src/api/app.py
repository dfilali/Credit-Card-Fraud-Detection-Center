import joblib
import pandas as pd
import numpy as np
from fastapi import FastAPI, HTTPException
from pathlib import Path

from src.config import MODEL_PATH
from src.processing.data_processing import load_scaler_stats, preprocess_transaction
from src.api.schemas import TransactionInput, PredictionOutput

app = FastAPI(
    title="FinShield API | Credit Card Fraud Detection Microservice",
    description="Enterprise API service to predict and explain credit card transaction frauds.",
    version="1.1.0"
)

# Global variables
model = None
scaler_stats = {}

@app.on_event("startup")
def startup_event():
    global model, scaler_stats
    print("Starting up FastAPI application...")
    
    # 1. Load serialization best model
    if not MODEL_PATH.exists():
        print(f"Warning: Model file not found at {MODEL_PATH}. API will start, but predictions will fail until a model is trained.")
    else:
        print(f"Loading trained model from {MODEL_PATH}...")
        model = joblib.load(MODEL_PATH)
        
    # 2. Load scaling statistics decoupled from DuckDB
    scaler_stats = load_scaler_stats()
    print(f"Decoupled scaling statistics loaded: {scaler_stats}")

@app.get("/")
def read_root():
    return {
        "status": "online",
        "model_loaded": model is not None,
        "scaler_loaded": len(scaler_stats) > 0,
        "scaler_source": "scaler_stats.json" if Path(MODEL_PATH.parent / "scaler_stats.json").exists() else "hardcoded_default"
    }

@app.post("/predict", response_model=PredictionOutput)
def predict(tx: TransactionInput):
    if model is None:
        raise HTTPException(status_code=503, detail="Model is not trained/loaded yet.")
        
    try:
        # Preprocess features using centralized data processing
        X_test = preprocess_transaction(tx.dict(), scaler_stats)
        
        # Predict probability & class
        proba = float(model.predict_proba(X_test)[0][1])
        prediction = int(model.predict(X_test)[0])
        
        msg = "High risk of fraud!" if prediction == 1 else "Transaction appears normal."
        
        return PredictionOutput(
            is_fraud=prediction,
            fraud_probability=proba,
            message=msg
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")

@app.post("/explain")
def explain(tx: TransactionInput):
    if model is None:
        raise HTTPException(status_code=503, detail="Model is not loaded.")
        
    try:
        import shap
        X_test = preprocess_transaction(tx.dict(), scaler_stats)
        
        # Compute SHAP values
        explainer = shap.Explainer(model)
        shap_values = explainer(X_test)
        
        importances = shap_values[0].values
        
        # Check binary classifier dimension (2D array [classes, features] vs 1D)
        if len(importances.shape) > 1 and importances.shape[-1] == 2:
            importances = importances[:, 1]
            
        feature_names = X_test.columns.tolist()
        shap_dict = {name: float(val) for name, val in zip(feature_names, importances)}
        
        # Sort by absolute SHAP values (descending) to find top drivers
        sorted_shap = sorted(shap_dict.items(), key=lambda item: abs(item[1]), reverse=True)
        
        base_val = shap_values.base_values[0]
        if hasattr(base_val, "__len__") or isinstance(base_val, np.ndarray):
            base_val = base_val[1]
            
        return {
            "prediction_base_value": float(base_val),
            "shap_explanation": sorted_shap
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Explainability error: {str(e)}")
