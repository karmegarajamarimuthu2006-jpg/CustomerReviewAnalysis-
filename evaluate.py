"""End-to-end evaluation and health-check script for CustomerReviewAnalysis."""

import argparse
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, classification_report
from sqlalchemy import text

from database.db_connection import get_engine, test_connection
from modules.aspect_extractor import extract_specs
from modules.confidence import apply_confidence_flags
from modules.preprocessing import preprocess_reviews
from utils.helpers import rating_to_expected_sentiment, safe_percentage


REQUIRED_TABLES = [
    "datasets",
    "analyzed_reviews",
    "mobile_reviews",
    "review_aspects",
]


def check_database() -> bool:
    """Verify MySQL connectivity and inspect table row counts."""
    print("=== 1. MySQL / XAMPP Database Check ===")
    ok, msg = test_connection()
    print(f"Connection: {msg}")
    if not ok:
        return False

    engine = get_engine()
    with engine.connect() as conn:
        existing = {r[0] for r in conn.execute(text("SHOW TABLES")).fetchall()}
        for table in REQUIRED_TABLES:
            if table in existing:
                count = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
                print(f"  [OK] {table}: {count} rows")
            else:
                print(f"  [MISSING] {table}: table not found (import sql/schema.sql)")
    return True


def check_preprocessing(csv_path: Path) -> pd.DataFrame:
    """Run preprocessing on sample_reviews.csv and print data-quality metrics."""
    print("\n=== 2. Preprocessing & Data Quality Check ===")
    raw_df = pd.read_csv(csv_path)
    processed_df, report = preprocess_reviews(raw_df)
    for key, val in report.items():
        print(f"  {key}: {val}")
    return processed_df


def check_spec_extraction(df: pd.DataFrame) -> None:
    """Verify regex hardware spec extraction on valid sample reviews."""
    print("\n=== 3. Hardware Spec Extraction Check ===")
    valid_texts = df.loc[df["is_valid_for_analysis"], "cleaned_text"].head(5)
    for i, txt in enumerate(valid_texts, start=1):
        specs = extract_specs(txt)
        print(f"  Sample {i}: specs={specs or 'none'}")


def check_sentiment_and_flags(df: pd.DataFrame) -> None:
    """Run local RoBERTa sentiment + confidence flagging and compare against star ratings."""
    print("\n=== 4. Sentiment Analysis & Confidence Flagging ===")
    from modules.sentiment import analyze_sentiment

    scored_df = analyze_sentiment(df)
    flagged_df = apply_confidence_flags(scored_df, confidence_threshold=0.65)

    valid_df = flagged_df[flagged_df["is_valid_for_analysis"] == True].copy()
    valid_df["expected_sentiment"] = valid_df["rating"].apply(rating_to_expected_sentiment)

    eval_df = valid_df.dropna(subset=["expected_sentiment", "sentiment_label"])
    if not eval_df.empty:
        acc = accuracy_score(eval_df["expected_sentiment"], eval_df["sentiment_label"])
        print(f"  Evaluated rows (valid with rating): {len(eval_df)}")
        print(f"  Rating-proxy accuracy: {acc * 100:.1f}%")
        print("\nClassification Report (vs. star-rating proxy):")
        print(
            classification_report(
                eval_df["expected_sentiment"],
                eval_df["sentiment_label"],
                zero_division=0,
            )
        )

    flagged = valid_df[valid_df["needs_manual_review"] == True]
    pct = safe_percentage(len(flagged), len(valid_df))
    print(f"  Flagged for manual review: {len(flagged)}/{len(valid_df)} ({pct}%)")
    for _, row in flagged.iterrows():
        print(
            f"    - [rating={row.get('rating')}, pred={row.get('sentiment_label')}] "
            f"{row.get('review_flag_reason')}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate CustomerReviewAnalysis pipeline.")
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Skip Hugging Face model inference and run DB/preprocessing/spec checks only.",
    )
    args = parser.parse_args()

    csv_path = Path(__file__).parent / "sample_reviews.csv"
    check_database()
    processed_df = check_preprocessing(csv_path)
    check_spec_extraction(processed_df)

    if not args.quick:
        check_sentiment_and_flags(processed_df)
    else:
        print("\n[Quick mode] Skipped Transformer sentiment inference.")


if __name__ == "__main__":
    main()
