import plotly.express as px
import streamlit as st
from modules.confidence import apply_confidence_flags
from modules.sentiment import analyze_sentiment

st.set_page_config(page_title="Sentiment Analysis", layout="wide")
st.title("3. Sentiment Analysis & Confidence Scoring")

if "processed_df" not in st.session_state:
    st.warning("No dataset loaded yet. Please go to **1. Upload Dataset** and upload a CSV first.")
    st.stop()

processed_df = st.session_state["processed_df"]
dataset_name = st.session_state.get("dataset_name", "dataset")
dataset_signature = f"{dataset_name}_{len(processed_df)}"

# Auto-run local RoBERTa once per unique uploaded dataset
if st.session_state.get("scored_dataset_signature") != dataset_signature:
    with st.spinner("Auto-running local sentiment analysis on your uploaded dataset..."):
        st.session_state["scored_df"] = analyze_sentiment(processed_df)
        st.session_state["scored_dataset_signature"] = dataset_signature

# Slider updates flags instantly without re-running RoBERTa
col_slider, col_btn = st.columns([4, 1])
with col_slider:
    threshold = st.slider(
        "Low-Confidence Threshold (updates flags instantly)",
        min_value=0.40,
        max_value=0.90,
        value=0.65,
        step=0.05,
    )
with col_btn:
    st.write("")
    st.write("")
    if st.button("🔄 Re-run AI", width="stretch"):
        with st.spinner("Re-running local sentiment analysis..."):
            st.session_state["scored_df"] = analyze_sentiment(processed_df)
            st.session_state["scored_dataset_signature"] = dataset_signature

# Apply confidence & mismatch flags dynamically
analyzed_df = apply_confidence_flags(
    st.session_state["scored_df"], confidence_threshold=threshold
)
st.session_state["analyzed_df"] = analyzed_df

valid_df = analyzed_df[analyzed_df["is_valid_for_analysis"] == True]

pos_count = int((valid_df["sentiment_label"] == "positive").sum())
neu_count = int((valid_df["sentiment_label"] == "neutral").sum())
neg_count = int((valid_df["sentiment_label"] == "negative").sum())
flagged_count = int(valid_df["needs_manual_review"].sum())

c1, c2, c3, c4 = st.columns(4)
c1.metric("Positive", pos_count)
c2.metric("Neutral", neu_count)
c3.metric("Negative", neg_count)
c4.metric("Flagged for Manual Review", flagged_count)

# Sentiment distribution chart
counts_df = valid_df["sentiment_label"].value_counts().reset_index()
counts_df.columns = ["Sentiment", "Count"]
fig = px.bar(
    counts_df,
    x="Sentiment",
    y="Count",
    color="Sentiment",
    color_discrete_map={
        "positive": "#2ecc71",
        "neutral": "#95a5a6",
        "negative": "#e74c3c",
    },
    title="Sentiment Distribution (Valid Reviews)",
)
st.plotly_chart(fig, width="stretch")

st.subheader("Sentiment Results Table")
display_cols = [
    col
    for col in [
        "internal_id",
        "product",
        "review_text",
        "rating",
        "sentiment_label",
        "sentiment_confidence",
        "needs_manual_review",
        "review_flag_reason",
    ]
    if col in valid_df.columns
]
st.dataframe(valid_df[display_cols], width="stretch")