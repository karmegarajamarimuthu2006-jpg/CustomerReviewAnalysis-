"""Shared formatting and helper utilities for CustomerReviewAnalysis."""

import pandas as pd


def safe_percentage(part: int | float, total: int | float, decimals: int = 1) -> float:
    """Compute (part / total) * 100 safely, returning 0.0 when total is zero."""
    if not total:
        return 0.0
    return round((float(part) / float(total)) * 100.0, decimals)


def format_confidence(score: float | None) -> str:
    """Format a 0-1 confidence score as a percentage string, or 'N/A' if missing."""
    if score is None or pd.isna(score):
        return "N/A"
    return f"{float(score) * 100:.1f}%"


def truncate_text(text: str | None, max_length: int = 120) -> str:
    """Truncate text cleanly with an ellipsis if it exceeds max_length."""
    if text is None or pd.isna(text):
        return ""
    s = str(text).strip()
    if len(s) <= max_length:
        return s
    return s[: max_length - 3].rstrip() + "..."


def rating_to_expected_sentiment(rating: float | int | None) -> str | None:
    """Map a 1-5 star rating to an expected sentiment label for evaluation."""
    if rating is None or pd.isna(rating):
        return None
    val = float(rating)
    if val >= 4.0:
        return "positive"
    if val <= 2.0:
        return "negative"
    return "neutral"
