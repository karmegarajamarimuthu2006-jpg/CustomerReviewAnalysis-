import html
import pandas as pd
import plotly.express as px
import streamlit as st
from modules.embeddings import generate_embeddings
from modules.representative_reviews import get_representative_reviews
from modules.topic_model import (
    compute_cluster_quality,
    find_optimal_topics,
    project_embeddings_2d,
    run_topic_modeling,
)

st.set_page_config(page_title="Topic Analysis", page_icon="🧩", layout="wide")

# ==========================================================
# CUSTOM CLEAN STYLING
# ==========================================================
st.markdown(
    """
<style>
.topic-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-top: 4px solid #4F46E5;
    border-radius: 14px;
    padding: 1.1rem 1.3rem;
    margin-bottom: 1rem;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
}
.topic-card-pos { border-top-color: #10B981; }
.topic-card-neg { border-top-color: #EF4444; }
.topic-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.45rem;
}
.topic-title {
    font-size: 1.05rem;
    font-weight: 700;
    color: #0F172A;
}
.kw-pill {
    display: inline-block;
    background: #EEF2FF;
    color: #3730A3;
    border: 1px solid #C7D2FE;
    padding: 0.14rem 0.55rem;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 600;
    margin: 0.15rem 0.25rem 0.35rem 0;
}
.sent-bar {
    display: flex;
    height: 8px;
    border-radius: 999px;
    overflow: hidden;
    background: #E2E8F0;
    margin: 0.45rem 0 0.65rem 0;
}
.quote-box {
    background: #F8FAFC;
    border-left: 3px solid #6366F1;
    padding: 0.5rem 0.75rem;
    border-radius: 0 8px 8px 0;
    margin: 0.35rem 0;
    font-size: 0.86rem;
    color: #1E293B;
}
</style>
""",
    unsafe_allow_html=True,
)


def esc(val) -> str:
    return html.escape(str(val)) if val is not None else ""


st.title("🧩 4. Topic Modeling & Semantic Cluster Explorer")

base_df = st.session_state.get("analyzed_df", st.session_state.get("processed_df"))
if base_df is None:
    st.warning("No dataset loaded yet. Please go to **1. Upload Dataset** first.")
    st.stop()

valid_mask = base_df["is_valid_for_analysis"] == True
valid_count = int(valid_mask.sum())
if valid_count < 2:
    st.info("Need at least 2 valid reviews to run topic modeling.")
    st.stop()

dataset_name = st.session_state.get("dataset_name", "dataset")
dataset_signature = f"{dataset_name}_{len(base_df)}"
max_slider = max(2, min(8, valid_count - 1))

# ==========================================================
# 1. AUTO-GENERATE & CACHE EMBEDDINGS + OPTIMAL K ONCE
# ==========================================================
if st.session_state.get("embeddings_dataset_signature") != dataset_signature:
    valid_texts = base_df.loc[valid_mask, "cleaned_text"].tolist()
    with st.spinner("Auto-generating local embeddings and finding optimal topic count..."):
        embs = generate_embeddings(valid_texts)
        best_k, best_sil = find_optimal_topics(embs, min_k=2, max_k=max_slider)
        st.session_state["topic_embeddings"] = embs
        st.session_state["recommended_k"] = best_k
        st.session_state["recommended_sil"] = best_sil
        st.session_state["embeddings_dataset_signature"] = dataset_signature
        st.session_state["num_topics_slider"] = best_k
        st.session_state.pop("topic_run_signature", None)

recommended_k = st.session_state.get("recommended_k", 3)
recommended_sil = st.session_state.get("recommended_sil", 0.0)

# ==========================================================
# 2. CONTROLS BAR (SLIDER + AUTO-OPTIMAL + RE-RUN)
# ==========================================================
c_ctrl1, c_ctrl2, c_ctrl3 = st.columns([3.2, 1.5, 1])

with c_ctrl1:
    default_val = min(st.session_state.get("num_topics_slider", recommended_k), max_slider)
    num_topics = st.slider(
        "Number of Topics to Discover (updates instantly)",
        min_value=2,
        max_value=max_slider,
        value=default_val,
        step=1,
        key="num_topics_slider",
    )

with c_ctrl2:
    st.write("")
    st.caption(f"✨ AI Recommended: **{recommended_k} topics** (Silhouette: `{recommended_sil}`)")

with c_ctrl3:
    st.write("")
    if st.button("🔄 Re-run AI", width="stretch"):
        valid_texts = base_df.loc[valid_mask, "cleaned_text"].tolist()
        with st.spinner("Re-generating embeddings..."):
            embs = generate_embeddings(valid_texts)
            best_k, best_sil = find_optimal_topics(embs, min_k=2, max_k=max_slider)
            st.session_state["topic_embeddings"] = embs
            st.session_state["recommended_k"] = best_k
            st.session_state["recommended_sil"] = best_sil
            st.session_state.pop("topic_run_signature", None)
            st.rerun()

# ==========================================================
# 3. AUTO-RUN CLUSTERING WHEN DATASET / K / SENTIMENT CHANGES
# ==========================================================
has_sentiment = "sentiment_label" in base_df.columns and base_df["sentiment_label"].notna().any()
topic_run_signature = f"{dataset_signature}_k{num_topics}_sent{has_sentiment}"

if st.session_state.get("topic_run_signature") != topic_run_signature:
    embeddings = st.session_state["topic_embeddings"]
    topic_df, topic_summary_df, centroids = run_topic_modeling(
        base_df, embeddings, num_topics=num_topics
    )
    rep_reviews = get_representative_reviews(topic_df, embeddings, centroids, top_n=3)

    valid_cluster_ids = topic_df.loc[topic_df["is_valid_for_analysis"] == True, "topic_id"].to_numpy()
    quality_score = compute_cluster_quality(embeddings, valid_cluster_ids)

    st.session_state["analyzed_df"] = topic_df
    st.session_state["topic_summary_df"] = topic_summary_df
    st.session_state["rep_reviews"] = rep_reviews
    st.session_state["cluster_quality"] = quality_score
    st.session_state["topic_run_signature"] = topic_run_signature

topic_df = st.session_state["analyzed_df"]
topic_summary_df = st.session_state["topic_summary_df"]
rep_reviews = st.session_state.get("rep_reviews", {})
quality_score = st.session_state.get("cluster_quality", 0.0)
embeddings = st.session_state["topic_embeddings"]

# ==========================================================
# 4. TOP KPI STRIP
# ==========================================================
pain_topic = "N/A"
if not topic_summary_df.empty and topic_summary_df["negative"].sum() > 0:
    top_neg_row = topic_summary_df.sort_values(["negative", "negative_pct"], ascending=False).iloc[0]
    pain_topic = top_neg_row["topic_label"].split(":")[0] + f" ({int(top_neg_row['negative'])} neg)"

k1, k2, k3, k4 = st.columns(4)
with k1:
    with st.container(border=True):
        st.metric("Valid Reviews Clustered", valid_count)
with k2:
    with st.container(border=True):
        st.metric("Topics Discovered", len(topic_summary_df))
with k3:
    with st.container(border=True):
        st.metric("Top Pain-Point Topic", pain_topic)
with k4:
    with st.container(border=True):
        st.metric("Cluster Quality (Silhouette)", f"{quality_score:.3f}")

st.write("")

# ==========================================================
# 5. FOUR INTERACTIVE TABS
# ==========================================================
tab_cards, tab_map, tab_phone, tab_manage = st.tabs(
    [
        "📊 Topic Cards & Sentiment",
        "🗺️ 2D Semantic Cluster Map",
        "📱 Topic × Phone Breakdown",
        "✏️ Rename Topics & Export",
    ]
)

# ----------------------------------------------------------
# TAB 1: SENTIMENT-STACKED CHART + COLOR-CODED TOPIC CARDS
# ----------------------------------------------------------
with tab_cards:
    if topic_summary_df.empty or "topic_label" not in topic_summary_df.columns:
        st.info("Not enough valid reviews (need at least 2) to generate topic clusters.")
    elif has_sentiment:
        melt_df = topic_summary_df.melt(
            id_vars=["topic_label"],
            value_vars=["positive", "neutral", "negative"],
            var_name="Sentiment",
            value_name="Reviews",
        )
        fig = px.bar(
            melt_df,
            y="topic_label",
            x="Reviews",
            color="Sentiment",
            orientation="h",
            barmode="stack",
            color_discrete_map={
                "positive": "#10B981",
                "neutral": "#94A3B8",
                "negative": "#EF4444",
            },
            title="Sentiment Breakdown per Discovered Topic",
            labels={"topic_label": "Topic"},
        )
    else:
        fig = px.bar(
            topic_summary_df,
            y="topic_label",
            x="review_count",
            orientation="h",
            title="Reviews per Discovered Topic",
            labels={"topic_label": "Topic", "review_count": "Reviews"},
        )

    fig.update_layout(height=340, yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig, width="stretch")

    st.subheader("Discovered Topic Cards & Representative Proof")

    cols = st.columns(2)
    for idx, (_, row) in enumerate(topic_summary_df.iterrows()):
        tid = int(row["topic_id"])
        total = max(int(row["review_count"]), 1)
        pos = int(row["positive"])
        neu = int(row["neutral"])
        neg = int(row["negative"])

        pos_w = round((pos / total) * 100, 1)
        neu_w = round((neu / total) * 100, 1)
        neg_w = round((neg / total) * 100, 1)

        card_cls = "topic-card"
        if neg > pos:
            card_cls += " topic-card-neg"
        elif pos > neg:
            card_cls += " topic-card-pos"

        kw_pills = "".join(
            f'<span class="kw-pill">{esc(k.strip())}</span>'
            for k in str(row["keywords"]).split(",")
            if k.strip()
        )

        quotes_html = ""
        if tid in rep_reviews and not rep_reviews[tid].empty:
            for _, qrow in rep_reviews[tid].head(3).iterrows():
                prod_prefix = (
                    f"<strong>{esc(qrow['product'])}:</strong> "
                    if "product" in qrow and pd.notna(qrow["product"])
                    else ""
                )
                quotes_html += f'<div class="quote-box">{prod_prefix}"{esc(qrow["review_text"])}"</div>'

        sent_summary = (
            f"✅ {pos} Positive &nbsp;•&nbsp; ⚪ {neu} Neutral &nbsp;•&nbsp; ❌ {neg} Negative"
            if has_sentiment
            else f"{total} reviews"
        )

        with cols[idx % 2]:
            st.markdown(
                f'<div class="{card_cls}">'
                f'<div class="topic-header">'
                f'<span class="topic-title">{esc(row["topic_label"])}</span>'
                f'<span style="font-size:0.82rem;font-weight:700;color:#475569;">{total} reviews</span>'
                f"</div>"
                f"<div>{kw_pills}</div>"
                f'<div class="sent-bar">'
                f'<div style="width:{pos_w}%;background:#10B981;"></div>'
                f'<div style="width:{neu_w}%;background:#94A3B8;"></div>'
                f'<div style="width:{neg_w}%;background:#EF4444;"></div>'
                f"</div>"
                f'<div style="font-size:0.8rem;color:#475569;margin-bottom:0.55rem;">{sent_summary}</div>'
                f"{quotes_html}"
                f"</div>",
                unsafe_allow_html=True,
            )

# ----------------------------------------------------------
# TAB 2: INTERACTIVE 2D SEMANTIC CLUSTER MAP (PCA)
# ----------------------------------------------------------
with tab_map:
    st.caption(
        "Each dot is a real customer review projected from 384-dimensional embeddings into 2D space. "
        "Dots close together share similar meaning. Hover over any dot to read the review."
    )

    coords = project_embeddings_2d(embeddings)
    valid_df_map = topic_df[topic_df["is_valid_for_analysis"] == True].copy().reset_index(drop=True)
    if "topic_label" not in valid_df_map.columns:
        valid_df_map["topic_label"] = "Unassigned"
    valid_df_map["x"] = coords[:, 0]
    valid_df_map["y"] = coords[:, 1]
    valid_df_map["short_review"] = valid_df_map["review_text"].astype(str).str.slice(0, 140)

    hover_cols = [
        c for c in ["product", "sentiment_label", "rating", "short_review"] if c in valid_df_map.columns
    ]

    fig_map = px.scatter(
        valid_df_map,
        x="x",
        y="y",
        color="topic_label",
        hover_data=hover_cols,
        title="2D Semantic Map of Customer Reviews",
        labels={"x": "Semantic Axis 1", "y": "Semantic Axis 2", "topic_label": "Topic"},
    )
    fig_map.update_traces(marker=dict(size=12, opacity=0.88, line=dict(width=1, color="#FFFFFF")))
    fig_map.update_layout(height=480)
    st.plotly_chart(fig_map, width="stretch")

# ----------------------------------------------------------
# TAB 3: TOPIC × PHONE HEATMAP (SENTIMENT + COUNT)
# ----------------------------------------------------------
with tab_phone:
    valid_df_p = topic_df[topic_df["is_valid_for_analysis"] == True].copy()
    if "topic_label" not in valid_df_p.columns:
        valid_df_p["topic_label"] = "Unassigned"
    if "product" not in valid_df_p.columns or valid_df_p["product"].dropna().empty:
        st.info("Your uploaded CSV does not contain a `product` column for phone-level topic breakdown.")
    else:
        view_mode = st.radio(
            "Heatmap View Mode",
            options=["🎭 Sentiment (Green = Positive, Red = Negative)", "🔢 Mention Count"],
            horizontal=True,
        )

        if view_mode.startswith("🎭") and has_sentiment:
            score_map = {"positive": 1.0, "neutral": 0.0, "negative": -1.0}
            valid_df_p["sent_num"] = valid_df_p["sentiment_label"].map(score_map).fillna(0.0)

            sent_pivot = valid_df_p.pivot_table(
                index="topic_label",
                columns="product",
                values="sent_num",
                aggfunc="mean",
            )

            text_pivot = pd.DataFrame("", index=sent_pivot.index, columns=sent_pivot.columns)
            for t_lbl in sent_pivot.index:
                for prod in sent_pivot.columns:
                    sub = valid_df_p[
                        (valid_df_p["topic_label"] == t_lbl) & (valid_df_p["product"] == prod)
                    ]
                    if sub.empty:
                        text_pivot.at[t_lbl, prod] = "0"
                    else:
                        p_cnt = int((sub["sentiment_label"] == "positive").sum())
                        n_cnt = int((sub["sentiment_label"] == "negative").sum())
                        neu_cnt = int((sub["sentiment_label"] == "neutral").sum())
                        parts = []
                        if p_cnt:
                            parts.append(f"+{p_cnt}")
                        if n_cnt:
                            parts.append(f"-{n_cnt}")
                        if neu_cnt:
                            parts.append(f"~{neu_cnt}")
                        text_pivot.at[t_lbl, prod] = " / ".join(parts)

            fig_hm = px.imshow(
                sent_pivot,
                aspect="auto",
                color_continuous_scale="RdYlGn",
                zmin=-1,
                zmax=1,
                title="Topic × Phone Sentiment Heatmap (Green = Positive, Yellow = Mixed/Neutral, Red = Negative)",
                labels=dict(x="Phone / Product", y="Discovered Topic", color="Sentiment"),
            )
            fig_hm.update_traces(text=text_pivot.values, texttemplate="%{text}")
            fig_hm.update_layout(height=400)
            st.plotly_chart(fig_hm, width="stretch")
            st.caption(
                "Cell labels: `+N` = Positive reviews, `-N` = Negative reviews, `~N` = Neutral reviews, `0` = No mentions."
            )
        else:
            ct = pd.crosstab(valid_df_p["topic_label"], valid_df_p["product"])
            fig_hm = px.imshow(
                ct,
                text_auto=True,
                aspect="auto",
                color_continuous_scale="BuPu",
                title="Topic × Phone Mention Count Heatmap",
                labels=dict(x="Phone / Product", y="Discovered Topic", color="Reviews"),
            )
            fig_hm.update_layout(height=380)
            st.plotly_chart(fig_hm, width="stretch")

        st.subheader("Topic Summary Table")
        st.dataframe(topic_summary_df, width="stretch", hide_index=True)

# ----------------------------------------------------------
# TAB 4: CUSTOM TOPIC RENAMING & CSV EXPORT
# ----------------------------------------------------------
with tab_manage:
    st.subheader("✏️ Rename Auto-Generated Topics")
    st.caption(
        "Give discovered topics clean business names (e.g., *Charging & Heating Issues*). "
        "Updated names automatically sync to **5. Customer Evidence** and **7. AI Insights**."
    )

    with st.form("rename_topics_form"):
        new_names: dict[int, str] = {}
        for _, row in topic_summary_df.iterrows():
            tid = int(row["topic_id"])
            new_names[tid] = st.text_input(
                f"Topic ID {tid} (Keywords: {row['keywords']})",
                value=row["topic_label"],
                key=f"rename_tid_{tid}",
            )
        save_names = st.form_submit_button("💾 Save Custom Topic Names", type="primary")

    if save_names:
        updated_summary = topic_summary_df.copy()
        updated_summary["topic_label"] = updated_summary["topic_id"].map(new_names)

        updated_df = topic_df.copy()
        for tid, label in new_names.items():
            updated_df.loc[updated_df["topic_id"] == tid, "topic_label"] = label

        st.session_state["topic_summary_df"] = updated_summary
        st.session_state["analyzed_df"] = updated_df
        st.success("Topic names updated across the app!")
        st.rerun()

    st.divider()
    st.subheader("⬇️ Export Topic Analysis")
    ex1, ex2 = st.columns(2)
    with ex1:
        st.download_button(
            "Download Topic Summary CSV",
            data=topic_summary_df.to_csv(index=False).encode("utf-8"),
            file_name="topic_summary.csv",
            mime="text/csv",
            width="stretch",
        )
    with ex2:
        valid_export = topic_df[topic_df["is_valid_for_analysis"] == True]
        st.download_button(
            "Download Reviews with Topic Labels CSV",
            data=valid_export.to_csv(index=False).encode("utf-8"),
            file_name="reviews_with_topics.csv",
            mime="text/csv",
            width="stretch",
        )