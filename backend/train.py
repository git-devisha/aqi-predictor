import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.multioutput import MultiOutputRegressor
from sklearn.preprocessing import StandardScaler
import joblib

def engineer_features(df):
    df = df.copy()
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    
    # Time-based cyclic features
    df['hour'] = df['timestamp'].dt.hour
    df['day_of_week'] = df['timestamp'].dt.dayofweek
    df['hour_sin'] = np.sin(2 * np.pi * df['hour']/24)
    df['hour_cos'] = np.cos(2 * np.pi * df['hour']/24)
    
    # Lagged data (t-1, t-3, t-6)
    for lag in [1, 3, 6]:
        df[f'aqi_lag_{lag}'] = df['aqi'].shift(lag)
    
    # Weather interaction
    df['ventilation_index'] = df['wind_speed'] * df['temp']
    
    return df.dropna()

def train_and_export(data_path):
    df = pd.read_csv(data_path)
    df = engineer_features(df)
    
    # Setup targets: Predicting next 24 hours of AQI
    target_cols = []
    for i in range(1, 25):
        col = f'target_t{i}'
        df[col] = df['aqi'].shift(-i)
        target_cols.append(col)
    
    df = df.dropna()
    
    X = df.drop(columns=['timestamp'] + target_cols)
    y = df[target_cols]
    
    # Scaling is crucial for stable gradients
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    model = MultiOutputRegressor(
        xgb.XGBRegressor(objective='reg:squarederror', n_estimators=150)
    )
    
    model.fit(X_scaled, y)
    
    joblib.dump(model, 'aqi_model.pkl')
    joblib.dump(X.columns.tolist(), 'features.pkl')
    joblib.dump(scaler, 'scaler.pkl')

if __name__ == "__main__":
    print("Starting training pipeline...")
    # train_and_export('your_data.csv')