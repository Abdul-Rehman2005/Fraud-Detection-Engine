import os
import json
import numpy as np
import pandas as pd
import xgboost as xgb
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any
from dotenv import load_dotenv

load_dotenv()

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, "..", ".."))
MODEL_FILENAME = os.getenv("MODEL_FILENAME", "xgboost_fraud_v1.json")
SCALER_FILENAME = os.getenv("SCALER_FILENAME", "scaler_params.json")
MODEL_PATH = os.path.join(PROJECT_ROOT, "models_artifact", MODEL_FILENAME)
SCALER_PATH = os.path.join(PROJECT_ROOT, "models_artifact", SCALER_FILENAME)


app = FastAPI(
    title="Real-Time Fraud Detection Engine",
    version="1.0.0",
    description="FastAPI endpoint for scoring streaming financial transactions with XGBoost"
)
model =None
scaler_param=None
@app.on_event("startup")
def load_artifacts():
    global model,scaler_param
    if not (os.path.exists(MODEL_PATH)) or not(os.path.exists(SCALER_PATH)):
        raise FileNotFoundError("Model artifacts are missing")

    with open(SCALER_PATH,"r") as f:
        scaler_param = json.load(f)
    model=xgb.XGBClassifier()
    model.load_model(MODEL_PATH)

    print("Model and scaling paramters are successfully loaded")

class TransactionPayLoad(BaseModel):
    features: Dict[str,Any]

@app.get("/health")
def health_check():
    return {"status":"online",
            "model_loaded":model is not None}

@app.post("/predict")
def predict_fraud(payload: TransactionPayLoad):
    if model is None or scaler_param is None:
        raise HTTPException(status_code=500, detail="Model artifacts not found")

    raw_features = payload.features
    expected_cols = scaler_param.get("feature_names", [])
    numeric_cols = scaler_param.get("numeric_features", [])
    categorical_cols = scaler_param.get("categorical_features", [])  
    means = scaler_param.get("means", {})
    std = scaler_param.get("std", {})

    input_df = pd.DataFrame([raw_features])
    input_df = input_df.reindex(columns=expected_cols, fill_value=0.0)

    for col in numeric_cols:
        if col in input_df.columns and col in means and col in std:
            input_df[col] = (input_df[col] - means[col]) / std[col]

    for col in categorical_cols:
        if col in input_df.columns:
            input_df[col] = input_df[col].astype('category')

    proba = float(model.predict_proba(input_df)[0][1])
    is_fraud = bool(proba >= 0.65)

    if proba >= 0.75:
        risk_level = "HIGH"
    elif proba >= 0.65:
        risk_level = "MEDIUM-HIGH"
    elif proba >= 0.3:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    return {
        "fraud_probability": round(proba, 4),
        "is_fraud": is_fraud,
        "risk_level": risk_level
    }




