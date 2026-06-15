import pytest
from unittest.mock import MagicMock, patch
import pandas as pd
from fastapi.testclient import TestClient

mock_model = MagicMock()
mock_model.predict_proba.return_value = [[0.95, 0.05]]
mock_model.predict.return_value = [0]

# Pre-mock loading of scaler stats and model object
with patch("joblib.load", return_value=mock_model), \
     patch("src.processing.data_processing.load_scaler_stats") as mock_load_stats:
    
    mock_load_stats.return_value = {
        "avg_time": 94000.0,
        "std_time": 47000.0,
        "avg_amount": 88.0,
        "std_amount": 250.0
    }
    
    from src.api.app import app
    from src.api.schemas import TransactionInput
    from src.processing.data_processing import preprocess_transaction

client = TestClient(app)

@pytest.fixture
def mock_transaction():
    payload = {
        "transaction_time": 1000.0,
        "amount": 50.0,
    }
    for i in range(1, 29):
        payload[f"V{i}"] = 0.5
    return payload

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "model_loaded" in data
    assert "scaler_loaded" in data

def test_preprocess_transaction(mock_transaction):
    tx = TransactionInput(**mock_transaction)
    df = preprocess_transaction(tx.dict())
    assert isinstance(df, pd.DataFrame)
    assert df.shape == (1, 30)
    assert "scaled_time" in df.columns
    assert "scaled_amount" in df.columns
    assert "V1" in df.columns
    assert "V28" in df.columns

@patch("src.api.app.model")
def test_predict_endpoint_legit(mock_app_model, mock_transaction):
    mock_app_model.predict_proba.return_value = [[0.98, 0.02]]
    mock_app_model.predict.return_value = [0]
    
    response = client.post("/predict", json=mock_transaction)
    assert response.status_code == 200
    data = response.json()
    assert data["is_fraud"] == 0
    assert data["fraud_probability"] == pytest.approx(0.02)
    assert "normal" in data["message"].lower()

@patch("src.api.app.model")
def test_predict_endpoint_fraud(mock_app_model, mock_transaction):
    mock_app_model.predict_proba.return_value = [[0.15, 0.85]]
    mock_app_model.predict.return_value = [1]
    
    response = client.post("/predict", json=mock_transaction)
    assert response.status_code == 200
    data = response.json()
    assert data["is_fraud"] == 1
    assert data["fraud_probability"] == pytest.approx(0.85)
    assert "high risk" in data["message"].lower()

def test_predict_endpoint_validation_error():
    payload = {"transaction_time": 1000.0}
    response = client.post("/predict", json=payload)
    assert response.status_code == 422

@patch("src.api.app.model")
@patch("shap.Explainer")
def test_explain_endpoint(mock_shap_explainer, mock_app_model, mock_transaction):
    mock_explanation = MagicMock()
    mock_explanation.base_values = [0.1]
    
    mock_slice = MagicMock()
    import numpy as np
    mock_slice.values = np.array([0.05] * 30)
    mock_explanation.__getitem__.return_value = mock_slice
    
    mock_explainer_instance = MagicMock()
    mock_explainer_instance.return_value = mock_explanation
    mock_shap_explainer.return_value = mock_explainer_instance
    
    response = client.post("/explain", json=mock_transaction)
    assert response.status_code == 200
    data = response.json()
    assert "prediction_base_value" in data
    assert "shap_explanation" in data
    assert len(data["shap_explanation"]) == 30
    assert data["shap_explanation"][0][0] in ["scaled_time", "scaled_amount", "V1"]
