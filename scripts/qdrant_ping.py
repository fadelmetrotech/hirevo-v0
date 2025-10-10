# scripts/qdrant_ping.py
from qdrant_client import QdrantClient
from settings import settings

def main():
    print("QDRANT_URL =", settings.QDRANT_URL)
    try:
        client = QdrantClient(
            url=settings.QDRANT_URL,
            api_key=settings.QDRANT_API_KEY,
            timeout=30,
        )
        cols = client.get_collections()
        print("??? Connected. Collections:", cols)
    except Exception as e:
        print("??? Could not connect to Qdrant:")
        print(repr(e))

if __name__ == "__main__":
    main()
