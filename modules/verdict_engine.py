import pandas as pd


def build_phone_aspect_summary(
    aspects_df: pd.DataFrame, phone_model: str | None = None
) -> pd.DataFrame:
    """Aggregate positive, neutral, and negative counts per phone and aspect category."""
    if aspects_df is None or aspects_df.empty:
        return pd.DataFrame()

    df = aspects_df.copy()
    if phone_model:
        df = df[df["phone_model"] == phone_model]

    if df.empty:
        return pd.DataFrame()

    rows = []
    grouped = df.groupby(["phone_model", "aspect_category"], dropna=False)

    for (phone, category), grp in grouped:
        total = len(grp)
        pos = int((grp["sentiment_label"] == "positive").sum())
        neu = int((grp["sentiment_label"] == "neutral").sum())
        neg = int((grp["sentiment_label"] == "negative").sum())

        pos_pct = round((pos / total) * 100, 1)
        neg_pct = round((neg / total) * 100, 1)
        net_score = round(pos_pct - neg_pct, 1)

        # Collect unique detected specs for this category
        raw_specs = [
            s.strip()
            for val in grp["detected_specs"].dropna().astype(str)
            for s in val.split(",")
            if s.strip()
        ]
        unique_specs = ", ".join(dict.fromkeys(raw_specs))

        # Pick representative positive & negative quotes
        pos_quotes = grp[grp["sentiment_label"] == "positive"]["extracted_clause"].tolist()
        neg_quotes = grp[grp["sentiment_label"] == "negative"]["extracted_clause"].tolist()
        any_quote = grp["extracted_clause"].iloc[0] if not grp.empty else ""

        rows.append(
            {
                "phone_model": phone,
                "aspect_category": category,
                "total_mentions": total,
                "positive": pos,
                "neutral": neu,
                "negative": neg,
                "positive_pct": pos_pct,
                "negative_pct": neg_pct,
                "net_score": net_score,
                "detected_specs": unique_specs,
                "sample_positive_quote": pos_quotes[0] if pos_quotes else "",
                "sample_negative_quote": neg_quotes[0] if neg_quotes else "",
                "sample_quote": any_quote,
            }
        )

    summary_df = (
        pd.DataFrame(rows)
        .sort_values(["phone_model", "net_score", "total_mentions"], ascending=[True, False, False])
        .reset_index(drop=True)
    )
    return summary_df


def generate_phone_verdict(aspects_df: pd.DataFrame, phone_model: str) -> dict:
    """Generate the final Positive Record, Negative Record, and buying decision for a phone."""
    summary_df = build_phone_aspect_summary(aspects_df, phone_model=phone_model)

    if summary_df.empty:
        return {
            "phone_model": phone_model,
            "total_aspect_mentions": 0,
            "positive_record": [],
            "negative_record": [],
            "mixed_record": [],
            "detected_specs": [],
            "final_decision": f"No analyzed reviews available yet for {phone_model}.",
            "summary_df": summary_df,
        }

    positive_record = []
    negative_record = []
    mixed_record = []

    for _, row in summary_df.iterrows():
        entry = {
            "category": row["aspect_category"],
            "total_mentions": int(row["total_mentions"]),
            "positive": int(row["positive"]),
            "neutral": int(row["neutral"]),
            "negative": int(row["negative"]),
            "positive_pct": float(row["positive_pct"]),
            "negative_pct": float(row["negative_pct"]),
            "net_score": float(row["net_score"]),
            "specs": row["detected_specs"],
            "quote": (
                row["sample_positive_quote"]
                if row["positive"] > row["negative"]
                else (row["sample_negative_quote"] if row["negative"] > row["positive"] else row["sample_quote"])
            ),
        }

        if row["positive"] > row["negative"] and row["positive_pct"] >= 50.0:
            positive_record.append(entry)
        elif row["negative"] > row["positive"] and row["negative_pct"] >= 50.0:
            negative_record.append(entry)
        else:
            mixed_record.append(entry)

    # Sort strengths by highest positive %, weaknesses by highest negative %
    positive_record.sort(key=lambda x: (x["positive_pct"], x["total_mentions"]), reverse=True)
    negative_record.sort(key=lambda x: (x["negative_pct"], x["total_mentions"]), reverse=True)

    # Collect all unique specs across the phone
    all_specs = [
        s.strip()
        for val in summary_df["detected_specs"].dropna().astype(str)
        for s in val.split(",")
        if s.strip()
    ]
    unique_specs = list(dict.fromkeys(all_specs))

    # Build final decision statement
    pos_names = [item["category"] for item in positive_record[:4]]
    neg_names = [item["category"] for item in negative_record[:4]]

    if pos_names and neg_names:
        decision = (
            f"**{phone_model}** has a strong positive record for **{', '.join(pos_names)}**, "
            f"but shows negative user feedback in **{', '.join(neg_names)}**."
        )
    elif pos_names:
        decision = (
            f"**{phone_model}** has a consistently positive record across **{', '.join(pos_names)}** "
            f"with no major recurring weaknesses reported yet."
        )
    elif neg_names:
        decision = (
            f"**{phone_model}** currently has negative user feedback in **{', '.join(neg_names)}**; "
            f"buyers should consider alternatives."
        )
    else:
        decision = (
            f"**{phone_model}** has mostly neutral or mixed user feedback so far; "
            f"more reviews are needed for a decisive verdict."
        )

    return {
        "phone_model": phone_model,
        "total_aspect_mentions": int(summary_df["total_mentions"].sum()),
        "positive_record": positive_record,
        "negative_record": negative_record,
        "mixed_record": mixed_record,
        "detected_specs": unique_specs,
        "final_decision": decision,
        "summary_df": summary_df,
    }


def compare_phones(
    aspects_df: pd.DataFrame,
    phone_models: list[str] | None = None,
    price_range: str | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Compare multiple phones across smartphone categories.
    Returns:
      - comparison_pivot: DataFrame (rows=aspect_category, cols=phone_model, values=positive_pct)
      - winners_df: DataFrame showing the best phone for each category
    """
    if aspects_df is None or aspects_df.empty:
        return pd.DataFrame(), pd.DataFrame()

    df = aspects_df.copy()
    if price_range and price_range != "All":
        df = df[df["price_range"] == price_range]
    if phone_models:
        df = df[df["phone_model"].isin(phone_models)]

    summary_df = build_phone_aspect_summary(df)
    if summary_df.empty:
        return pd.DataFrame(), pd.DataFrame()

    comparison_pivot = summary_df.pivot(
        index="aspect_category", columns="phone_model", values="positive_pct"
    ).fillna(0.0)

    winner_rows = []
    for category, grp in summary_df.groupby("aspect_category"):
        best = grp.sort_values(["net_score", "positive_pct", "total_mentions"], ascending=False).iloc[0]
        winner_rows.append(
            {
                "Category": category,
                "Best Phone": best["phone_model"],
                "Positive %": f"{best['positive_pct']}%",
                "Mentions": int(best["total_mentions"]),
                "Net Score": float(best["net_score"]),
            }
        )

    winners_df = pd.DataFrame(winner_rows).sort_values("Category").reset_index(drop=True)
    return comparison_pivot, winners_df