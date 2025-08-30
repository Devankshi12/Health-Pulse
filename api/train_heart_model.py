import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
import pickle

# Load dataset
df = pd.read_csv("F:\HEARTPJT\HealthPulse\synthetic_heart_disease.csv")

# Separate features and target
X = df.drop("heart_disease", axis=1)
y = df["heart_disease"]

# Train-test split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# Scale features (important for models like LogisticRegression, SVM)
scaler = StandardScaler()
X_train = scaler.fit_transform(X_train)
X_test = scaler.transform(X_test)

# Train model
model = LogisticRegression(class_weight="balanced", random_state=42, max_iter=1000)
model.fit(X_train, y_train)

# Evaluate
y_pred = model.predict(X_test)
print(classification_report(y_test, y_pred))

# Save model and scaler
with open("heart_model.pkl", "wb") as f:
    pickle.dump((model, scaler), f)
print("Model and scaler saved as heart_model.pkl")