import hashlib
import re
import pandas as pd

SLANG_NORMALIZATION = {
    r"\bmast\b": "great",
    r"\bbadiya\b": "good",
    r"\bbadhiya\b": "good",
    r"\bzabardast\b": "awesome",
    r"\bpaisa\s+vasool\b": "great value for money",
    r"\bbakwas\b": "terrible",
    r"\bbekar\b": "useless",
    r"\bfaltu\b": "useless",
    r"\bkachra\b": "garbage",
    r"\bgatiya\b": "terrible",
    r"\bghatiya\b": "terrible",
}


def clean_review_text(text) -> str:
    """Clean review text while preserving meaning, negation words, and normalizing common slang."""
    if pd.isna(text):
        return ""
    text = str(text)
    text = re.sub(r"<[^>]+>", " ", text)            # remove HTML tags
    text = re.sub(r"http\S+|www\.\S+", " ", text)   # remove URLs
    for pattern, repl in SLANG_NORMALIZATION.items():
        text = re.sub(pattern, repl, text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()        # normalize whitespace
    return text


def is_noisy_text(cleaned_text: str, min_words: int = 3) -> bool:
    """Flag reviews that are empty or too short to carry clear meaning."""
    if not cleaned_text:
        return True
    words = re.findall(r"[A-Za-z0-9]+", cleaned_text)
    return len(words) < min_words


def make_text_hash(cleaned_text: str) -> str:
    """Create a lowercase hash for exact-duplicate detection."""
    return hashlib.md5(cleaned_text.lower().encode("utf-8")).hexdigest()


def preprocess_reviews(df: pd.DataFrame, min_words: int = 3) -> tuple[pd.DataFrame, dict]:
    """Clean reviews, detect duplicates/noise, and return a data-quality report."""
    out = df.copy()

    # Create a stable internal ID
    out["internal_id"] = range(1, len(out) + 1)

    # Parse optional date/rating columns safely if present
    if "review_date" in out.columns:
        out["review_date"] = pd.to_datetime(out["review_date"], errors="coerce")
    if "rating" in out.columns:
        out["rating"] = pd.to_numeric(out["rating"], errors="coerce")

    # Preserve original review_text and create cleaned_text
    out["cleaned_text"] = out["review_text"].apply(clean_review_text)

    # Quality flags
    out["is_empty"] = out["cleaned_text"] == ""
    out["is_noisy"] = (~out["is_empty"]) & out["cleaned_text"].apply(
        lambda t: is_noisy_text(t, min_words=min_words)
    )

    out["text_hash"] = out["cleaned_text"].apply(make_text_hash)
    out["is_exact_duplicate"] = False
    non_empty_mask = ~out["is_empty"]
    out.loc[non_empty_mask, "is_exact_duplicate"] = out.loc[non_empty_mask].duplicated(
        subset=["text_hash"], keep="first"
    )

    # Rows ready for AI analysis
    out["is_valid_for_analysis"] = (
        (~out["is_empty"]) & (~out["is_noisy"]) & (~out["is_exact_duplicate"])
    )

    report = {
        "total_rows": len(out),
        "empty_rows": int(out["is_empty"].sum()),
        "noisy_short_rows": int(out["is_noisy"].sum()),
        "exact_duplicate_rows": int(out["is_exact_duplicate"].sum()),
        "valid_for_analysis": int(out["is_valid_for_analysis"].sum()),
    }

    return out, report