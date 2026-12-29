
import os
import logging
from pathlib import Path

import joblib
import pandas as pd
from flask import Flask, render_template, request

# Flask application
app = Flask(__name__)

# Logging configuration
logging.basicConfig(level=logging.INFO)

# Project directory
BASE_DIR = Path(__file__).resolve().parent

# Model path
MODEL_PATH = BASE_DIR / "model" / "churn_model.pkl"

# Load trained ML model
try:
    model_data = joblib.load(MODEL_PATH)

    model = model_data["model"]
    threshold = float(model_data["threshold"])

    app.logger.info("ML model loaded successfully.")

except Exception:
    app.logger.exception("Unable to load ML model.")
    raise


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/health")
def health():
    return {
        "status": "healthy",
        "model_loaded": True
    }, 200


@app.route("/predict", methods=["POST"])
def predict():

    try:
        customer_data = {
            "gender": request.form["gender"],
            "SeniorCitizen": int(request.form["SeniorCitizen"]),
            "Partner": request.form["Partner"],
            "Dependents": request.form["Dependents"],
            "tenure": int(request.form["tenure"]),
            "PhoneService": request.form["PhoneService"],
            "MultipleLines": request.form["MultipleLines"],
            "InternetService": request.form["InternetService"],
            "OnlineSecurity": request.form["OnlineSecurity"],
            "OnlineBackup": request.form["OnlineBackup"],
            "DeviceProtection": request.form["DeviceProtection"],
            "TechSupport": request.form["TechSupport"],
            "StreamingTV": request.form["StreamingTV"],
            "StreamingMovies": request.form["StreamingMovies"],
            "Contract": request.form["Contract"],
            "PaperlessBilling": request.form["PaperlessBilling"],
            "PaymentMethod": request.form["PaymentMethod"],
            "MonthlyCharges": float(request.form["MonthlyCharges"]),
            "TotalCharges": float(request.form["TotalCharges"])
        }

        # Input validation
        if customer_data["tenure"] < 0 or customer_data["tenure"] > 72:
            raise ValueError("Tenure must be between 0 and 72 months.")

        if customer_data["MonthlyCharges"] < 0:
            raise ValueError("Monthly charges cannot be negative.")

        if customer_data["TotalCharges"] < 0:
            raise ValueError("Total charges cannot be negative.")

        # Convert input into DataFrame
        input_data = pd.DataFrame([customer_data])

        # Predict probability
        probabilities = model.predict_proba(input_data)[0]

        yes_index = list(model.classes_).index("Yes")

        churn_probability = float(probabilities[yes_index])

        # Apply saved threshold
        if churn_probability >= threshold:
            prediction = "Customer Likely to Churn"
            risk = "High"
        else:
            prediction = "Customer Not Likely to Churn"
            risk = "Low"

        return render_template(
            "index.html",
            prediction=prediction,
            probability=round(churn_probability * 100, 2),
            risk=risk
        )

    except (ValueError, KeyError) as error:

        return render_template(
            "index.html",
            error=str(error)
        ), 400

    except Exception:

        app.logger.exception("Prediction failed.")

        return render_template(
            "index.html",
            error="Prediction failed. Please check the input values."
        ), 500


# Local development
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False
    )
