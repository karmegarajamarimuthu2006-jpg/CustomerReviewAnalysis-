import html
import re

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Customer Evidence Explorer", page_icon="🔍", layout="wide")

# ==========================================================
# CUSTOM CLEAN STYLING
# ==========================================================
st.markdown(
    """
<style>
.ev-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-left: 5px solid #94A3B8;
    border-radius: 12px;
    padding: 1rem 1.2rem;
    margin-bottom: 0.75rem;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
}
.ev-card-pos { border-left-color: #10B981; }
.ev-card-neg { border-left-color: #EF4444; }
.ev-card-neu { border-left-color: #94A3B8; }
.ev-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    align-items: center;
    margin-bottom: 0.5rem;
}
.ev-pill {
    display: inline-block;
    padding: 0.16rem 0.6rem;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 600;
}
.pill-phone { background: #EEF2FF; color: #3730A3; border: 1px solid #C7D2FE; }
.pill-pos { background: #DCFCE7; color: #166534; }
.pill-neg { background: #FEE2E2; color: #991B1B; }
.pill-neu { background: #F1F5F9; color: #475569; }
.pill-topic { background: #F3E8FF; color: #6B21A8; }
.pill-flag { background: #FEF3C7; color: #92400E; border: 1px solid #FDE68A; }
.pill-rat { background: #FFFBEB; color: #B45309; border: 1px solid #FDE68A; }
.ev-text {
    font-size: 0.94rem;
    color: #0F172A;
    line-height: 1.55;
    margin: 0.2rem 0 0 0;
}
.ev-mark {
    background: #FEF08A;
    color: #0F172A;
    padding: 0 3px;
    border-radius: 3px;
    font-weight: 600;
}
.sent-split-bar {
    display: flex;
    height: 9px;
    border-radius: 999px;
    overflow: hidden;
    background: #E2E8F0;
    margin: 0.3rem 0 0.8rem 0;
}
</style>
""",
    unsafe_allow_html=True,
)


def esc(val) -> str:
    return html.escape(str(val)) if val is not None and pd.notna(val) else ""


def highlight_keyword(text: str, kw: str) -> str:
    safe_text = esc(text)
    if not kw.strip():
        return safe_text
    pattern = re.compile(re.escape(kw.strip()), re.IGNORECASE)
    return pattern.sub(lambda m: f'<span class="ev-mark">{m.group(0)}</span>', safe_text)


st.title("🔍 5. Customer Evidence Explorer")
st.caption(
    "Search, filter, highlight, and pin real customer quotes to back up your charts and reports."
)

df = st.session_state.get("analyzed_df", st.session_state.get("processed_df"))
if df is None:
    st.warning("No dataset loaded yet. Please go to **1. Upload Dataset** first.")
    st.stop()

valid_df = df[df["is_valid_for_analysis"] == True].copy()
if valid_df.empty:
    st.info("No valid reviews available to explore.")
    st.stop()

if "pinned_evidence_ids" not in st.session_state:
    st.session_state["pinned_evidence_ids"] = set()

has_product = "product" in valid_df.columns and valid_df["product"].notna().any()
has_sentiment = "sentiment_label" in valid_df.columns and valid_df["sentiment_label"].notna().any()
has_topic = "topic_label" in valid_df.columns and valid_df["topic_label"].notna().any()
has_rating = "rating" in valid_df.columns and pd.to_numeric(valid_df["rating"], errors="coerce").notna().any()
has_conf = "sentiment_confidence" in valid_df.columns and valid_df["sentiment_confidence"].notna().any()
has_flags = "needs_manual_review" in valid_df.columns
has_date = "review_date" in valid_df.columns and pd.to_datetime(valid_df["review_date"], errors="coerce").notna().any()

all_products = sorted(valid_df["product"].dropna().unique().tolist()) if has_product else []
all_sentiments = sorted(valid_df["sentiment_label"].dropna().unique().tolist()) if has_sentiment else []
all_topics = sorted(valid_df["topic_label"].dropna().unique().tolist()) if has_topic else []

# ==========================================================
# 1. QUICK PRESET BUTTONS (ZERO-TYPING SHORTCUTS)
# ==========================================================
st.markdown("#### ⚡ Quick Filter Presets")
p1, p2, p3, p4 = st.columns(4)

with p1:
    if st.button("🔥 Critical Complaints (Neg + 1–2★)", width="stretch"):
        st.session_state["ev_sent"] = ["negative"] if "negative" in all_sentiments else all_sentiments
        st.session_state["ev_rating"] = (1.0, 2.5)
        st.session_state["ev_flagged_only"] = False
        st.rerun()

with p2:
    if st.button("⭐ Best Praise (Pos + 4–5★)", width="stretch"):
        st.session_state["ev_sent"] = ["positive"] if "positive" in all_sentiments else all_sentiments
        st.session_state["ev_rating"] = (4.0, 5.0)
        st.session_state["ev_flagged_only"] = False
        st.rerun()

with p3:
    if st.button("⚠️ Flagged / Mismatches Only", width="stretch"):
        st.session_state["ev_sent"] = all_sentiments
        st.session_state["ev_rating"] = (1.0, 5.0)
        st.session_state["ev_flagged_only"] = True
        st.rerun()

with p4:
    if st.button("🔄 Reset All Filters", width="stretch"):
        st.session_state["ev_prod"] = all_products
        st.session_state["ev_sent"] = all_sentiments
        st.session_state["ev_topic"] = all_topics
        st.session_state["ev_kw"] = ""
        st.session_state["ev_rating"] = (1.0, 5.0)
        st.session_state["ev_flagged_only"] = False
        st.rerun()

# ==========================================================
# 2. EXPANDED FILTER CARD
# ==========================================================
with st.container(border=True):
    f1, f2, f3, f4 = st.columns(4)
    with f1:
        selected_products = st.multiselect(
            "📱 Phone / Product",
            options=all_products,
            default=st.session_state.get("ev_prod", all_products),
            key="ev_prod",
            disabled=not has_product,
        )
    with f2:
        selected_sentiments = st.multiselect(
            "🎭 Sentiment",
            options=all_sentiments,
            default=st.session_state.get("ev_sent", all_sentiments),
            key="ev_sent",
            disabled=not has_sentiment,
        )
    with f3:
        selected_topics = st.multiselect(
            "🧩 Topic",
            options=all_topics,
            default=st.session_state.get("ev_topic", all_topics),
            key="ev_topic",
            disabled=not has_topic,
        )
    with f4:
        keyword = st.text_input(
            "🔎 Keyword Search (highlights matches)",
            placeholder="e.g., battery, camera, heats, 5G",
            key="ev_kw",
        )

    s1, s2, s3 = st.columns([1.4, 1.4, 1.2])
    with s1:
        rating_range = st.slider(
            "⭐ Star Rating Range",
            min_value=1.0,
            max_value=5.0,
            value=st.session_state.get("ev_rating", (1.0, 5.0)),
            step=0.5,
            key="ev_rating",
            disabled=not has_rating,
        )
    with s2:
        sort_options = ["Default Order"]
        if has_rating:
            sort_options += ["Lowest Rating First", "Highest Rating First"]
        if has_conf:
            sort_options += ["Highest AI Confidence", "Lowest AI Confidence"]
        if has_date:
            sort_options += ["Newest First"]
        sort_by = st.selectbox("↕️ Sort Reviews By", options=sort_options)
    with s3:
        st.write("")
        st.write("")
        flagged_only = st.checkbox(
            "⚠️ Only Flagged / Mismatched",
            value=st.session_state.get("ev_flagged_only", False),
            key="ev_flagged_only",
            disabled=not has_flags,
        )

# ==========================================================
# 3. APPLY FILTERS & SORTING
# ==========================================================
filtered = valid_df.copy()

if has_product and selected_products:
    filtered = filtered[filtered["product"].isin(selected_products)]
elif has_product and not selected_products:
    filtered = filtered.iloc[0:0]

if has_sentiment and selected_sentiments:
    filtered = filtered[filtered["sentiment_label"].isin(selected_sentiments)]
elif has_sentiment and not selected_sentiments:
    filtered = filtered.iloc[0:0]

if has_topic and selected_topics:
    filtered = filtered[filtered["topic_label"].isin(selected_topics)]
elif has_topic and not selected_topics:
    filtered = filtered.iloc[0:0]

if has_rating:
    num_rat = pd.to_numeric(filtered["rating"], errors="coerce")
    filtered = filtered[
        num_rat.isna() | ((num_rat >= rating_range[0]) & (num_rat <= rating_range[1]))
    ]

if has_flags and flagged_only:
    filtered = filtered[filtered["needs_manual_review"] == True]

if keyword.strip():
    filtered = filtered[
        filtered["review_text"].astype(str).str.contains(keyword.strip(), case=False, na=False)
    ]

# Apply sorting
if sort_by == "Lowest Rating First" and has_rating:
    filtered = filtered.sort_values("rating", ascending=True, na_position="last")
elif sort_by == "Highest Rating First" and has_rating:
    filtered = filtered.sort_values("rating", ascending=False, na_position="last")
elif sort_by == "Highest AI Confidence" and has_conf:
    filtered = filtered.sort_values("sentiment_confidence", ascending=False, na_position="last")
elif sort_by == "Lowest AI Confidence" and has_conf:
    filtered = filtered.sort_values("sentiment_confidence", ascending=True, na_position="last")
elif sort_by == "Newest First" and has_date:
    filtered["_dt"] = pd.to_datetime(filtered["review_date"], errors="coerce")
    filtered = filtered.sort_values("_dt", ascending=False, na_position="last").drop(columns=["_dt"])

# ==========================================================
# 4. LIVE 4-CARD KPI STRIP + SENTIMENT SPLIT BAR
# ==========================================================
total_match = len(filtered)
pos_cnt = int((filtered["sentiment_label"] == "positive").sum()) if has_sentiment else 0
neu_cnt = int((filtered["sentiment_label"] == "neutral").sum()) if has_sentiment else 0
neg_cnt = int((filtered["sentiment_label"] == "negative").sum()) if has_sentiment else 0
pos_pct = round((pos_cnt / total_match) * 100, 1) if total_match else 0.0
neg_pct = round((neg_cnt / total_match) * 100, 1) if total_match else 0.0
neu_pct = round((neu_cnt / total_match) * 100, 1) if total_match else 0.0
avg_rat = (
    pd.to_numeric(filtered["rating"], errors="coerce").mean()
    if has_rating and total_match
    else None
)
flag_cnt = int(filtered["needs_manual_review"].sum()) if has_flags else 0

k1, k2, k3, k4 = st.columns(4)
with k1:
    with st.container(border=True):
        st.metric("Matching Reviews", total_match)
with k2:
    with st.container(border=True):
        st.metric("Positive / Negative", f"{pos_pct}% / {neg_pct}%" if has_sentiment else "N/A")
with k3:
    with st.container(border=True):
        st.metric("Avg Star Rating", f"{avg_rat:.2f} / 5" if avg_rat is not None and pd.notna(avg_rat) else "N/A")
with k4:
    with st.container(border=True):
        st.metric("Flagged / Mismatches", flag_cnt)

if has_sentiment and total_match > 0:
    st.markdown(
        f'<div class="sent-split-bar">'
        f'<div style="width:{pos_pct}%;background:#10B981;" title="Positive {pos_pct}%"></div>'
        f'<div style="width:{neu_pct}%;background:#94A3B8;" title="Neutral {neu_pct}%"></div>'
        f'<div style="width:{neg_pct}%;background:#EF4444;" title="Negative {neg_pct}%"></div>'
        f"</div>",
        unsafe_allow_html=True,
    )

# ==========================================================
# 5. MAIN TABS: EVIDENCE EXPLORER vs PINNED QUOTES
# ==========================================================
pinned_count = len(st.session_state["pinned_evidence_ids"])
tab_explore, tab_pinned = st.tabs(
    [f"🔍 Evidence Explorer ({total_match})", f"📌 Pinned Quotes for Report ({pinned_count})"]
)

display_cols = [
    c
    for c in [
        "internal_id",
        "product",
        "review_date",
        "rating",
        "review_text",
        "sentiment_label",
        "sentiment_confidence",
        "topic_label",
        "needs_manual_review",
    ]
    if c in filtered.columns
]

# ----------------------------------------------------------
# TAB 1: CARD VIEW / TABLE VIEW + CSV EXPORT
# ----------------------------------------------------------
with tab_explore:
    v_col1, v_col2 = st.columns([3, 1])
    with v_col1:
        view_style = st.radio(
            "Display Mode",
            options=["🃏 Card View", "📋 Table View"],
            horizontal=True,
            label_visibility="collapsed",
        )
    with v_col2:
        st.download_button(
            label="⬇️ Export Filtered CSV",
            data=filtered[display_cols].to_csv(index=False).encode("utf-8"),
            file_name="filtered_customer_evidence.csv",
            mime="text/csv",
            width="stretch",
            disabled=filtered.empty,
        )

    if filtered.empty:
        st.info("No reviews match your current filters. Click **🔄 Reset All Filters** above.")
    elif view_style == "📋 Table View":
        st.dataframe(filtered[display_cols], width="stretch", hide_index=True)
    else:
        for idx, row in filtered.iterrows():
            rid = row.get("internal_id", idx)
            sent = str(row.get("sentiment_label", "neutral")).lower() if has_sentiment else "neutral"
            card_cls = "ev-card-pos" if sent == "positive" else ("ev-card-neg" if sent == "negative" else "ev-card-neu")
            sent_pill_cls = "pill-pos" if sent == "positive" else ("pill-neg" if sent == "negative" else "pill-neu")

            pills = []
            if has_product and pd.notna(row.get("product")):
                pills.append(f'<span class="ev-pill pill-phone">📱 {esc(row["product"])}</span>')
            if has_sentiment and pd.notna(row.get("sentiment_label")):
                conf_txt = f" ({float(row['sentiment_confidence'])*100:.0f}%)" if has_conf and pd.notna(row.get("sentiment_confidence")) else ""
                pills.append(f'<span class="ev-pill {sent_pill_cls}">{esc(sent.title())}{conf_txt}</span>')
            if has_rating and pd.notna(row.get("rating")):
                pills.append(f'<span class="ev-pill pill-rat">⭐ {esc(row["rating"])}</span>')
            if has_topic and pd.notna(row.get("topic_label")) and row["topic_label"] != "Unassigned":
                pills.append(f'<span class="ev-pill pill-topic">🧩 {esc(row["topic_label"])}</span>')
            if has_flags and row.get("needs_manual_review") == True:
                pills.append('<span class="ev-pill pill-flag">⚠️ Flagged</span>')

            highlighted_text = highlight_keyword(str(row["review_text"]), keyword)

            c_card, c_pin = st.columns([6, 1])
            with c_card:
                st.markdown(
                    f'<div class="ev-card {card_cls}">'
                    f'<div class="ev-meta">{"".join(pills)}</div>'
                    f'<p class="ev-text">"{highlighted_text}"</p>'
                    f"</div>",
                    unsafe_allow_html=True,
                )
            with c_pin:
                st.write("")
                is_pinned = rid in st.session_state["pinned_evidence_ids"]
                checked = st.checkbox("📌 Pin", value=is_pinned, key=f"pin_chk_{rid}")
                if checked and not is_pinned:
                    st.session_state["pinned_evidence_ids"].add(rid)
                    st.rerun()
                elif not checked and is_pinned:
                    st.session_state["pinned_evidence_ids"].discard(rid)
                    st.rerun()

# ----------------------------------------------------------
# TAB 2: PINNED QUOTES FOR REPORTS & PRESENTATIONS
# ----------------------------------------------------------
with tab_pinned:
    pinned_ids = st.session_state["pinned_evidence_ids"]
    if not pinned_ids:
        st.info("No quotes pinned yet. Check **📌 Pin** next to any review card in the Explorer tab to collect your strongest customer quotes here.")
    else:
        pinned_df = valid_df[valid_df["internal_id"].isin(pinned_ids)] if "internal_id" in valid_df.columns else valid_df.loc[valid_df.index.isin(pinned_ids)]

        md_lines = ["# Pinned Customer Evidence Quotes\n"]
        for _, r in pinned_df.iterrows():
            prod = r.get("product", "Product") if has_product else "Customer"
            sent = r.get("sentiment_label", "") if has_sentiment else ""
            rat = f" | ⭐ {r['rating']}" if has_rating and pd.notna(r.get("rating")) else ""
            md_lines.append(f"- **{prod}** ({sent}{rat}): \"{r['review_text']}\"")
            st.markdown(f"> **📱 {prod}** ({sent}{rat})  \n> *\"{r['review_text']}\"*")

        st.divider()
        b1, b2 = st.columns(2)
        with b1:
            st.download_button(
                "⬇️ Download Pinned Quotes (Markdown / Text)",
                data="\n".join(md_lines).encode("utf-8"),
                file_name="pinned_customer_quotes.md",
                mime="text/markdown",
                width="stretch",
                type="primary",
            )
        with b2:
            if st.button("🗑️ Clear All Pinned Quotes", width="stretch"):
                st.session_state["pinned_evidence_ids"] = set()
                st.rerun()