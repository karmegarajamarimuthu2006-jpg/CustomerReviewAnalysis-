import pandas as pd
from sqlalchemy import text
from database.db_connection import get_engine


def init_tables() -> None:
    """Create the datasets and analyzed_reviews tables if they do not exist."""
    engine = get_engine()
    create_datasets_sql = """
    CREATE TABLE IF NOT EXISTS datasets (
        dataset_id INT AUTO_INCREMENT PRIMARY KEY,
        dataset_name VARCHAR(255) NOT NULL,
        total_rows INT DEFAULT 0,
        valid_rows INT DEFAULT 0,
        uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """
    create_reviews_sql = """
    CREATE TABLE IF NOT EXISTS analyzed_reviews (
        id INT AUTO_INCREMENT PRIMARY KEY,
        dataset_id INT NOT NULL,
        internal_id INT,
        product VARCHAR(150),
        review_date DATE NULL,
        review_text TEXT,
        cleaned_text TEXT,
        rating FLOAT NULL,
        is_valid_for_analysis BOOLEAN DEFAULT TRUE,
        sentiment_label VARCHAR(20),
        sentiment_confidence FLOAT NULL,
        needs_manual_review BOOLEAN DEFAULT FALSE,
        review_flag_reason VARCHAR(255),
        topic_id INT DEFAULT -1,
        topic_label VARCHAR(255),
        FOREIGN KEY (dataset_id) REFERENCES datasets(dataset_id) ON DELETE CASCADE
    );
    """
    with engine.begin() as conn:
        conn.execute(text(create_datasets_sql))
        conn.execute(text(create_reviews_sql))


def save_analysis_to_db(dataset_name: str, df: pd.DataFrame) -> int:
    """Save a dataset record and its analyzed reviews into MySQL."""
    init_tables()
    engine = get_engine()

    total_rows = len(df)
    valid_rows = int(df["is_valid_for_analysis"].sum()) if "is_valid_for_analysis" in df.columns else total_rows

    with engine.begin() as conn:
        result = conn.execute(
            text(
                "INSERT INTO datasets (dataset_name, total_rows, valid_rows) "
                "VALUES (:name, :total, :valid)"
            ),
            {"name": dataset_name, "total": total_rows, "valid": valid_rows},
        )
        dataset_id = int(result.lastrowid)

    db_cols = [
        "internal_id",
        "product",
        "review_date",
        "review_text",
        "cleaned_text",
        "rating",
        "is_valid_for_analysis",
        "sentiment_label",
        "sentiment_confidence",
        "needs_manual_review",
        "review_flag_reason",
        "topic_id",
        "topic_label",
    ]
    save_df = pd.DataFrame()
    for col in db_cols:
        save_df[col] = df[col] if col in df.columns else None
    save_df.insert(0, "dataset_id", dataset_id)

    save_df.to_sql("analyzed_reviews", con=engine, if_exists="append", index=False)
    return dataset_id


def load_saved_datasets() -> pd.DataFrame:
    """Return a list of all previously saved datasets."""
    engine = get_engine()
    query = "SELECT dataset_id, dataset_name, total_rows, valid_rows, uploaded_at FROM datasets ORDER BY uploaded_at DESC"
    return pd.read_sql(query, con=engine)


def update_analyzed_review_status(
    dataset_id: int,
    internal_id: int,
    sentiment_label: str,
    is_valid_for_analysis: bool,
    needs_manual_review: bool,
    review_flag_reason: str,
) -> None:
    """Persist a manual-review correction for a previously saved dataset row in MySQL."""
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE analyzed_reviews "
                "SET sentiment_label = :sentiment_label, "
                "    is_valid_for_analysis = :is_valid, "
                "    needs_manual_review = :needs_review, "
                "    review_flag_reason = :reason "
                "WHERE dataset_id = :dataset_id AND internal_id = :internal_id"
            ),
            {
                "sentiment_label": sentiment_label,
                "is_valid": bool(is_valid_for_analysis),
                "needs_review": bool(needs_manual_review),
                "reason": review_flag_reason,
                "dataset_id": int(dataset_id),
                "internal_id": int(internal_id),
            },
        )

def init_mobile_tables() -> None:
    """Create the mobile_reviews and review_aspects tables if they do not exist."""
    engine = get_engine()
    create_mobile_reviews_sql = """
    CREATE TABLE IF NOT EXISTS mobile_reviews (
        review_id INT AUTO_INCREMENT PRIMARY KEY,
        phone_model VARCHAR(150) NOT NULL,
        variant VARCHAR(50),
        price_range VARCHAR(50),
        rating FLOAT NULL,
        review_text TEXT NOT NULL,
        overall_sentiment VARCHAR(20),
        overall_confidence FLOAT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """
    create_aspects_sql = """
    CREATE TABLE IF NOT EXISTS review_aspects (
        aspect_id INT AUTO_INCREMENT PRIMARY KEY,
        review_id INT NOT NULL,
        aspect_category VARCHAR(100) NOT NULL,
        extracted_clause TEXT NOT NULL,
        detected_specs VARCHAR(255),
        sentiment_label VARCHAR(20) NOT NULL,
        sentiment_confidence FLOAT NULL,
        FOREIGN KEY (review_id) REFERENCES mobile_reviews(review_id) ON DELETE CASCADE
    );
    """
    with engine.begin() as conn:
        conn.execute(text(create_mobile_reviews_sql))
        conn.execute(text(create_aspects_sql))


def save_mobile_review(
    phone_model: str,
    variant: str,
    price_range: str,
    rating: float | None,
    review_text: str,
    overall_sentiment: str,
    overall_confidence: float | None,
    aspects: list[dict],
) -> int:
    """Save a free-text mobile review and its auto-extracted aspect rows into MySQL."""
    init_mobile_tables()
    engine = get_engine()

    with engine.begin() as conn:
        result = conn.execute(
            text(
                "INSERT INTO mobile_reviews "
                "(phone_model, variant, price_range, rating, review_text, overall_sentiment, overall_confidence) "
                "VALUES (:phone_model, :variant, :price_range, :rating, :review_text, :overall_sentiment, :overall_confidence)"
            ),
            {
                "phone_model": phone_model.strip(),
                "variant": variant.strip() if variant else None,
                "price_range": price_range.strip() if price_range else None,
                "rating": rating,
                "review_text": review_text.strip(),
                "overall_sentiment": overall_sentiment,
                "overall_confidence": overall_confidence,
            },
        )
        review_id = int(result.lastrowid)

        for asp in aspects:
            conn.execute(
                text(
                    "INSERT INTO review_aspects "
                    "(review_id, aspect_category, extracted_clause, detected_specs, sentiment_label, sentiment_confidence) "
                    "VALUES (:review_id, :aspect_category, :extracted_clause, :detected_specs, :sentiment_label, :sentiment_confidence)"
                ),
                {
                    "review_id": review_id,
                    "aspect_category": asp["aspect_category"],
                    "extracted_clause": asp["extracted_clause"],
                    "detected_specs": asp.get("detected_specs", ""),
                    "sentiment_label": asp["sentiment_label"],
                    "sentiment_confidence": asp.get("sentiment_confidence"),
                },
            )

    return review_id


def load_mobile_reviews() -> pd.DataFrame:
    """Load all saved mobile reviews from MySQL."""
    init_mobile_tables()
    engine = get_engine()
    query = "SELECT * FROM mobile_reviews ORDER BY created_at DESC"
    return pd.read_sql(query, con=engine)


def load_review_aspects() -> pd.DataFrame:
    """Load all auto-extracted aspect rows joined with phone model, variant, and price range."""
    init_mobile_tables()
    engine = get_engine()
    query = """
    SELECT
        r.review_id,
        r.phone_model,
        r.variant,
        r.price_range,
        r.rating,
        r.created_at,
        a.aspect_category,
        a.extracted_clause,
        a.detected_specs,
        a.sentiment_label,
        a.sentiment_confidence
    FROM review_aspects a
    JOIN mobile_reviews r ON a.review_id = r.review_id
    ORDER BY r.created_at DESC
    """
    return pd.read_sql(query, con=engine)

def load_all_reviews_unified() -> pd.DataFrame:
    """Combine all reviews from mobile_reviews (v2) and analyzed_reviews (v1) into one unified DataFrame."""
    init_tables()
    init_mobile_tables()
    engine = get_engine()

    # 1. Load v2 Mobile Reviews
    mobile_query = """
    SELECT
        CONCAT('MOB-', review_id) AS record_id,
        'Mobile Review (v2)' AS source,
        phone_model AS product,
        variant,
        price_range,
        rating,
        review_text,
        overall_sentiment AS sentiment,
        overall_confidence AS confidence,
        created_at AS review_time
    FROM mobile_reviews
    """

    # 2. Load v1 Bulk CSV Reviews
    csv_query = """
    SELECT
        CONCAT('CSV-', a.id) AS record_id,
        CONCAT('CSV: ', d.dataset_name) AS source,
        a.product AS product,
        'Standard' AS variant,
        'N/A' AS price_range,
        a.rating,
        a.review_text,
        a.sentiment_label AS sentiment,
        a.sentiment_confidence AS confidence,
        COALESCE(a.review_date, d.uploaded_at) AS review_time
    FROM analyzed_reviews a
    JOIN datasets d ON a.dataset_id = d.dataset_id
    WHERE a.is_valid_for_analysis = TRUE
    """

    frames = []
    for query in (mobile_query, csv_query):
        try:
            df_part = pd.read_sql(query, con=engine)
            if not df_part.empty:
                frames.append(df_part)
        except Exception:
            pass

    if not frames:
        return pd.DataFrame(
            columns=[
                "record_id",
                "source",
                "product",
                "variant",
                "price_range",
                "rating",
                "review_text",
                "sentiment",
                "confidence",
                "review_time",
            ]
        )

    combined = pd.concat(frames, ignore_index=True)
    combined["review_time"] = pd.to_datetime(combined["review_time"], errors="coerce")
    combined["sentiment"] = combined["sentiment"].fillna("unknown").str.lower()
    combined = combined.sort_values("review_time", ascending=False, na_position="last").reset_index(drop=True)
    return combined