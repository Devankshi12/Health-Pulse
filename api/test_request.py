import requests

url = "http://127.0.0.1:5000/predict"

# Match EXACTLY the 11 features defined in predict.py
data = {
    "age": 85,                # in years
    "gender": 0,              # 1 = male, 0 = female (if that's how you trained)
    "height": 152,            # in cm
    "weight": 79,             # in kg
    "systolic_bp": 177,       # mmHg
    "diastolic_bp": 101,       # mmHg
    "cholesterol": 400,       # mg/dL
    "glucose": 200,           # mg/dL
    "smoking": 0,             # 0 = no, 1 = yes
    "alcohol": 1,             # 0 = no, 1 = yes
    "physical_activity": 1    # 1 = active, 0 = not active
}

response = requests.post(url, json=data)

print("Status Code:", response.status_code)
print("Response:", response.text)  # If valid JSON, you can use response.json()
