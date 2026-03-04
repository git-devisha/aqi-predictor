import pandas as pd
import numpy as np
import pickle

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error


# Load dataset
df = pd.read_csv("../dataset/data.csv", encoding="latin1", low_memory=False)

print("Initial rows:", len(df))


# Fix column names
df.columns = df.columns.str.lower().str.strip()


# Rename columns if necessary
rename_map = {
    "rspm": "pm10",
    "spm": "spm",
    "no2": "no2",
    "so2": "so2",
    "pm2_5": "pm25"
}

df = df.rename(columns=rename_map)


# Keep only required columns
features = ["pm10", "spm", "no2", "so2"]

df = df[features].copy()


# Convert to numeric
for col in features:
    df[col] = pd.to_numeric(df[col], errors="coerce")


# Drop missing values
df = df.dropna()

print("Rows after cleaning:", len(df))


# Create AQI approximation
df["AQI"] = (
    0.4 * df["pm10"] +
    0.2 * df["spm"] +
    0.2 * df["no2"] +
    0.2 * df["so2"]
)


X = df[features]
y = df["AQI"]


# Train-test split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)


# Scale features
scaler = StandardScaler()

X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)


# Train model
model = RandomForestRegressor(
    n_estimators=300,
    max_depth=12,
    random_state=42
)

model.fit(X_train_scaled, y_train)


# Evaluate
preds = model.predict(X_test_scaled)

print("MAE:", mean_absolute_error(y_test, preds))


# Save artifacts
pickle.dump(model, open("aqi_model.pkl", "wb"))
pickle.dump(scaler, open("scaler.pkl", "wb"))
pickle.dump(features, open("feature.pkl", "wb"))

print("Model training complete")