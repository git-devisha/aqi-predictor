import grpc
from concurrent import futures
import pickle
import time
import numpy as np
import random

import service_pb2
import service_pb2_grpc


PORT = 50051


# Load model
try:

    model = pickle.load(open("aqi_model.pkl","rb"))
    scaler = pickle.load(open("scaler.pkl","rb"))
    features = pickle.load(open("feature.pkl","rb"))

    MODEL_READY = True

    print("Model loaded successfully")

except Exception as e:

    MODEL_READY = False

    print("Model loading failed:", e)


# Simulated pollution data (replace with API later)
def get_pollution_data():

    pm10 = random.uniform(120, 200)
    spm = random.uniform(150, 250)
    no2 = random.uniform(20, 60)
    so2 = random.uniform(10, 40)

    return [pm10, spm, no2, so2]

# Generate 24 hour forecast
def generate_forecast():

    forecast = []

    for hour in range(24):

        pollution = get_pollution_data()

        X = np.array([pollution])

        X_scaled = scaler.transform(X)

        pred = model.predict(X_scaled)[0]

        forecast.append(float(pred))

    return forecast


class AQIPredictor(service_pb2_grpc.AQIPredictorServicer):

    def GetForecast(self, request, context):

        try:

            if MODEL_READY:

                forecast = generate_forecast()

                reasoning = "AQI predicted using real CPCB dataset model"

                status = "OK"

            else:

                forecast = [100 + i for i in range(24)]

                reasoning = "Mock forecast"

                status = "MODEL_MISSING"

        except Exception as e:

            forecast = [0]*24
            reasoning = "Prediction error"
            status = str(e)

        return service_pb2.PredictionResponse(
            location_name="Predicted AQI",
            forecast=forecast,
            reasoning=reasoning,
            status=status
        )


def serve():

    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))

    service_pb2_grpc.add_AQIPredictorServicer_to_server(
        AQIPredictor(),
        server
    )

    server.add_insecure_port(f"[::]:{PORT}")

    server.start()

    print("AQI Server running on port", PORT)

    try:

        while True:
            time.sleep(86400)

    except KeyboardInterrupt:
        server.stop(0)


if __name__ == "__main__":

    serve()