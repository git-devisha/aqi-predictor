from fastapi import FastAPI, HTTPException
import joblib
import pandas as pd
import numpy as np

app = FastAPI(title="AQI Prediction Engine")

# Load pre-trained components
try:
    model = joblib.load('aqi_model.pkl')
    feature_schema = joblib.load('features.pkl')
except:
    model = None # Fallback for initial setup

@app.post("/predict")
async def get_prediction(payload: dict):
    """
    Expects current_data: {aqi, temp, wind_speed, humidity, hour}
    """
    if not model:
        # Fallback: Simple persistence logic if model isn't trained yet
        base_aqi = payload['current_data']['aqi']
        forecast = [max(0, base_aqi + np.random.randint(-20, 20)) for _ in range(24)]
        return {"status": "mock_success", "forecast": forecast}

    try:
        input_df = pd.DataFrame([payload['current_data']])
        
        # Add cyclic features
        input_df['day_sin'] = np.sin(2 * np.pi * input_df['hour']/24)
        input_df['day_cos'] = np.cos(2 * np.pi * input_df['hour']/24)
        input_df['ventilation_index'] = input_df['wind_speed'] * input_df['temp']

        # Ensure feature alignment
        for col in feature_schema:
            if col not in input_df.columns: input_df[col] = 0
        
        prediction = model.predict(input_df[feature_schema])[0]
        return {
            "status": "success",
            "forecast": prediction.tolist()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))