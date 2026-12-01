import html

import pandas as pd
import plotly.express as px
import streamlit as st
from database.db_connection import test_connection
from database.db_operations import (
    load_all_reviews_unified,
    load_mobile_reviews,
    load_review_aspects,
    save_analysis_to_db,
)
from modules.summarization import generate_executive_insights

st.set_page_config(page_title="AI Insights & Executive Summary", page_icon="🧠", layout="wide")

# ==========================================================
# CUSTOM CLEAN STYLING
# ==========================================================
st.markdown(
    """
<style>
.exec-box {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-left: 6px solid #4F46E5;
    border-radius: 14px;
    padding: 1.15rem 1.4rem;
    margin-bottom: 1.1rem;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
}
.split-bar {
    display: flex;
    height: 10px;
    border-radius: 999px;
    overflow: hidden;
    background: #E2E8F0;
    margin: 0.65rem 0 0.35rem 0;
}
.insight-card-neg {
    background: #FFFFFF;
    border: 1px solid #FECACA;
    border-top: 4px solid #EF4444;
    border-radius: 14px;
    padding: 1rem 1.2rem;
    margin-bottom: 0.85rem;
    box-shadow: 0 2px 8px rgba(239, 68, 68, 0.05);
}
.insight-card-pos {
    background: #FFFFFF;
    border: 1px solid #BBF7D0;
    border-top: 4px solid #10B981;
    border-radius: 14px;
    padding: 1rem 1.2rem;
    margin-bottom: 0.85rem;
    box-shadow: 0 2px 8px rgba(16, 185, 129, 0.05);
}
.ins-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-bottom: 0.45rem;
}
.ins-title {
    font-size: 1rem;
    font-weight: 700;
    color: #0F172A;
}
.badge-neg {
    background: #FEE2E2;
    color: #991B1B;
    padding: 0.16rem 0.6rem;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 700;
    white-space: nowrap;
}
.badge-pos {
    background: #DCFCE7;
    color: #166534;
    padding: 0.16rem 0.6rem;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 700;
    white-space: nowrap;
}
.prod-pill {
    display: inline-block;
    background: #EEF2FF;
    color: #3730A3;
    border: 1px solid #C7D2FE;
    padding: 0.12rem 0.55rem;
    border-radius: 999px;
    font-size: 0.73rem;
    font-weight: 600;
    margin: 0.1rem 0.25rem 0.4rem 0;
}
.quote-neg {
    background: #FEF2F2;
    border-left: 3px solid #EF4444;
    padding: 0.5rem 0.75rem;
    border-radius: 0 8px 8px 0;
    font-size: 0.86rem;
    color: #1E293B;
    margin-top: 0.35rem;
}
.quote-pos {
    background: #F0FDF4;
    border-left: 3px solid #10B981;
    padding: 0.5rem 0.75rem;
    border-radius: 0 8px 8px 0;
    font-size: 0.86rem;
    color: #1E293B;
    margin-top: 0.35rem;
}
</style>
""",
    unsafe_allow_html=True,
)


def esc(val) -> str:
    return html.escape(str(val)) if val is not None else ""


def build_markdown_report(dataset_name: str, insights: dict) -> str:
    stats = insights["stats"]
    lines = [
        f"# Executive Customer Review Insights — {dataset_name}",
        "",
        "## 1. Executive Overview",
        insights["overview"],
        f"- **Net Sentiment Score:** {stats['net_sentiment']:+.1f}%",
        f"- **Human Review Status:** {stats['manually_verified']} verified, {stats['pending_review']} pending",
        "",
        "## 2. Top Customer Pain Points",
    ]
    if insights["top_issues"]:
        for item in insights["top_issues"]:
            prods = f" | Affected: {', '.join(item['affected_products'])}" if item["affected_products"] else ""
            lines.append(
                f"- **[{item['severity']} Priority] {item['topic']}** — {item['negative_count']}/{item['total_count']} negative ({item['negative_pct']}%){prods}"
            )
            if item["evidence_quote"]:
                lines.append(f"  > *\"{item['evidence_quote']}\"*")
    else:
        lines.append("- None identified.")

    lines.append("\n## 3. Top Customer Strengths")
    if insights["top_strengths"]:
        for item in insights["top_strengths"]:
            prods = f" | Top Models: {', '.join(item['top_products'])}" if item["top_products"] else ""
            lines.append(
                f"- **{item['topic']}** — {item['positive_count']}/{item['total_count']} positive ({item['positive_pct']}%){prods}"
            )
            if item["evidence_quote"]:
                lines.append(f"  > *\"{item['evidence_quote']}\"*")
    else:
        lines.append("- None identified.")

    if insights["product_highlights"]:
        lines.append("\n## 4. Product-Level Summary")
        prod_df = pd.DataFrame(insights["product_highlights"])
        headers = list(prod_df.columns)
        lines.append("| " + " | ".join(headers) + " |")
        lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
        for _, r in prod_df.iterrows():
            row_vals = ["N/A" if pd.isna(r[h]) else str(r[h]) for h in headers]
            lines.append("| " + " | ".join(row_vals) + " |")

    return "\n".join(lines)


def _build_mobile_insights(mob_df: pd.DataFrame, asp_df: pd.DataFrame) -> dict:
    """Synthesize executive insights and aspect-level pain points/strengths from MySQL mobile reviews."""
    total_valid = len(mob_df)
    if total_valid == 0:
        return generate_executive_insights(pd.DataFrame(columns=["is_valid_for_analysis"]))

    sent_series = mob_df["overall_sentiment"].fillna("neutral").str.lower()
    pos = int((sent_series == "positive").sum())
    neu = int((sent_series == "neutral").sum())
    neg = int((sent_series == "negative").sum())
    pos_pct = round((pos / total_valid) * 100, 1)
    neu_pct = round((neu / total_valid) * 100, 1)
    neg_pct = round((neg / total_valid) * 100, 1)
    net_sentiment = round(pos_pct - neg_pct, 1)

    overview = (
        f"Analyzed {total_valid} live mobile reviews from MySQL: "
        f"{pos_pct}% positive ({pos}), {neg_pct}% negative ({neg}), and {neu} neutral."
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
        "pending_review": 0,
        "manually_verified": total_valid,
    }

    top_issues, top_strengths, recommendations = [], [], []
    if asp_df is not None and not asp_df.empty:
        grp = asp_df.groupby("aspect_category", dropna=False)
        cat_rows = []
        for cat, g in grp:
            tot = len(g)
            c_pos = int((g["sentiment_label"] == "positive").sum())
            c_neg = int((g["sentiment_label"] == "negative").sum())
            cat_rows.append(
                {
                    "category": cat,
                    "total": tot,
                    "pos": c_pos,
                    "neg": c_neg,
                    "pos_pct": round((c_pos / tot) * 100, 1),
                    "neg_pct": round((c_neg / tot) * 100, 1),
                    "df": g,
                }
            )

        for item in sorted([r for r in cat_rows if r["neg"] > 0], key=lambda x: (x["neg"], x["neg_pct"]), reverse=True)[:3]:
            neg_g = item["df"][item["df"]["sentiment_label"] == "negative"]
            affected = neg_g["phone_model"].dropna().astype(str).unique().tolist()[:3]
            q_row = neg_g.iloc[0]
            sev = "High" if item["neg_pct"] >= 50 or item["neg"] >= 3 else "Medium"
            top_issues.append(
                {
                    "topic": item["category"],
                    "negative_count": item["neg"],
                    "total_count": item["total"],
                    "negative_pct": item["neg_pct"],
                    "severity": sev,
                    "affected_products": affected,
                    "evidence_quote": str(q_row["extracted_clause"]),
                    "quote_product": str(q_row["phone_model"]),
                }
            )
            recommendations.append(
                {
                    "priority": sev,
                    "text": f"Address **{item['category']}** complaints ({item['neg']}/{item['total']} negative mentions, e.g. {', '.join(affected)}).",
                }
            )

        for item in sorted([r for r in cat_rows if r["pos"] > 0], key=lambda x: (x["pos"], x["pos_pct"]), reverse=True)[:3]:
            pos_g = item["df"][item["df"]["sentiment_label"] == "positive"]
            top_prods = pos_g["phone_model"].dropna().astype(str).unique().tolist()[:3]
            q_row = pos_g.iloc[0]
            top_strengths.append(
                {
                    "topic": item["category"],
                    "positive_count": item["pos"],
                    "total_count": item["total"],
                    "positive_pct": item["pos_pct"],
                    "top_products": top_prods,
                    "evidence_quote": str(q_row["extracted_clause"]),
                    "quote_product": str(q_row["phone_model"]),
                }
            )

    product_highlights = []
    for phone, pgrp in mob_df.groupby("phone_model", dropna=False):
        ptot = len(pgrp)
        psent = pgrp["overall_sentiment"].fillna("neutral").str.lower()
        p_pos = int((psent == "positive").sum())
        p_neu = int((psent == "neutral").sum())
        p_neg = int((psent == "negative").sum())
        avg_r = round(float(pgrp["rating"].dropna().mean()), 2) if pgrp["rating"].notna().any() else None
        product_highlights.append(
            {
                "Product": str(phone),
                "Total Reviews": ptot,
                "Positive": p_pos,
                "Neutral": p_neu,
                "Negative": p_neg,
                "Positive Rate %": round((p_pos / ptot) * 100, 1),
                "Avg Rating": avg_r,
            }
        )
    product_highlights.sort(key=lambda x: (x["Positive Rate %"], x["Total Reviews"]), reverse=True)

    return {
        "overview": overview,
        "stats": stats,
        "top_issues": top_issues,
        "top_strengths": top_strengths,
        "product_highlights": product_highlights,
        "recommendations": recommendations,
    }


st.title("🧠 7. AI Insights & Executive Summary")
st.caption(
    "Evidence-backed executive brief and visual graphs from CSV uploads (including Manual Review edits), live Mobile Reviews, or Unified MySQL data."
)

analyzed_df = st.session_state.get("analyzed_df")
topic_summary_df = st.session_state.get("topic_summary_df")
rep_reviews = st.session_state.get("rep_reviews")
csv_dataset_name = st.session_state.get("dataset_name", "uploaded_reviews.csv")

try:
    mob_df = load_mobile_reviews()
    asp_df = load_review_aspects()
except Exception:
    mob_df = pd.DataFrame()
    asp_df = pd.DataFrame()

source_options = []
if analyzed_df is not None:
    source_options.append("📂 Current CSV Session (incl. Manual Review)")
if not mob_df.empty:
    source_options.append("📱 Mobile Reviews (Live MySQL)")
source_options.append("🌐 Unified (CSV + Mobile Reviews from MySQL)")

if not source_options:
    st.warning("No analyzed CSV or Mobile Reviews found yet. Upload a dataset or submit a mobile review first.")
    st.stop()

selected_source = st.radio(
    "Select Data Source for AI Insights & Graphs:",
    options=source_options,
    horizontal=True,
)

is_csv_session = selected_source.startswith("📂")
is_mobile_live = selected_source.startswith("📱")

if is_csv_session:
    dataset_name = csv_dataset_name
    insights = generate_executive_insights(analyzed_df, topic_summary_df, rep_reviews)
elif is_mobile_live:
    dataset_name = "mobile_reviews (Live MySQL)"
    insights = _build_mobile_insights(mob_df, asp_df)
else:
    dataset_name = "unified_all_reviews (MySQL)"
    try:
        uni_df = load_all_reviews_unified()
    except Exception:
        uni_df = pd.DataFrame()
    if uni_df.empty:
        st.warning("No saved reviews found in MySQL yet. Save a CSV analysis or submit a mobile review first.")
        st.stop()
    uni_mapped = pd.DataFrame(
        {
            "is_valid_for_analysis": True,
            "sentiment_label": uni_df["sentiment"],
            "product": uni_df["product"].fillna("Unspecified"),
            "rating": uni_df["rating"],
            "review_text": uni_df["review_text"],
            "needs_manual_review": False,
            "review_flag_reason": "Saved in MySQL",
        }
    )
    insights = generate_executive_insights(uni_mapped, None, None)

stats = insights["stats"]

# ==========================================================
# 1. TOP 4-CARD EXECUTIVE KPI STRIP
# ==========================================================
top_pain_label = (
    insights["top_issues"][0]["topic"].split(":")[0]
    + f" ({insights['top_issues'][0]['negative_count']} neg)"
    if insights["top_issues"]
    else "None"
)

k1, k2, k3, k4 = st.columns(4)
with k1:
    with st.container(border=True):
        st.metric("Valid Reviews Analyzed", stats["total_valid"])
with k2:
    with st.container(border=True):
        st.metric("Net Sentiment Score", f"{stats['net_sentiment']:+.1f}%")
with k3:
    with st.container(border=True):
        st.metric("#1 Pain-Point Topic", top_pain_label)
with k4:
    with st.container(border=True):
        st.metric(
            "Human Review Status",
            f"{stats['manually_verified']} Verified / {stats['pending_review']} Pending",
        )

st.write("")

# ==========================================================
# 2. THREE ORGANIZED EXECUTIVE TABS
# ==========================================================
tab_brief, tab_products, tab_save = st.tabs(
    [
        "📋 Executive Brief",
        "📱 Product Scorecard & Risk Matrix",
        "💾 Save to MySQL & Export Report",
    ]
)

# ----------------------------------------------------------
# TAB 1: EXECUTIVE BRIEF, PAIN POINTS & STRENGTHS
# ----------------------------------------------------------
with tab_brief:
    st.markdown(
        f'<div class="exec-box">'
        f'<div style="font-size:0.82rem;font-weight:700;text-transform:uppercase;letter-spacing:0.04em;color:#4F46E5;margin-bottom:0.35rem;">Executive Overview • {esc(dataset_name)}</div>'
        f'<div style="font-size:0.98rem;color:#0F172A;line-height:1.55;">{esc(insights["overview"])}</div>'
        f'<div class="split-bar">'
        f'<div style="width:{stats["positive_pct"]}%;background:#10B981;"></div>'
        f'<div style="width:{stats["neutral_pct"]}%;background:#94A3B8;"></div>'
        f'<div style="width:{stats["negative_pct"]}%;background:#EF4444;"></div>'
        f'</div>'
        f'<div style="font-size:0.8rem;color:#475569;">'
        f'✅ <strong>{stats["positive_pct"]}%</strong> Positive ({stats["positive"]}) &nbsp;•&nbsp; '
        f'⚪ <strong>{stats["neutral_pct"]}%</strong> Neutral ({stats["neutral"]}) &nbsp;•&nbsp; '
        f'❌ <strong>{stats["negative_pct"]}%</strong> Negative ({stats["negative"]})'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    # Interactive Sentiment & Category/Topic Graphs for ALL sources (CSV, Manual Review, Mobile)
    g1, g2 = st.columns(2)
    with g1:
        sent_chart_df = pd.DataFrame(
            {
                "Sentiment": ["Positive", "Neutral", "Negative"],
                "Count": [stats["positive"], stats["neutral"], stats["negative"]],
            }
        )
        fig_sent = px.pie(
            sent_chart_df,
            names="Sentiment",
            values="Count",
            hole=0.45,
            color="Sentiment",
            color_discrete_map={
                "Positive": "#10B981",
                "Neutral": "#94A3B8",
                "Negative": "#EF4444",
            },
            title="Overall Sentiment Breakdown",
        )
        fig_sent.update_layout(height=320, margin=dict(t=40, b=10, l=10, r=10))
        st.plotly_chart(fig_sent, width="stretch")

    with g2:
        if is_mobile_live and asp_df is not None and not asp_df.empty:
            asp_counts = (
                asp_df.groupby(["aspect_category", "sentiment_label"])
                .size()
                .reset_index(name="Mentions")
            )
            fig_cat = px.bar(
                asp_counts,
                x="aspect_category",
                y="Mentions",
                color="sentiment_label",
                barmode="stack",
                color_discrete_map={
                    "positive": "#10B981",
                    "neutral": "#94A3B8",
                    "negative": "#EF4444",
                },
                title="Mobile Aspect Sentiment Breakdown",
            )
            fig_cat.update_layout(height=320, margin=dict(t=40, b=10, l=10, r=10), xaxis_title="")
            st.plotly_chart(fig_cat, width="stretch")
        elif is_csv_session and topic_summary_df is not None and not topic_summary_df.empty:
            t_melt = topic_summary_df.melt(
                id_vars=["topic_label"],
                value_vars=["positive", "neutral", "negative"],
                var_name="Sentiment",
                value_name="Reviews",
            )
            fig_cat = px.bar(
                t_melt,
                x="topic_label",
                y="Reviews",
                color="Sentiment",
                barmode="stack",
                color_discrete_map={
                    "positive": "#10B981",
                    "neutral": "#94A3B8",
                    "negative": "#EF4444",
                },
                title="Topic Sentiment Breakdown (incl. Manual Edits)",
            )
            fig_cat.update_layout(height=320, margin=dict(t=40, b=10, l=10, r=10), xaxis_title="")
            st.plotly_chart(fig_cat, width="stretch")
        elif insights["product_highlights"]:
            p_df = pd.DataFrame(insights["product_highlights"]).head(8)
            fig_cat = px.bar(
                p_df,
                x="Product",
                y="Positive Rate %",
                color="Positive Rate %",
                color_continuous_scale="Tealgrn",
                title="Positive Rate % by Product",
            )
            fig_cat.update_layout(height=320, margin=dict(t=40, b=10, l=10, r=10), xaxis_title="")
            st.plotly_chart(fig_cat, width="stretch")

    col_neg, col_pos = st.columns(2)

    with col_neg:
        st.subheader("🚨 Top Customer Pain Points")
        if insights["top_issues"]:
            for item in insights["top_issues"]:
                prod_pills = "".join(
                    f'<span class="prod-pill">📱 {esc(p)}</span>' for p in item["affected_products"]
                )
                quote_html = ""
                if item["evidence_quote"]:
                    q_prefix = f"<strong>{esc(item['quote_product'])}:</strong> " if item["quote_product"] else ""
                    quote_html = f'<div class="quote-neg">{q_prefix}"{esc(item["evidence_quote"])}"</div>'

                st.markdown(
                    f'<div class="insight-card-neg">'
                    f'<div class="ins-header">'
                    f'<span class="ins-title">{esc(item["topic"])}</span>'
                    f'<span class="badge-neg">{item["negative_count"]}/{item["total_count"]} neg ({item["negative_pct"]}%)</span>'
                    f'</div>'
                    f'<div>{prod_pills}</div>'
                    f'{quote_html}'
                    f'</div>',
                    unsafe_allow_html=True,
                )
        else:
            st.info("No negative topics found—or run **4. Topic Analysis** first to group themes.")

    with col_pos:
        st.subheader("🌟 Top Customer Strengths")
        if insights["top_strengths"]:
            for item in insights["top_strengths"]:
                prod_pills = "".join(
                    f'<span class="prod-pill">📱 {esc(p)}</span>' for p in item["top_products"]
                )
                quote_html = ""
                if item["evidence_quote"]:
                    q_prefix = f"<strong>{esc(item['quote_product'])}:</strong> " if item["quote_product"] else ""
                    quote_html = f'<div class="quote-pos">{q_prefix}"{esc(item["evidence_quote"])}"</div>'

                st.markdown(
                    f'<div class="insight-card-pos">'
                    f'<div class="ins-header">'
                    f'<span class="ins-title">{esc(item["topic"])}</span>'
                    f'<span class="badge-pos">{item["positive_count"]}/{item["total_count"]} pos ({item["positive_pct"]}%)</span>'
                    f'</div>'
                    f'<div>{prod_pills}</div>'
                    f'{quote_html}'
                    f'</div>',
                    unsafe_allow_html=True,
                )
        else:
            st.info("Run **4. Topic Analysis** and **3. Sentiment Analysis** to highlight top strengths.")

# ----------------------------------------------------------
# TAB 2: PRODUCT SCORECARD & RISK MATRIX
# ----------------------------------------------------------
with tab_products:
    if not insights["product_highlights"]:
        st.info("Your dataset does not include a `product` column for product-level comparison.")
    else:
        prod_df = pd.DataFrame(insights["product_highlights"])

        melt_prod = prod_df.melt(
            id_vars=["Product"],
            value_vars=["Positive", "Neutral", "Negative"],
            var_name="Sentiment",
            value_name="Reviews",
        )
        fig_prod = px.bar(
            melt_prod,
            x="Product",
            y="Reviews",
            color="Sentiment",
            barmode="group",
            color_discrete_map={
                "Positive": "#10B981",
                "Neutral": "#94A3B8",
                "Negative": "#EF4444",
            },
            title="Sentiment Comparison Across Products",
        )
        fig_prod.update_layout(height=360)
        st.plotly_chart(fig_prod, width="stretch")

        st.subheader("Product-Level Scorecard")
        st.dataframe(
            prod_df,
            column_config={
                "Positive Rate %": st.column_config.ProgressColumn(
                    "Positive Rate %",
                    format="%.1f%%",
                    min_value=0,
                    max_value=100,
                ),
                "Avg Rating": st.column_config.NumberColumn("Avg Rating", format="%.2f ⭐"),
            },
            width="stretch",
            hide_index=True,
        )

# ----------------------------------------------------------
# TAB 3: SAVE TO MYSQL & EXPORT EXECUTIVE REPORT
# ----------------------------------------------------------
with tab_save:
    if stats["pending_review"] > 0:
        st.warning(
            f"⚠️ **{stats['pending_review']} flagged review(s)** are still pending verification in **6. Manual Review**. "
            "You can verify them first so your human corrections are saved into MySQL."
        )
        st.page_link("pages/6_Manual_Review.py", label="🧑‍⚖️ Go to 6. Manual Review Queue →")

    st.subheader("⬇️ Export Executive Report")
    report_md = build_markdown_report(dataset_name, insights)
    st.download_button(
        label="📄 Download Executive Insights Report (.md)",
        data=report_md.encode("utf-8"),
        file_name=f"executive_insights_{dataset_name.replace('.csv', '').replace(' ', '_')}.md",
        mime="text/markdown",
        width="stretch",
    )

    st.divider()
    st.subheader("🗄️ Save Analyzed Dataset to MySQL (`customer_review_db`)")

    if not is_csv_session:
        st.info("You are viewing live MySQL data (already persisted in `customer_review_db`). Switch to **Current CSV Session** to save a new CSV run.")
    else:
        st.caption(
            "Persists this dataset run (`datasets` table) and all analyzed & manually verified rows (`analyzed_reviews` table) into MySQL."
        )

        col_db1, col_db2 = st.columns(2)
        with col_db1:
            if st.button("🔌 Test MySQL Connection", width="stretch"):
                ok, msg = test_connection()
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)

        with col_db2:
            if st.button("💾 Save Analysis to MySQL", type="primary", width="stretch"):
                try:
                    dataset_id = save_analysis_to_db(dataset_name, analyzed_df)
                    st.session_state["saved_dataset_id"] = dataset_id
                    st.success(
                        f"Saved **{len(analyzed_df)}** rows to MySQL successfully! (Dataset ID: `{dataset_id}`)"
                    )
                except Exception as e:
                    st.error(f"Failed to save to MySQL: {e}")