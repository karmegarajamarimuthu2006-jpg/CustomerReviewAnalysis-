import numpy as np
import torch
from sentence_transformers import SentenceTransformer

EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
_EMBEDDING_MODEL = None


def _load_embedding_model() -> SentenceTransformer:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    return SentenceTransformer(EMBEDDING_MODEL_NAME, device=device)


try:
    import streamlit as st

    @st.cache_resource(show_spinner=False)
    def get_embedding_model() -> SentenceTransformer:
        """Load and cache the local SentenceTransformer model across Streamlit reruns."""
        return _load_embedding_model()
except Exception:
    def get_embedding_model() -> SentenceTransformer:
        """Load and cache the local SentenceTransformer model once."""
        global _EMBEDDING_MODEL
        if _EMBEDDING_MODEL is None:
            _EMBEDDING_MODEL = _load_embedding_model()
        return _EMBEDDING_MODEL


def generate_embeddings(texts: list[str], batch_size: int = 32) -> np.ndarray:
    """Convert a list of cleaned review texts into normalized vector embeddings."""
    if not texts:
        return np.empty((0, 384), dtype=np.float32)

    model = get_embedding_model()
    embeddings = model.encode(
        texts,
        batch_size=batch_size,
        show_progress_bar=False,
        normalize_embeddings=True,
    )
    return np.asarray(embeddings, dtype=np.float32)