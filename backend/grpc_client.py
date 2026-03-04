import grpc
import service_pb2
import service_pb2_grpc

def get_grpc_prediction(lat, lon):
    # Using 'with' ensures the channel is closed correctly (Google SRE best practice)
    print("Latitude:", lat)
    print("Longitude:", lon)
    
    with grpc.insecure_channel('localhost:50051') as channel:
        stub = service_pb2_grpc.AQIPredictorStub(channel)
        request = service_pb2.PredictionRequest(latitude=lat, longitude=lon)
        try:
            return stub.GetForecast(request)
        except grpc.RpcError as e:
            print(f"gRPC Error: {e.details()}")
            return None