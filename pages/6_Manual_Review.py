import pandas as pd
import streamlit as st
from database.db_operations import save_analysis_to_db, update_analyzed_review_status


def _sync_row_to_mysql(idx: int) -> None:
    """Persist a single manual-review change to MySQL if this dataset is already saved."""
    dataset_id = st.session_state.get("saved_dataset_id")
    if not dataset_id:
        return
    df = st.session_state["analyzed_df"]
    internal_id = df.at[idx, "internal_id"] if "internal_id" in df.columns else None
    if internal_id is None or pd.isna(internal_id):
        return
    try:
        update_analyzed_review_status(
            dataset_id=int(dataset_id),
            internal_id=int(internal_id),
            sentiment_label=str(df.at[idx, "sentiment_label"]),
            is_valid_for_analysis=bool(df.at[idx, "is_valid_for_analysis"]),
            needs_manual_review=bool(df.at[idx, "needs_manual_review"]),
            review_flag_reason=str(df.at[idx, "review_flag_reason"]),
        )
    except Exception:
        pass

st.set_page_config(page_title="Manual Review", page_icon="🧑‍⚖️", layout="wide")
st.title("6. Manual Review Queue (Human-in-the-Loop)")
st.caption(
    "Inspect reviews flagged for low model confidence, mixed sentiment, or rating-vs-text mismatches, and confirm or override the AI label."
)

analyzed_df = st.session_state.get("analyzed_df")
if analyzed_df is None or "needs_manual_review" not in analyzed_df.columns:
    st.warning("Run **3. Sentiment Analysis** first to populate the manual review queue.")
    st.stop()

# Ensure audit columns exist so original AI predictions are never lost
if "original_sentiment_label" not in analyzed_df.columns:
    analyzed_df["original_sentiment_label"] = analyzed_df["sentiment_label"]
if "original_flag_reason" not in analyzed_df.columns:
    analyzed_df["original_flag_reason"] = analyzed_df["review_flag_reason"]

flagged_mask = (analyzed_df["is_valid_for_analysis"] == True) & (
    analyzed_df["needs_manual_review"] == True
)
flagged_df = analyzed_df[flagged_mask].sort_values(by="sentiment_confidence", ascending=True)

# Top KPIs & Accurate Progress Tracking (includes both verified and excluded rows)
flag_str = analyzed_df["review_flag_reason"].astype(str)
verified_mask = flag_str.str.startswith("Manually verified")
excluded_mask = flag_str.str.startswith("Manually excluded")

resolved_count = int((verified_mask | excluded_mask).sum())
total_flagged = len(flagged_df) + resolved_count

col_m1, col_m2, col_m3 = st.columns(3)
with col_m1:
    with st.container(border=True):
        st.metric("Pending Review", len(flagged_df))
with col_m2:
    with st.container(border=True):
        st.metric("Manually Verified", int(verified_mask.sum()))
with col_m3:
    with st.container(border=True):
        st.metric("Marked Invalid / Excluded", int(excluded_mask.sum()))

if total_flagged > 0:
    st.progress(min(resolved_count / total_flagged, 1.0))

st.write("")

# ==========================================================
# PENDING QUEUE
# ==========================================================
if flagged_df.empty:
    st.success("All flagged reviews have been resolved!")
else:
    reasons = flagged_df["review_flag_reason"].dropna().unique().tolist()
    selected_reasons = st.multiselect("Filter by Flag Reason", options=reasons, default=reasons)
    filtered_df = flagged_df[flagged_df["review_flag_reason"].isin(selected_reasons)]

    if filtered_df.empty:
        st.info("No pending reviews match the selected flag reason.")
    else:
        st.caption(f"Showing **{min(len(filtered_df), 10)}** of **{len(filtered_df)}** pending reviews (lowest confidence first):")

        for idx, row in filtered_df.head(10).iterrows():
            with st.container(border=True):
                header = f"Review #{row.get('internal_id', idx)}"
                if pd.notna(row.get("product")) and str(row["product"]).strip():
                    header += f" — {row['product']}"
                if pd.notna(row.get("rating")):
                    star_count = max(1, min(5, int(float(row["rating"]))))
                    header += f" | Rating: {'⭐' * star_count} ({row['rating']})"

                st.markdown(f"**{header}**")
                st.info(row["review_text"])

                conf_val = (
                    f"{float(row['sentiment_confidence']):.2f}"
                    if pd.notna(row.get("sentiment_confidence"))
                    else "N/A"
                )
                st.caption(
                    f"AI Predicted: **{row['sentiment_label']}** "
                    f"(Confidence: {conf_val}) | "
                    f"Flag Reason: *{row['review_flag_reason']}*"
                )

                # One-click resolution buttons
                c1, c2, c3, c4 = st.columns([1, 1, 1, 1.2])
                for col, label, icon in [
                    (c1, "positive", "👍 Positive"),
                    (c2, "neutral", "😐 Neutral"),
                    (c3, "negative", "👎 Negative"),
                ]:
                    btn_type = "primary" if row["sentiment_label"] == label else "secondary"
                    if col.button(icon, key=f"{label}_{idx}", type=btn_type, width="stretch"):
                        st.session_state["analyzed_df"].at[idx, "sentiment_label"] = label
                        st.session_state["analyzed_df"].at[idx, "needs_manual_review"] = False
                        st.session_state["analyzed_df"].at[idx, "review_flag_reason"] = (
                            f"Manually verified ({label})"
                        )
                        _sync_row_to_mysql(idx)
                        st.rerun()

                if c4.button("🗑️ Mark Invalid", key=f"invalid_{idx}", width="stretch"):
                    st.session_state["analyzed_df"].at[idx, "is_valid_for_analysis"] = False
                    st.session_state["analyzed_df"].at[idx, "needs_manual_review"] = False
                    st.session_state["analyzed_df"].at[idx, "review_flag_reason"] = (
                        "Manually excluded (invalid)"
                    )
                    _sync_row_to_mysql(idx)
                    st.rerun()

# ==========================================================
# RESOLVED HISTORY & UNDO (FIX ACCIDENTAL CLICKS)
# ==========================================================
st.divider()
st.subheader("Manually Resolved & Excluded History")

history_df = st.session_state["analyzed_df"][verified_mask | excluded_mask]
if history_df.empty:
    st.info("No reviews manually resolved in this session yet.")
else:
    display_cols = [
        c
        for c in [
            "internal_id",
            "product",
            "review_text",
            "rating",
            "original_sentiment_label",
            "sentiment_label",
            "review_flag_reason",
        ]
        if c in history_df.columns
    ]
    st.dataframe(history_df[display_cols], width="stretch", hide_index=True)

    # Quick Undo / Re-open control
    u_col1, u_col2 = st.columns([3, 1])
    with u_col1:
        reopen_options = {
            idx: f"Review #{row.get('internal_id', idx)} — {str(row['review_text'])[:70]} ({row['review_flag_reason']})"
            for idx, row in history_df.iterrows()
        }
        chosen_idx = st.selectbox(
            "Made a mistake? Select a resolved review to re-open:",
            options=list(reopen_options.keys()),
            format_func=lambda k: reopen_options[k],
        )
    with u_col2:
        st.write("")
        st.write("")
        if st.button("↩️ Re-open Review", width="stretch"):
            orig_sent = st.session_state["analyzed_df"].at[chosen_idx, "original_sentiment_label"]
            orig_reason = st.session_state["analyzed_df"].at[chosen_idx, "original_flag_reason"]
            st.session_state["analyzed_df"].at[chosen_idx, "is_valid_for_analysis"] = True
            st.session_state["analyzed_df"].at[chosen_idx, "needs_manual_review"] = True
            st.session_state["analyzed_df"].at[chosen_idx, "sentiment_label"] = orig_sent
            st.session_state["analyzed_df"].at[chosen_idx, "review_flag_reason"] = orig_reason
            _sync_row_to_mysql(chosen_idx)
            st.rerun()

    st.divider()
    if st.session_state.get("saved_dataset_id"):
        st.success(
            f"Auto-sync active: manual corrections are automatically saved to MySQL (Dataset ID: `{st.session_state['saved_dataset_id']}`)."
        )
    else:
        if st.button("💾 Save Corrections to MySQL Now", type="primary", width="stretch"):
            try:
                ds_name = st.session_state.get("dataset_name", "manual_reviewed_dataset.csv")
                ds_id = save_analysis_to_db(ds_name, st.session_state["analyzed_df"])
                st.session_state["saved_dataset_id"] = ds_id
                st.success(f"Saved to MySQL (Dataset ID: `{ds_id}`). Future edits will auto-sync!")
            except Exception as e:
                st.error(f"Failed to save to MySQL: {e}")