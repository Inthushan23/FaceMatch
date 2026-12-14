# FaceMatch

FaceMatch filters image libraries by matching faces. It includes a Streamlit
interface, a FastAPI backend, and Qdrant for vector storage.

## Project structure

- `src/facematch/ui/`: Streamlit interface.
- `src/facematch/api/`: FastAPI application and request schemas.
- `src/facematch/domain/`: face matching and image library logic.
- `src/facematch/infrastructure/`: integrations with external services.
- `data/datasets/` and `data/samples/`: local datasets and sample images.
- `data/uploads/`: images uploaded through the interface.
- `models/`: ONNX models used for face detection and recognition.
- `notebooks/`: experiments and exploration.

Datasets, uploads, images, and model files are excluded from Git. Make sure
`models/faceNet.onnx` and `models/face_detection_yunet_2023mar.onnx` are present
before starting the backend.

## Requirements

- Python 3.13 or later
- [uv](https://docs.astral.sh/uv/)
- Docker Desktop (or another Docker runtime) for Qdrant

Install the Python dependencies from the repository root:

```powershell
uv sync
```

## Start the services

Start Qdrant first. The named Docker volume keeps its data between container
restarts. Run this command once to create the container:

```powershell
docker run -d `
  --name facematch-qdrant `
  --restart unless-stopped `
  -p 6333:6333 `
  -p 6334:6334 `
  -v facematch-qdrant-storage:/qdrant/storage `
  qdrant/qdrant
```

On subsequent runs, start the existing container instead:

```powershell
docker start facematch-qdrant
```

Confirm Qdrant is responding at `http://localhost:6333`, then start the
backend and interface in separate terminals, from the repository root:

```powershell
uv run uvicorn facematch.api.main:app --reload
```

```powershell
uv run streamlit run src/facematch/ui/streamlit_app.py
```

The Streamlit interface is available at `http://localhost:8501`. The FastAPI
documentation is available at `http://localhost:8000/docs`.
