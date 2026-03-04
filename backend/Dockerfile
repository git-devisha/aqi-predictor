FROM python:3.10-slim

WORKDIR /app

# Install system dependencies for XGBoost/C++ components
RUN apt-get update && apt-get install -y build-essential

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Generate gRPC code from proto
RUN python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. service.proto

EXPOSE 50051 8000

CMD ["python", "main.py"]