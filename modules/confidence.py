import pandas as pd


def apply_confidence_flags(
    df: pd.DataFrame, confidence_threshold: float = 0.65
) -> pd.DataFrame:
    """Flag low-confidence predictions, mixed cues, and rating-sentiment mismatches."""
    out = df.copy()
    needs_review = []
    reasons_list = []

    has_rating = "rating" in out.columns

    for _, row in out.iterrows():
        if not row.get("is_valid_for_analysis", False):
            needs_review.append(False)
            reasons_list.append("")
            continue

        reasons = []
        label = row.get("sentiment_label")
        conf = row.get("sentiment_confidence")
        text_lower = str(row.get("cleaned_text", "")).lower()

        # 1. Low model confidence
        if pd.notna(conf) and float(conf) < confidence_threshold:
            reasons.append(f"Low confidence ({float(conf):.2f} < {confidence_threshold:.2f})")

        # 2. Rating vs. sentiment mismatch (if rating column exists)
        if has_rating and pd.notna(row.get("rating")):
            rating = float(row["rating"])
            if rating >= 4 and label == "negative":
                reasons.append("Rating-sentiment mismatch (High rating, Negative text)")
            elif rating <= 2 and label == "positive":
                reasons.append("Rating-sentiment mismatch (Low rating, Positive text)")

        # 3. Possible mixed-sentiment review
        if any(cue in f" {text_lower} " for cue in [" but ", " however ", " although "]):
            if pd.notna(conf) and float(conf) < 0.85:
                reasons.append("Possible mixed sentiment")

        needs_review.append(len(reasons) > 0)
        reasons_list.append("; ".join(reasons))

    out["needs_manual_review"] = needs_review
    out["review_flag_reason"] = reasons_list

    return out