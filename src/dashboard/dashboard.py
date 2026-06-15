import streamlit as st
import sys
import os
from pathlib import Path

# Resolve project root and add it to sys.path to allow src.* imports
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import duckdb
import pandas as pd
import requests
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import subprocess

from src.config import DB_PATH

# Resolve backend URL
API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(
    page_title="FinShield | Fraud Detection Center",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling (Glassmorphism & harmonized dark palette)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif;
    }
    
    /* Global Background and Style Customizations */
    .stApp {
        background-color: #0E1117;
        color: #E0E0E0;
    }
    
    /* Header Gradient styling */
    .main-header {
        font-family: 'Outfit', sans-serif;
        font-weight: 700;
        background: linear-gradient(90deg, #FF4B4B 0%, #FF8F8F 50%, #FFD07B 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 5px;
        font-size: 3rem;
    }
    
    .sub-header {
        font-size: 1.1rem;
        color: #888896;
        margin-bottom: 30px;
    }
    
    /* KPI Card styling with glassmorphism */
    .kpi-container {
        display: flex;
        gap: 20px;
        margin-bottom: 25px;
        flex-wrap: wrap;
    }
    
    .kpi-card {
        flex: 1;
        min-width: 200px;
        background: rgba(255, 255, 255, 0.03);
        border-radius: 12px;
        padding: 20px;
        border: 1px solid rgba(255, 255, 255, 0.08);
        box-shadow: 0 4px 30px rgba(0, 0, 0, 0.2);
        backdrop-filter: blur(5px);
        -webkit-backdrop-filter: blur(5px);
        transition: transform 0.3s ease, border-color 0.3s ease;
    }
    
    .kpi-card:hover {
        transform: translateY(-5px);
        border-color: rgba(255, 75, 75, 0.4);
    }
    
    .kpi-title {
        font-size: 0.9rem;
        text-transform: uppercase;
        letter-spacing: 1.5px;
        color: #888896;
        margin-bottom: 8px;
    }
    
    .kpi-value {
        font-size: 2rem;
        font-weight: 700;
        color: #FFFFFF;
        margin-bottom: 5px;
    }
    
    .kpi-delta {
        font-size: 0.85rem;
        font-weight: 600;
    }
    
    .kpi-delta.negative {
        color: #FF4B4B;
    }
    
    .kpi-delta.positive {
        color: #29B6F6;
    }
    
    .kpi-delta.neutral {
        color: #9E9E9E;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def get_analytics_data():
    if not DB_PATH.exists():
        return None
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        # Load from the dbt mart
        df_mart = con.execute("SELECT * FROM mart_fraud_analytics;").fetchdf()
        
        # Load summary KPIs
        kpis = con.execute("""
            SELECT 
                COUNT(*) as total_count,
                SUM(is_fraud) as fraud_count,
                SUM(amount) as total_amt,
                SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END) as fraud_amt
            FROM stg_transactions
        """).fetchdf()
        con.close()
        return {"mart": df_mart, "kpis": kpis}
    except Exception as e:
        con.close()
        st.error(f"Error fetching data from DuckDB: {e}")
        return None

def fetch_sample_transactions():
    if not DB_PATH.exists():
        return pd.DataFrame()
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        # Fetch sample normal and fraud transactions
        df_normal = con.execute("SELECT scaled_time as transaction_time, amount, V1, V2, V3, V4, V5, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15, V16, V17, V18, V19, V20, V21, V22, V23, V24, V25, V26, V27, V28, is_fraud FROM int_scaled_features WHERE is_fraud = 0 LIMIT 10;").fetchdf()
        df_fraud = con.execute("SELECT scaled_time as transaction_time, amount, V1, V2, V3, V4, V5, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15, V16, V17, V18, V19, V20, V21, V22, V23, V24, V25, V26, V27, V28, is_fraud FROM int_scaled_features WHERE is_fraud = 1 LIMIT 10;").fetchdf()
        con.close()
        return pd.concat([df_normal, df_fraud]).reset_index(drop=True)
    except Exception as e:
        con.close()
        return pd.DataFrame()

# Sidebar: MLOps Control Panel & Health Checks
st.sidebar.markdown("### 🛡️ FinShield Control Center")
st.sidebar.write("Manage and monitor the model orchestrations.")

# Check API Health Status
api_online = False
try:
    r = requests.get(f"{API_URL}/")
    if r.status_code == 200 and r.json().get("status") == "online":
        api_online = True
except:
    pass

if api_online:
    st.sidebar.success("● API Status: ONLINE")
else:
    st.sidebar.error("● API Status: OFFLINE")

st.sidebar.markdown("---")
st.sidebar.subheader("⚙️ MLOps Orchestrator")
st.sidebar.write("Execute pipeline steps manually. Output logs will appear below the active action.")

# Streamlit status boxes for pipeline steps
if st.sidebar.button("🚀 Run Ingestion Pipeline", help="Fetches source CSV and loads it into DuckDB raw schema"):
    with st.sidebar.status("Running data ingestion...", expanded=True) as status:
        st.write("Initializing ingestion script...")
        cmd = [sys.executable, str(PROJECT_ROOT / "src" / "pipeline" / "ingest.py")]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            st.code(result.stdout)
            status.update(label="Ingestion completed successfully!", state="complete")
            st.cache_data.clear() # Clear cache to load new data
        else:
            st.code(result.stdout + "\n" + result.stderr)
            status.update(label="Ingestion failed!", state="error")

if st.sidebar.button("📐 Run dbt Transformations", help="Executes dbt models (staging, intermediate, marts) in DuckDB"):
    with st.sidebar.status("Executing dbt run & tests...", expanded=True) as status:
        st.write("Initializing dbt runner...")
        cmd = [sys.executable, str(PROJECT_ROOT / "src" / "pipeline" / "orchestrator.py")]
        st.write("Executing unified Prefect pipeline (ingest + dbt + train)...")
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            st.code(result.stdout)
            status.update(label="Prefect/dbt pipeline executed successfully!", state="complete")
            st.cache_data.clear()
        else:
            st.code(result.stdout + "\n" + result.stderr)
            status.update(label="Pipeline failed!", state="error")

if st.sidebar.button("🧠 Retrain & Log ML Models", help="Retrains models and logs results directly to MLflow"):
    with st.sidebar.status("Retraining models...", expanded=True) as status:
        st.write("Running training script across model list...")
        cmd = [sys.executable, str(PROJECT_ROOT / "src" / "pipeline" / "train.py")]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            st.code(result.stdout)
            status.update(label="Model training finished & registered in MLflow!", state="complete")
        else:
            st.code(result.stdout + "\n" + result.stderr)
            status.update(label="Model training failed!", state="error")

st.sidebar.markdown("---")
st.sidebar.caption("FinShield Platform v1.1.0 • Built with dbt, DuckDB, Prefect, MLflow, FastAPI & Streamlit")

# Main Interface Header
st.markdown("<h1 class='main-header'>FinShield</h1>", unsafe_allow_html=True)
st.markdown("<div class='sub-header'>Real-Time Transaction Fraud Analytics & Machine Learning Playground</div>", unsafe_allow_html=True)

tab1, tab2 = st.tabs(["📊 BI Fraud Analytics", "🧠 Real-Time Predictor & SHAP Explainability"])

# TAB 1: BI Dashboard
with tab1:
    data = get_analytics_data()
    
    if data is None:
        st.info("⚠️ No active dataset detected. Please run the Ingestion Pipeline in the sidebar to populate DuckDB.")
    else:
        kpis = data["kpis"].iloc[0]
        total_tx = int(kpis["total_count"])
        total_fraud = int(kpis["fraud_count"])
        fraud_rate = (total_fraud / total_tx) * 100 if total_tx > 0 else 0.0
        total_amount = float(kpis["total_amt"])
        total_fraud_amount = float(kpis["fraud_amt"])
        
        # Displaying HTML Custom Cards
        st.markdown(f"""
        <div class="kpi-container">
            <div class="kpi-card">
                <div class="kpi-title">Total Transactions</div>
                <div class="kpi-value">{total_tx:,}</div>
                <div class="kpi-delta neutral">● Raw historical volume</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-title">Fraudulent Transactions</div>
                <div class="kpi-value">{total_fraud:,}</div>
                <div class="kpi-delta negative">↓ {fraud_rate:.3f}% Fraud Rate</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-title">Total Transaction Value</div>
                <div class="kpi-value">${total_amount:,.2f}</div>
                <div class="kpi-delta positive">↑ Ingested currency</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-title">Loss Prevented / Detected</div>
                <div class="kpi-value">${total_fraud_amount:,.2f}</div>
                <div class="kpi-delta negative">↓ Total at risk</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Plot distribution from Marts
        mart = data["mart"]
        
        # Pivot table for plotting
        pivot_mart = mart.pivot(index="amount_bucket", columns="is_fraud", values="transaction_count").fillna(0)
        pivot_mart.columns = ["Legitimate", "Fraudulent"]
        pivot_mart = pivot_mart.reset_index()
        
        col_chart1, col_chart2 = st.columns(2)
        
        with col_chart1:
            st.markdown("### 🟢 Legitimate Transactions by Value Bucket")
            fig_legit = px.bar(
                pivot_mart,
                x="amount_bucket",
                y="Legitimate",
                labels={"Legitimate": "Transaction Count", "amount_bucket": "Transaction Amount Bin ($)"},
                color_discrete_sequence=["#29B6F6"],
                template="plotly_dark"
            )
            fig_legit.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                xaxis={'categoryorder':'array', 'categoryarray':['01. Low (<10)', '02. Medium-Low (10-50)', '03. Medium (50-100)', '04. Medium-High (100-500)', '05. High (500+)']}
            )
            st.plotly_chart(fig_legit, use_container_width=True)
            
        with col_chart2:
            st.markdown("### 🔴 Fraudulent Transactions by Value Bucket")
            fig_fraud = px.bar(
                pivot_mart,
                x="amount_bucket",
                y="Fraudulent",
                labels={"Fraudulent": "Transaction Count", "amount_bucket": "Transaction Amount Bin ($)"},
                color_discrete_sequence=["#FF4B4B"],
                template="plotly_dark"
            )
            fig_fraud.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                xaxis={'categoryorder':'array', 'categoryarray':['01. Low (<10)', '02. Medium-Low (10-50)', '03. Medium (50-100)', '04. Medium-High (100-500)', '05. High (500+)']}
            )
            st.plotly_chart(fig_fraud, use_container_width=True)

# TAB 2: Model Prediction Playground
with tab2:
    st.markdown("### Real-Time Transaction Scoring & Explainability")
    
    if not api_online:
        st.warning(f"⚠️ FastAPI microservice appears to be offline or not running at {API_URL}. Start it using: `uvicorn src.api.app:app --reload` to enable predictions.")
    else:
        st.success("✅ Connected to FastAPI prediction server.")
        
    st.write("Select a transaction from the DuckDB dataset below, inspect its variables, and run the simulator to see the neural/tree decision splits.")
    
    samples = fetch_sample_transactions()
    
    if samples.empty:
        st.info("⚠️ Run the ingestion pipeline first to display sample transactions.")
    else:
        sample_options = [
            f"Row {i} - {'🚨 Fraudulent' if row['is_fraud'] == 1 else '🟢 Legitimate'} - Amount: ${row['amount']:.2f}"
            for i, row in samples.iterrows()
        ]
        selected_option = st.selectbox("Choose a sample transaction:", sample_options)
        selected_idx = sample_options.index(selected_option)
        selected_row = samples.iloc[selected_idx]
        
        # Display inputs in form
        with st.form("prediction_form"):
            col_tx1, col_tx2 = st.columns([1, 2])
            with col_tx1:
                st.markdown("#### Primary Features")
                tx_time = st.number_input("Time (seconds since start)", value=float(selected_row["transaction_time"]), help="Time elapsed since first transaction in dataset")
                amount = st.number_input("Amount ($)", value=float(selected_row["amount"]), help="Transaction monetary value")
            with col_tx2:
                st.markdown("#### Anonymized PCA Features (V1 - V28)")
                # Grid for PCA values
                v_cols = st.columns(4)
                pca_inputs = {}
                for idx in range(1, 29):
                    col_selector = v_cols[(idx - 1) % 4]
                    pca_inputs[f"V{idx}"] = col_selector.number_input(
                        f"V{idx}", 
                        value=float(selected_row[f"V{idx}"]), 
                        step=0.1,
                        format="%.4f"
                    )

            submit_btn = st.form_submit_button("🛡️ Execute Fraud Analysis", type="primary")
            
            if submit_btn:
                # Construct request body
                payload = {
                    "transaction_time": tx_time,
                    "amount": amount,
                    **pca_inputs
                }
                
                with st.spinner("Scoring and evaluating with explainability engine..."):
                    try:
                        pred_res = requests.post(f"{API_URL}/predict", json=payload)
                        explain_res = requests.post(f"{API_URL}/explain", json=payload)
                        
                        if pred_res.status_code == 200 and explain_res.status_code == 200:
                            pred_data = pred_res.json()
                            explain_data = explain_res.json()
                            
                            st.markdown("---")
                            col_res1, col_res2 = st.columns([1, 1])
                            
                            with col_res1:
                                is_fraud = pred_data["is_fraud"]
                                proba = pred_data["fraud_probability"]
                                
                                # Visual Gauges
                                gauge_color = "#FF4B4B" if proba > 0.5 else ("#FFD07B" if proba > 0.1 else "#00E676")
                                
                                fig_gauge = go.Figure(go.Indicator(
                                    mode = "gauge+number",
                                    value = proba * 100,
                                    domain = {'x': [0, 1], 'y': [0, 1]},
                                    title = {'text': "Fraud Probability (%)", 'font': {'size': 20, 'color': '#FFFFFF'}},
                                    gauge = {
                                        'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': "#FFFFFF"},
                                        'bar': {'color': gauge_color},
                                        'bgcolor': "rgba(255, 255, 255, 0.05)",
                                        'borderwidth': 1,
                                        'bordercolor': "rgba(255, 255, 255, 0.1)",
                                        'steps': [
                                            {'range': [0, 15], 'color': 'rgba(0, 230, 118, 0.1)'},
                                            {'range': [15, 50], 'color': 'rgba(255, 208, 123, 0.1)'},
                                            {'range': [50, 100], 'color': 'rgba(255, 75, 75, 0.1)'}
                                        ],
                                        'threshold': {
                                            'line': {'color': "red", 'width': 4},
                                            'thickness': 0.75,
                                            'value': 50
                                        }
                                    }
                                ))
                                fig_gauge.update_layout(
                                    paper_bgcolor="rgba(0,0,0,0)",
                                    plot_bgcolor="rgba(0,0,0,0)",
                                    font={'color': "#FFFFFF"}
                                )
                                st.plotly_chart(fig_gauge, use_container_width=True)
                                
                                # Callout box based on result
                                if is_fraud == 1:
                                    st.error(f"### 🚨 ALERT: Fraud Risk Confirmed")
                                    st.write(f"**Recommendation**: Reject transaction and freeze client card immediately. Probability of fraud is **{proba*100:.2f}%**.")
                                else:
                                    st.success(f"### ✅ APPROVED: Transaction Clear")
                                    st.write(f"**Recommendation**: Pass transaction through. Fraud risk score is **{proba*100:.2f}%** (well below threshold).")
                                    
                            with col_res2:
                                st.markdown("### 🧠 Model Explainability (SHAP Top Drivers)")
                                st.write("Features pushing transaction risk up (Red) vs pulling risk down (Blue).")
                                
                                explanation = explain_data["shap_explanation"][:10] # Get Top 10 features
                                
                                # Format SHAP values for Plotly Express
                                df_shap = pd.DataFrame(explanation, columns=["Feature", "Impact"])
                                df_shap["Direction"] = np.where(df_shap["Impact"] > 0, "Increases Risk", "Decreases Risk")
                                # Sort to show largest effects on top
                                df_shap = df_shap.reindex(df_shap["Impact"].abs().sort_values(ascending=True).index)
                                
                                fig_shap = px.bar(
                                    df_shap,
                                    x="Impact",
                                    y="Feature",
                                    orientation="h",
                                    color="Direction",
                                    color_discrete_map={"Increases Risk": "#FF4B4B", "Decreases Risk": "#29B6F6"},
                                    template="plotly_dark",
                                    labels={"Impact": "SHAP Feature Contribution Value", "Feature": "Input Variable"}
                                )
                                fig_shap.update_layout(
                                    plot_bgcolor="rgba(0,0,0,0)",
                                    paper_bgcolor="rgba(0,0,0,0)",
                                    legend=dict(
                                        orientation="h",
                                        yanchor="bottom",
                                        y=1.02,
                                        xanchor="right",
                                        x=1
                                    )
                                )
                                st.plotly_chart(fig_shap, use_container_width=True)
                                
                        else:
                            st.error(f"Prediction microservice failed. Predict status: {pred_res.status_code}, Explain status: {explain_res.status_code}")
                    except Exception as e:
                        st.error(f"Failed to communicate with prediction engine: {e}")
