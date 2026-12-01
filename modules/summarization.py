import pandas as pd


def generate_executive_insights(
    df: pd.DataFrame,
    topic_summary_df: pd.DataFrame | None = None,
    rep_reviews: dict | None = None,
) -> dict:
    """Generate structured, evidence-backed executive insights from analyzed customer reviews."""
    valid_df = df[df["is_valid_for_analysis"] == True].copy()
    total_valid = len(valid_df)

    if total_valid == 0:
        return {
            "overview": "No valid reviews available to summarize.",
            "stats": {
                "total_valid": 0,
                "positive": 0,
                "neutral": 0,
                "negative": 0,
                "positive_pct": 0.0,
                "neutral_pct": 0.0,
                "negative_pct": 0.0,
                "net_sentiment": 0.0,
                "pending_review": 0,
                "manually_verified": 0,
            },
            "top_issues": [],
            "top_strengths": [],
            "product_highlights": [],
            "recommendations": [],
        }

    # --- 1. Overall Sentiment & Human-Review Metrics ---
    has_sentiment = "sentiment_label" in valid_df.columns and valid_df["sentiment_label"].notna().any()
    has_product = "product" in valid_df.columns and valid_df["product"].notna().any()

    pending_review = (
        int(valid_df["needs_manual_review"].sum())
        if "needs_manual_review" in valid_df.columns
        else 0
    )
    manually_verified = (
        int(
            valid_df["review_flag_reason"]
            .astype(str)
            .str.startswith("Manually verified")
            .sum()
        )
        if "review_flag_reason" in valid_df.columns
        else 0
    )

    if has_sentiment:
        pos = int((valid_df["sentiment_label"] == "positive").sum())
        neu = int((valid_df["sentiment_label"] == "neutral").sum())
        neg = int((valid_df["sentiment_label"] == "negative").sum())
        pos_pct = round((pos / total_valid) * 100, 1)
        neu_pct = round((neu / total_valid) * 100, 1)
        neg_pct = round((neg / total_valid) * 100, 1)
        net_sentiment = round(pos_pct - neg_pct, 1)

        overview = (
            f"Analyzed {total_valid} valid customer reviews: "
            f"{pos_pct}% positive ({pos}), {neg_pct}% negative ({neg}), and {neu} neutral. "
            f"{manually_verified} review(s) have been human-verified and {pending_review} flagged review(s) remain pending."
        )
    else:
        pos = neu = neg = 0
        pos_pct = neu_pct = neg_pct = net_sentiment = 0.0
        overview = (
            f"Analyzed {total_valid} valid customer reviews. "
            "Run Sentiment Analysis to populate sentiment percentages."
        )

    stats = {
        "total_valid": total_valid,
        "positive": pos,
        "neutral": neu,
        "negative": neg,
        "positive_pct": pos_pct,
        "neutral_pct": neu_pct,
        "negative_pct": neg_pct,
        "net_sentiment": net_sentiment,
        "pending_review": pending_review,
        "manually_verified": manually_verified,
    }

    # --- 2. Top Issues, Strengths & Severity-Ranked Recommendations ---
    top_issues = []
    top_strengths = []
    recommendations = []

    if topic_summary_df is not None and not topic_summary_df.empty:
        # Pain points ranked by negative count then negative %
        neg_topics = topic_summary_df[topic_summary_df["negative"] > 0].sort_values(
            ["negative", "review_count"], ascending=[False, False]
        )
        for _, row in neg_topics.head(3).iterrows():
            tid = int(row["topic_id"])
            neg_cnt = int(row["negative"])
            tot_cnt = max(int(row["review_count"]), 1)
            neg_share = round((neg_cnt / tot_cnt) * 100, 1)

            # Find affected products for this topic's negative reviews
            affected_products: list[str] = []
            if has_product and "topic_id" in valid_df.columns and has_sentiment:
                sub_neg = valid_df[
                    (valid_df["topic_id"] == tid) & (valid_df["sentiment_label"] == "negative")
                ]
                if not sub_neg.empty:
                    affected_products = sub_neg["product"].dropna().value_counts().head(3).index.tolist()

            quote = ""
            quote_product = ""
            if rep_reviews and tid in rep_reviews and not rep_reviews[tid].empty:
                neg_quotes = rep_reviews[tid]
                if "sentiment_label" in neg_quotes.columns:
                    only_neg = neg_quotes[neg_quotes["sentiment_label"] == "negative"]
                    if not only_neg.empty:
                        neg_quotes = only_neg
                quote = str(neg_quotes.iloc[0]["review_text"])
                if "product" in neg_quotes.columns and pd.notna(neg_quotes.iloc[0]["product"]):
                    quote_product = str(neg_quotes.iloc[0]["product"])

            severity = "High" if (neg_cnt >= 3 or neg_share >= 60.0) else "Medium"

            top_issues.append(
                {
                    "topic_id": tid,
                    "topic": row["topic_label"],
                    "keywords": row["keywords"],
                    "negative_count": neg_cnt,
                    "total_count": tot_cnt,
                    "negative_pct": neg_share,
                    "affected_products": affected_products,
                    "evidence_quote": quote,
                    "quote_product": quote_product,
                    "severity": severity,
                }
            )

            prod_note = f" (primarily affecting {', '.join(affected_products)})" if affected_products else ""
            recommendations.append(
                {
                    "priority": severity,
                    "keywords": row["keywords"],
                    "text": (
                        f"Investigate **{row['keywords']}**{prod_note} — "
                        f"{neg_cnt} of {tot_cnt} reviews ({neg_share}%) in this theme are negative."
                    ),
                }
            )

        # Strengths ranked by positive count
        pos_topics = topic_summary_df[topic_summary_df["positive"] > 0].sort_values(
            ["positive", "review_count"], ascending=[False, False]
        )
        for _, row in pos_topics.head(3).iterrows():
            tid = int(row["topic_id"])
            pos_cnt = int(row["positive"])
            tot_cnt = max(int(row["review_count"]), 1)
            pos_share = round((pos_cnt / tot_cnt) * 100, 1)

            top_products: list[str] = []
            if has_product and "topic_id" in valid_df.columns and has_sentiment:
                sub_pos = valid_df[
                    (valid_df["topic_id"] == tid) & (valid_df["sentiment_label"] == "positive")
                ]
                if not sub_pos.empty:
                    top_products = sub_pos["product"].dropna().value_counts().head(3).index.tolist()

            quote = ""
            quote_product = ""
            if rep_reviews and tid in rep_reviews and not rep_reviews[tid].empty:
                pos_quotes = rep_reviews[tid]
                if "sentiment_label" in pos_quotes.columns:
                    only_pos = pos_quotes[pos_quotes["sentiment_label"] == "positive"]
                    if not only_pos.empty:
                        pos_quotes = only_pos
                quote = str(pos_quotes.iloc[0]["review_text"])
                if "product" in pos_quotes.columns and pd.notna(pos_quotes.iloc[0]["product"]):
                    quote_product = str(pos_quotes.iloc[0]["product"])

            top_strengths.append(
                {
                    "topic_id": tid,
                    "topic": row["topic_label"],
                    "keywords": row["keywords"],
                    "positive_count": pos_cnt,
                    "total_count": tot_cnt,
                    "positive_pct": pos_share,
                    "top_products": top_products,
                    "evidence_quote": quote,
                    "quote_product": quote_product,
                }
            )

    # --- 3. Product-Level Scorecard ---
    product_highlights = []
    if has_product and has_sentiment:
        for product, grp in valid_df.groupby("product"):
            p_total = len(grp)
            p_pos = int((grp["sentiment_label"] == "positive").sum())
            p_neu = int((grp["sentiment_label"] == "neutral").sum())
            p_neg = int((grp["sentiment_label"] == "negative").sum())
            p_pos_rate = round((p_pos / p_total) * 100, 1) if p_total else 0.0

            avg_rating = (
                round(float(pd.to_numeric(grp["rating"], errors="coerce").mean()), 2)
                if "rating" in grp.columns and pd.to_numeric(grp["rating"], errors="coerce").notna().any()
                else None
            )

            if p_pos_rate >= 65.0 and p_neg == 0:
                status = "🟢 Strong"
            elif p_neg > p_pos:
                status = "🔴 Needs Attention"
            else:
                status = "🟡 Mixed"

            product_highlights.append(
                {
                    "Product": product,
                    "Status": status,
                    "Valid Reviews": p_total,
                    "Positive": p_pos,
                    "Neutral": p_neu,
                    "Negative": p_neg,
                    "Positive Rate %": p_pos_rate,
                    "Avg Rating": avg_rating,
                }
            )

        product_highlights.sort(key=lambda x: (-x["Positive Rate %"], x["Negative"]))

    return {
        "overview": overview,
        "stats": stats,
        "top_issues": top_issues,
        "top_strengths": top_strengths,
        "product_highlights": product_highlights,
        "recommendations": recommendations,
    }