from sentence_transformers import SentenceTransformer, CrossEncoder
import numpy as np
from functools import lru_cache

@lru_cache(maxsize=1)
def emb_model():
    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")  # 384-dim

@lru_cache(maxsize=1)
def rerank_model():
    # Small, fast cross-encoder; re-scores (job_text, cand_text)
    return CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

def embed(texts):
    m = emb_model()
    vecs = m.encode(list(texts), normalize_embeddings=True)
    return np.asarray(vecs, dtype=np.float32)

def cosine(a, b):
    return float(np.dot(a, b))
