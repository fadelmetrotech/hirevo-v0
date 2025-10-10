from __future__ import annotations

import os
import re
import hashlib
from functools import lru_cache
from typing import Iterable, List, Optional

import numpy as np
from settings import settings

# Optional fast path via sentence-transformers
_HAS_ST = False
try:
    from sentence_transformers import SentenceTransformer  # type: ignore
    _HAS_ST = True
except Exception:
    _HAS_ST = False

STOPWORDS = {
    "the", "and", "or", "of", "to", "a", "in", "for", "on", "with", "at", "from", "as", "is", "are", "be",
    "this", "that", "it", "by", "an", "we", "you", "your", "our", "their", "they", "i", "he", "she",
    "was", "were", "will", "would", "can", "could", "should", "may", "might", "not",
}
TOKEN_RE = re.compile(r"[A-Za-z0-9_+\-#.]+")
DEFAULT_DIM = int(os.getenv("VECTOR_DIM", str(getattr(settings, "VECTOR_DIM", 384))))


def _unit_norm(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v)) or 1.0
    return v / n


def _simple_tokens(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text or "")]


def _keywords(text: str) -> list[str]:
    toks = [t for t in _simple_tokens(text) if t not in STOPWORDS and len(t) >= 2]
    return toks[:200]


def _sha256_embed(texts: Iterable[str], dim: int) -> np.ndarray:
    vecs: list[np.ndarray] = []
    for t in texts:
        v = np.zeros(dim, dtype=np.float32)
        for tok in _keywords(t):
            h = hashlib.sha256(tok.encode("utf-8")).digest()
            idx = int.from_bytes(h[:4], "little") % dim
            val = 1.0 + (int.from_bytes(h[4:8], "little") % 1000) / 1000.0
            v[idx] += val
        vecs.append(_unit_norm(v))
    if not vecs:
        return np.zeros((0, dim), dtype=np.float32)
    return np.vstack(vecs).astype(np.float32)


@lru_cache(maxsize=1)
def _get_st_model() -> Optional["SentenceTransformer"]:
    if not _HAS_ST:
        return None
    try:
        return SentenceTransformer(settings.EMBEDDING_MODEL)
    except Exception:
        return None


class Embedder:
    """Tries sentence-transformers; falls back to deterministic SHA-256 hashing.
    Ensures final dimension == target_dim and rows are L2-normalized.
    """

    def __init__(self, target_dim: int = DEFAULT_DIM):
        self.target_dim = int(target_dim)

    def _ensure_dim(self, arr: np.ndarray) -> np.ndarray:
        if arr.ndim != 2:
            return arr
        n, d = arr.shape
        if d == self.target_dim:
            out = arr
        elif d > self.target_dim:
            out = arr[:, : self.target_dim]
        else:
            pad = np.zeros((n, self.target_dim - d), dtype=arr.dtype)
            out = np.hstack([arr, pad])
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return (out / norms).astype(np.float32)

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        m = _get_st_model()
        if m is not None:
            try:
                vs = m.encode(texts, normalize_embeddings=True)
                return self._ensure_dim(np.asarray(vs, dtype=np.float32)).tolist()
            except Exception:
                pass
        return self._ensure_dim(_sha256_embed(texts, self.target_dim)).tolist()


@lru_cache(maxsize=1)
def get_embedder() -> Embedder:
    return Embedder(target_dim=DEFAULT_DIM)


def embed_texts(texts: List[str], dim: int | None = None) -> np.ndarray:
    """Back-compat wrapper returning np.ndarray; trims/pads to dim if provided."""
    emb = get_embedder()
    vs = np.asarray(emb.embed_texts(texts), dtype=np.float32)
    if dim is not None:
        d = int(dim)
        n, cur = vs.shape
        if cur != d:
            if cur > d:
                vs = vs[:, :d]
            else:
                pad = np.zeros((n, d - cur), dtype=vs.dtype)
                vs = np.hstack([vs, pad])
        norms = np.linalg.norm(vs, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        vs = (vs / norms).astype(np.float32)
    return vs
