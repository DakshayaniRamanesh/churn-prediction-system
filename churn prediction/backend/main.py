import os
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Churn Prediction API")

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load model and metadata
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "..", "model", "churn_model.joblib")
METADATA_PATH = os.path.join(BASE_DIR, "..", "model", "metadata.joblib")

if not os.path.exists(MODEL_PATH) or not os.path.exists(METADATA_PATH):
    raise RuntimeError("Model or metadata files not found. Please run the training script first.")

model = joblib.load(MODEL_PATH)
metadata = joblib.load(METADATA_PATH)

FEATURES = metadata["features"]
THRESHOLD = metadata["best_threshold"]
MAPPINGS = metadata["categorical_mappings"]

class CustomerData(BaseModel):
    Gender: str
    Senior_Citizen: str
    Partner: str
    Dependents: str
    Tenure_Months: int
    Phone_Service: str
    Multiple_Lines: str
    Internet_Service: str
    Online_Security: str
    Online_Backup: str
    Device_Protection: str
    Tech_Support: str
    Streaming_TV: str
    Streaming_Movies: str
    Contract: str
    Paperless_Billing: str
    Payment_Method: str
    Monthly_Charges: float
    Total_Charges: Optional[float] = None

def preprocess(data: CustomerData):
    # Convert to dict
    raw_data = data.dict()
    
    # Rename keys to match original data expected by the model (underscores to spaces)
    # The models features use spaces: "Senior Citizen", "Tenure Months", etc.
    formatted_data = {}
    for k, v in raw_data.items():
        new_k = k.replace("_", " ")
        formatted_data[new_k] = v

    df = pd.DataFrame([formatted_data])
    
    # 1. Binary Mapping
    df["Gender"] = df["Gender"].map(MAPPINGS["Gender"])
    binary_cols = ["Senior Citizen", "Partner", "Dependents", "Phone Service", "Paperless Billing"]
    for col in binary_cols:
        df[col] = df[col].map(MAPPINGS["Binary"])
    
    # 2. Handle Total Charges
    if df["Total Charges"].iloc[0] is None:
        # If not provided, we could estimate or use median from training (but here we'll just use a placeholder or 0)
        df["Total Charges"] = df["Monthly Charges"] * df["Tenure Months"]
    
    # 3. Dummy creation logic
    # We need to manually create the dummy columns that the model expects
    dummy_sources = {
        "Multiple Lines": ["No phone service", "Yes"],
        "Online Security": ["No internet service", "Yes"],
        "Online Backup": ["No internet service", "Yes"],
        "Device Protection": ["No internet service", "Yes"],
        "Tech Support": ["No internet service", "Yes"],
        "Streaming TV": ["No internet service", "Yes"],
        "Streaming Movies": ["No internet service", "Yes"],
        "Internet Service": ["Fiber optic", "No"],
        "Contract": ["One year", "Two year"],
        "Payment Method": ["Credit card (automatic)", "Electronic check", "Mailed check"]
    }
    
    processed_df = pd.DataFrame(index=[0])
    
    # Add base columns
    base_cols = ["Gender", "Senior Citizen", "Partner", "Dependents", "Tenure Months", "Phone Service", "Paperless Billing", "Monthly Charges", "Total Charges"]
    for col in base_cols:
        processed_df[col] = df[col]

    # 4. Engineered Features
    processed_df["Charge Gap"] = processed_df["Total Charges"] - (processed_df["Tenure Months"] * processed_df["Monthly Charges"])
    processed_df["Charges Per Month Ratio"] = processed_df["Total Charges"] / processed_df["Tenure Months"].replace(0, 1)
    
    service_cols = ["Online Security", "Online Backup", "Device Protection", "Tech Support", "Streaming TV", "Streaming Movies"]
    processed_df["Total Services"] = df[service_cols].apply(
        lambda row: row.str.contains("Yes").sum(), axis=1
    )
        
    # 5. Add dummies
    for source_col, categories in dummy_sources.items():
        val = df[source_col].iloc[0]
        for cat in categories:
            dummy_col = f"{source_col}_{cat}"
            processed_df[dummy_col] = 1 if val == cat else 0
            
    # Ensure correct column order
    processed_df = processed_df[FEATURES]
    
    return processed_df

@app.post("/predict")
async def predict(data: CustomerData):
    try:
        df_processed = preprocess(data)
        
        # Get probability
        proba = model.predict_proba(df_processed)[:, 1][0]
        
        # Binary prediction based on best threshold
        prediction = 1 if proba >= THRESHOLD else 0
        
        return {
            "churn_probability": float(proba),
            "prediction": int(prediction),
            "threshold": float(THRESHOLD),
            "status": "High Risk" if prediction == 1 else "Low Risk"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
