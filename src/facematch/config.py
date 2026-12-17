import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = BASE_DIR / "models"
YUNET_MODEL_PATH = MODEL_PATH / "face_detection_yunet_2023mar.onnx"
FACENET_MODEL_PATH = MODEL_PATH / "faceNet.onnx"

QDRANT_URL: str = os.getenv("QDRANT_URL", "http://localhost:6333")
BACKEND_URL: str = os.getenv("API_URL", "http://localhost:8000")

MAX_IMG_SIZE: int = os.getenv("MAX_IMG_SIZE", 1024)
VECTOR_DIM: int = os.getenv("VECTOR_DIM", 128)
MAX_WORKERS: int = os.getenv("MAX_WORKERS", 3)
