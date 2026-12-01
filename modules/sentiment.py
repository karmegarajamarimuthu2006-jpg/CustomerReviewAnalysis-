import pandas as pd
import torch
from transformers import pipeline

MODEL_NAME = "cardiffnlp/twitter-roberta-base-sentiment-latest"

LABEL_MAP = {
    "label_0": "negative",
    "label_1": "neutral",
    "label_2": "positive",
    "negative": "negative",
    "neutral": "neutral",
    "positive": "positive",
}

_SENTIMENT_PIPELINE = None


def _load_pipeline():
    device = 0 if torch.cuda.is_available() else -1
    return pipeline(
        "sentiment-analysis",
        model=MODEL_NAME,
        tokenizer=MODEL_NAME,
        device=device,
    )


try:
    import streamlit as st

    @st.cache_resource(show_spinner=False)
    def get_sentiment_pipeline():
        """Load and cache the local Hugging Face sentiment model across Streamlit reruns."""
        return _load_pipeline()
except Exception:
    def get_sentiment_pipeline():
        """Load and cache the local Hugging Face sentiment model once."""
        global _SENTIMENT_PIPELINE
        if _SENTIMENT_PIPELINE is None:
            _SENTIMENT_PIPELINE = _load_pipeline()
        return _SENTIMENT_PIPELINE


def analyze_sentiment(df: pd.DataFrame, batch_size: int = 16) -> pd.DataFrame:
    """Run local sentiment analysis on valid reviews and add label + confidence columns."""
    out = df.copy()
    out["sentiment_label"] = None
    out["sentiment_confidence"] = None

    valid_mask = out["is_valid_for_analysis"] == True
    valid_texts = out.loc[valid_mask, "cleaned_text"].tolist()

    if not valid_texts:
        return out

    clf = get_sentiment_pipeline()
    results = clf(valid_texts, truncation=True, max_length=512, batch_size=batch_size)

    labels = []
    scores = []
    for res in results:
        raw_label = str(res["label"]).lower()
        labels.append(LABEL_MAP.get(raw_label, raw_label))
        scores.append(round(float(res["score"]), 4))

    out.loc[valid_mask, "sentiment_label"] = labels
    out.loc[valid_mask, "sentiment_confidence"] = scores

    return out