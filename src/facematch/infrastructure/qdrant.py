from qdrant_client import QdrantClient

from facematch.config import QDRANT_URL


client = QdrantClient(url=QDRANT_URL)
