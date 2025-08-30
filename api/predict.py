import pickle
import joblib
import numpy as np
from flask import Flask, request, jsonify

app = Flask(__name__)

# Load your trained model
import os
model = joblib.load(os.path.join(os.path.dirname(__file__), "heart_model.pkl"))

# Define the expected features (MUST match your training dataset)
expected_features = [
    "age",
    "gender",
    "height",
    "weight",
    "systolic_bp",
    "diastolic_bp",
    "cholesterol",
    "glucose",
    "smoking",
    "alcohol",
    "physical_activity"
]

def preprocess_input(data):
    try:
        # Extract in the correct order
        features = [data[feature] for feature in expected_features]
        return np.array(features).reshape(1, -1)
    except KeyError as e:
        # If any field is missing
        return {"error": f"Missing field: {str(e)}"}

@app.route("/predict", methods=["POST"])
def predict():
    data = request.get_json()

    processed = preprocess_input(data)
    if isinstance(processed, dict) and "error" in processed:
        return jsonify(processed), 400  # return error if field missing

    prediction = model.predict(processed)[0]
    probability = model.predict_proba(processed)[0].tolist()

    return jsonify({
        "prediction": int(prediction),
        "probability": probability
    })

if __name__ == "__main__":
    app.run(debug=True)
