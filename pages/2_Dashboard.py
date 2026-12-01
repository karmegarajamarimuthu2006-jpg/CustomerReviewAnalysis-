import html

import pandas as pd
import plotly.express as px
import streamlit as st
from database.db_operations import (
    load_all_reviews_unified,
    load_mobile_reviews,
    load_review_aspects,
)

st.set_page_config(
    page_title="Review & Phone Comparison Dashboard",
    page_icon="⚖️",
    layout="wide",
)

SECTION_ICONS = {
    "Camera": "📸",
    "Battery & Cooling": "🔋",
    "Display": "🖥️",
    "Processor & Gaming": "⚙️",
    "Hardware & Charging": "⚡",
    "OS & Updates": "📲",
    "IP Rating & Build": "💧",
    "Storage & Price Value": "💾",
    "5G & Network": "📡",
    "General / Overall": "💬",
}

# ==========================================================
# CUSTOM CLEAN STYLING
# ==========================================================
st.markdown(
    """
<style>
.cmp-card-csv {
    background: #FFFFFF;
    border: 1px solid #C7D2FE;
    border-top: 5px solid #4F46E5;
    border-radius: 14px;
    padding: 1.15rem 1.35rem;
    box-shadow: 0 3px 10px rgba(79, 70, 229, 0.06);
}
.cmp-card-mob {
    background: #FFFFFF;
    border: 1px solid #A7F3D0;
    border-top: 5px solid #10B981;
    border-radius: 14px;
    padding: 1.15rem 1.35rem;
    box-shadow: 0 3px 10px rgba(16, 185, 129, 0.06);
}
.cmp-badge-csv {
    display: inline-block;
    background: #EEF2FF;
    color: #3730A3;
    padding: 0.18rem 0.65rem;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 700;
    margin-bottom: 0.4rem;
}
.cmp-badge-mob {
    display: inline-block;
    background: #DCFCE7;
    color: #166534;
    padding: 0.18rem 0.65rem;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 700;
    margin-bottom: 0.4rem;
}
.cmp-big {
    font-size: 1.7rem;
    font-weight: 800;
    color: #0F172A;
    margin: 0.2rem 0;
}
.cmp-sub {
    font-size: 0.85rem;
    color: #475569;
    line-height: 1.5;
}
.split-bar {
    display: flex;
    height: 9px;
    border-radius: 999px;
    overflow: hidden;
    background: #E2E8F0;
    margin: 0.6rem 0 0.4rem 0;
}
.rev-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-left: 5px solid #4F46E5;
    border-radius: 12px;
    padding: 1rem 1.2rem;
    margin-bottom: 0.85rem;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
}
.rev-card-pos { border-left-color: #10B981; }
.rev-card-neg { border-left-color: #EF4444; }
.rev-card-neu { border-left-color: #94A3B8; }
.pill-pos {
    display: inline-block;
    background: #DCFCE7;
    color: #166534;
    padding: 0.15rem 0.55rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 700;
}
.pill-neg {
    display: inline-block;
    background: #FEE2E2;
    color: #991B1B;
    padding: 0.15rem 0.55rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 700;
}
.pill-neu {
    display: inline-block;
    background: #F1F5F9;
    color: #475569;
    padding: 0.15rem 0.55rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 700;
}
.spec-pill {
    display: inline-block;
    background: #EEF2FF;
    color: #3730A3;
    border: 1px solid #C7D2FE;
    padding: 0.12rem 0.5rem;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 600;
    margin-right: 0.25rem;
}
</style>
""",
    unsafe_allow_html=True,
)


def esc(val) -> str:
    return html.escape(str(val)) if val is not None and pd.notna(val) else ""


def summarize_source(df_sub: pd.DataFrame) -> dict:
    total = len(df_sub)
    if total == 0:
        return {
            "total": 0,
            "phones": 0,
            "pos": 0,
            "neu": 0,
            "neg": 0,
            "pos_pct": 0.0,
            "neu_pct": 0.0,
            "neg_pct": 0.0,
            "avg_rating": None,
            "avg_conf": None,
        }
    pos = int((df_sub["sentiment"] == "positive").sum())
    neu = int((df_sub["sentiment"] == "neutral").sum())
    neg = int((df_sub["sentiment"] == "negative").sum())
    rat_series = pd.to_numeric(df_sub["rating"], errors="coerce")
    conf_series = pd.to_numeric(df_sub["confidence"], errors="coerce")

    return {
        "total": total,
        "phones": int(df_sub["product"].nunique()),
        "pos": pos,
        "neu": neu,
        "neg": neg,
        "pos_pct": round((pos / total) * 100, 1),
        "neu_pct": round((neu / total) * 100, 1),
        "neg_pct": round((neg / total) * 100, 1),
        "avg_rating": round(float(rat_series.mean()), 2) if rat_series.notna().any() else None,
        "avg_conf": round(float(conf_series.mean()) * 100, 1) if conf_series.notna().any() else None,
    }


# ==========================================================
# HEADER & LIVE REFRESH
# ==========================================================
h1, h2 = st.columns([4.5, 1])
with h1:
    st.title("⚖️ Review & Phone Comparison Dashboard")
    st.caption(
        "Compare Bulk CSV vs. Mobile Submit reviews, inspect every individual phone review with all extracted fields, and compare two phones across shared categories."
    )
with h2:
    st.write("")
    if st.button("🔄 Refresh Data", type="primary", width="stretch"):
        st.rerun()

# ==========================================================
# LOAD DATA FROM MYSQL + OPTIONAL CURRENT SESSION CSV
# ==========================================================
try:
    db_all_df = load_all_reviews_unified()
    mobile_df = load_mobile_reviews()
    aspects_df = load_review_aspects()
except Exception as e:
    st.error(f"Could not connect to MySQL: {e}")
    st.stop()

frames = []
if not db_all_df.empty:
    db_copy = db_all_df.copy()
    db_copy["channel"] = db_copy["source"].apply(
        lambda s: "Mobile Submit Reviews" if str(s).startswith("Mobile") else "Bulk CSV Datasets"
    )
    frames.append(db_copy)

session_df = st.session_state.get("analyzed_df", st.session_state.get("processed_df"))
valid_sess = pd.DataFrame()
if session_df is not None and not session_df.empty:
    valid_sess = session_df[session_df["is_valid_for_analysis"] == True].copy()
    if not valid_sess.empty:
        ds_name = st.session_state.get("dataset_name", "sample_reviews.csv")
        include_sess = st.toggle(
            f"Include active session CSV (`{ds_name}` — {len(valid_sess)} valid rows)",
            value=True,
        )
        if include_sess:
            sess_rows = pd.DataFrame(
                {
                    "record_id": "SESS-" + valid_sess["internal_id"].astype(str),
                    "source": f"Session CSV: {ds_name}",
                    "channel": "Bulk CSV Datasets",
                    "product": valid_sess["product"].fillna("Unknown")
                    if "product" in valid_sess.columns
                    else "Unknown",
                    "variant": "Standard",
                    "price_range": "N/A",
                    "rating": valid_sess["rating"] if "rating" in valid_sess.columns else None,
                    "review_text": valid_sess["review_text"],
                    "sentiment": valid_sess["sentiment_label"].fillna("unknown").str.lower()
                    if "sentiment_label" in valid_sess.columns
                    else "unknown",
                    "confidence": valid_sess["sentiment_confidence"]
                    if "sentiment_confidence" in valid_sess.columns
                    else None,
                    "review_time": pd.to_datetime(valid_sess["review_date"], errors="coerce")
                    if "review_date" in valid_sess.columns
                    else pd.NaT,
                }
            )
            frames.append(sess_rows)

if not frames:
    st.warning(
        "No reviews found yet. Upload `sample_reviews.csv` on **1. Upload Dataset** or submit mobile reviews on **8. Submit Mobile Review**."
    )
    c_a, c_b = st.columns(2)
    with c_a:
        st.page_link("pages/1_Upload_Dataset.py", label="📂 Go to 1. Upload Dataset (CSV) →")
    with c_b:
        st.page_link("pages/8_Submit_Mobile_Review.py", label="✍️ Go to 8. Submit Mobile Review →")
    st.stop()

combined_df = pd.concat(frames, ignore_index=True)
combined_df["product"] = combined_df["product"].fillna("Unknown").astype(str).str.strip()
combined_df["sentiment"] = combined_df["sentiment"].fillna("unknown").astype(str).str.lower()

csv_df = combined_df[combined_df["channel"] == "Bulk CSV Datasets"]
mob_df = combined_df[combined_df["channel"] == "Mobile Submit Reviews"]

csv_stats = summarize_source(csv_df)
mob_stats = summarize_source(mob_df)

# ==========================================================
# TOP 4-CARD KPI STRIP
# ==========================================================
pos_gap = round(mob_stats["pos_pct"] - csv_stats["pos_pct"], 1)

k1, k2, k3, k4 = st.columns(4)
with k1:
    with st.container(border=True):
        st.metric("Total Combined Reviews", len(combined_df))
with k2:
    with st.container(border=True):
        st.metric("Bulk CSV Reviews", csv_stats["total"], delta=f"{csv_stats['pos_pct']}% Positive")
with k3:
    with st.container(border=True):
        st.metric("Mobile Submit Reviews", mob_stats["total"], delta=f"{mob_stats['pos_pct']}% Positive")
with k4:
    with st.container(border=True):
        st.metric(
            "Positive Rate Gap (Mobile vs CSV)",
            f"{pos_gap:+.1f}%",
        )

st.write("")

# ==========================================================
# 4 ORGANIZED TABS
# ==========================================================
tab_indiv, tab_shared_cmp, tab_source_cmp, tab_master = st.tabs(
    [
        "📱 Individual Phone Reviews & All Fields",
        "🆚 Phone-by-Phone Shared Field Comparison",
        "⚖️ CSV vs. Mobile Source Comparison",
        "🗂️ Combined Master Table & Export",
    ]
)

# ----------------------------------------------------------
# TAB 1: INDIVIDUAL PHONE REVIEWS & ALL RECEIVED FIELDS
# ----------------------------------------------------------
with tab_indiv:
    st.subheader("📱 Individual Phone Review & All Extracted Fields")
    st.caption(
        "Select a phone to inspect every individual review it received along with all fields/sections detected by the AI (Camera, Battery, Display, Gaming, Charging, 5G, OS, IP Rating, Price) and their Positive/Negative sentiment."
    )

    all_phones_list = sorted(combined_df["product"].dropna().unique().tolist())
    sel_col1, sel_col2 = st.columns([2, 1.5])
    with sel_col1:
        chosen_phone = st.selectbox("Select Phone Model:", options=all_phones_list, key="indiv_phone_sel")
    with sel_col2:
        sent_filter = st.radio(
            "Filter Reviews by Sentiment:",
            options=["All", "Positive", "Negative", "Neutral"],
            horizontal=True,
            key="indiv_sent_filter",
        )

    phone_all_revs = combined_df[combined_df["product"] == chosen_phone].copy()
    if sent_filter != "All":
        phone_all_revs = phone_all_revs[phone_all_revs["sentiment"] == sent_filter.lower()]

    phone_aspects = (
        aspects_df[aspects_df["phone_model"] == chosen_phone].copy()
        if not aspects_df.empty
        else pd.DataFrame()
    )

    # Summary of all fields received by this phone
    if not phone_aspects.empty:
        st.markdown(f"#### 🧩 Summary of All Fields Received for **{chosen_phone}**")
        field_rows = []
        for cat, grp in phone_aspects.groupby("aspect_category"):
            tot_m = len(grp)
            p_m = int((grp["sentiment_label"] == "positive").sum())
            n_m = int((grp["sentiment_label"] == "negative").sum())
            neu_m = int((grp["sentiment_label"] == "neutral").sum())
            specs_list = [
                s.strip()
                for val in grp["detected_specs"].dropna().astype(str)
                for s in val.split(",")
                if s.strip()
            ]
            field_rows.append(
                {
                    "Field / Section": f"{SECTION_ICONS.get(cat, '📌')} {cat}",
                    "Total Mentions": tot_m,
                    "Positive": p_m,
                    "Negative": n_m,
                    "Neutral": neu_m,
                    "Positive Rating %": round((p_m / tot_m) * 100, 1),
                    "Negative Rating %": round((n_m / tot_m) * 100, 1),
                    "Detected Specs": ", ".join(dict.fromkeys(specs_list)) or "—",
                }
            )
        st.dataframe(
            pd.DataFrame(field_rows).sort_values("Total Mentions", ascending=False),
            column_config={
                "Positive Rating %": st.column_config.ProgressColumn(
                    "Positive Rating %", format="%.1f%%", min_value=0, max_value=100
                ),
                "Negative Rating %": st.column_config.ProgressColumn(
                    "Negative Rating %", format="%.1f%%", min_value=0, max_value=100
                ),
            },
            width="stretch",
            hide_index=True,
        )

    st.divider()
    st.markdown(f"#### 📝 Individual Reviews for **{chosen_phone}** ({len(phone_all_revs)} reviews)")

    if phone_all_revs.empty:
        st.info("No reviews match the selected filter for this phone.")
    else:
        for _, rev in phone_all_revs.iterrows():
            rec_id = str(rev["record_id"])
            sent_val = str(rev["sentiment"]).lower()
            card_cls = "rev-card"
            pill_cls = "pill-neu"
            if sent_val == "positive":
                card_cls += " rev-card-pos"
                pill_cls = "pill-pos"
            elif sent_val == "negative":
                card_cls += " rev-card-neg"
                pill_cls = "pill-neg"

            rat_str = f"⭐ {rev['rating']}/5" if pd.notna(rev.get("rating")) else "No Star Rating"
            conf_str = (
                f" • AI Conf: {float(rev['confidence']) * 100:.0f}%"
                if pd.notna(rev.get("confidence"))
                else ""
            )
            var_str = f" • Variant: {rev['variant']}" if pd.notna(rev.get("variant")) and str(rev["variant"]) != "Standard" else ""
            price_str = f" • Price: {rev['price_range']}" if pd.notna(rev.get("price_range")) and str(rev["price_range"]) != "N/A" else ""

            st.markdown(
                f'<div class="{card_cls}">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.4rem;">'
                f'<span style="font-size:0.82rem;font-weight:700;color:#475569;">'
                f'{esc(rec_id)} • {esc(rev["source"])}{esc(var_str)}{esc(price_str)} • {esc(rat_str)}{esc(conf_str)}</span>'
                f'<span class="{pill_cls}">{esc(sent_val.upper())}</span>'
                f"</div>"
                f'<div style="font-size:0.95rem;color:#0F172A;line-height:1.5;">"{esc(rev["review_text"])}"</div>'
                f"</div>",
                unsafe_allow_html=True,
            )

            # If this review came from Mobile Submit (MOB-<id>), show all its extracted fields
            if rec_id.startswith("MOB-") and not phone_aspects.empty and "review_id" in phone_aspects.columns:
                try:
                    raw_rid = int(rec_id.replace("MOB-", ""))
                    rev_fields = phone_aspects[phone_aspects["review_id"] == raw_rid]
                    if not rev_fields.empty:
                        with st.expander(
                            f"🔎 View All {len(rev_fields)} Auto-Detected Fields for Review {rec_id}",
                            expanded=True,
                        ):
                            disp_fields = rev_fields[
                                [
                                    "aspect_category",
                                    "sentiment_label",
                                    "sentiment_confidence",
                                    "detected_specs",
                                    "extracted_clause",
                                ]
                            ].copy()
                            disp_fields.columns = [
                                "Field / Category",
                                "Sentiment",
                                "Confidence",
                                "Extracted Specs",
                                "Matched Comment",
                            ]
                            st.dataframe(disp_fields, width="stretch", hide_index=True)
                except ValueError:
                    pass

            # If this review came from active Session CSV (SESS-<id>), show its Topic & Flag details
            if rec_id.startswith("SESS-") and not valid_sess.empty:
                try:
                    sess_id = int(rec_id.replace("SESS-", ""))
                    s_match = valid_sess[valid_sess["internal_id"] == sess_id]
                    if not s_match.empty:
                        s_row = s_match.iloc[0]
                        topic_txt = s_row.get("topic_label", "Not clustered yet")
                        flag_txt = s_row.get("review_flag_reason", "Normal")
                        st.caption(f"🧩 **Topic Cluster:** `{topic_txt}` &nbsp;|&nbsp; 🏷️ **Audit Status:** `{flag_txt}`")
                except ValueError:
                    pass

# ----------------------------------------------------------
# TAB 2: PHONE-BY-PHONE SHARED FIELD COMPARISON
# ----------------------------------------------------------
with tab_shared_cmp:
    st.subheader("🆚 Phone-by-Phone Comparison (All Phones + Shared Fields)")
    st.caption(
        "Pick any two phones from your CSV uploads or Mobile Reviews. Compares **overall sentiment & star ratings** for every phone, plus **shared smartphone fields** (Camera, Battery, Display, etc.) when aspect data is available."
    )

    compare_phones_list = sorted(
        set(all_phones_list).union(
            set(aspects_df["phone_model"].dropna().unique().tolist()) if not aspects_df.empty else set()
        )
    )

    if len(compare_phones_list) >= 2:
        p_col1, p_col2 = st.columns(2)
        with p_col1:
            phone_a = st.selectbox("Select Phone A:", options=compare_phones_list, index=0, key="shared_phone_a")
        with p_col2:
            phone_b = st.selectbox("Select Phone B:", options=compare_phones_list, index=1, key="shared_phone_b")

        if phone_a == phone_b:
            st.warning("Please select two different phones to compare.")
        else:
            # --- Part A: Overall Head-to-Head Comparison (works for ALL phones: CSV + Mobile) ---
            m_a = combined_df[combined_df["product"] == phone_a] if not combined_df.empty else pd.DataFrame()
            m_b = combined_df[combined_df["product"] == phone_b] if not combined_df.empty else pd.DataFrame()

            def _overall_stats(sub_df: pd.DataFrame) -> dict:
                tot = len(sub_df)
                if tot == 0:
                    return {"tot": 0, "pos_pct": 0.0, "neu_pct": 0.0, "neg_pct": 0.0, "avg_rat": None}
                s = sub_df["sentiment"].fillna("unknown").str.lower()
                pos = int((s == "positive").sum())
                neu = int((s == "neutral").sum())
                neg = int((s == "negative").sum())
                avg_r = round(float(sub_df["rating"].dropna().mean()), 2) if sub_df["rating"].notna().any() else None
                return {
                    "tot": tot,
                    "pos_pct": round((pos / tot) * 100, 1),
                    "neu_pct": round((neu / tot) * 100, 1),
                    "neg_pct": round((neg / tot) * 100, 1),
                    "avg_rat": avg_r,
                }

            oa = _overall_stats(m_a)
            ob = _overall_stats(m_b)

            ov_c1, ov_c2, ov_c3 = st.columns(3)
            with ov_c1:
                with st.container(border=True):
                    st.metric(f"📱 {phone_a}", f"{oa['pos_pct']}% Positive", f"{oa['tot']} reviews • Avg {oa['avg_rat'] or 'N/A'} ⭐")
            with ov_c2:
                with st.container(border=True):
                    st.metric(f"📱 {phone_b}", f"{ob['pos_pct']}% Positive", f"{ob['tot']} reviews • Avg {ob['avg_rat'] or 'N/A'} ⭐")
            with ov_c3:
                with st.container(border=True):
                    leader = phone_a if oa["pos_pct"] > ob["pos_pct"] else (phone_b if ob["pos_pct"] > oa["pos_pct"] else "Tie")
                    diff = round(abs(oa["pos_pct"] - ob["pos_pct"]), 1)
                    st.metric("Overall Positive % Leader", leader, f"+{diff}% margin" if leader != "Tie" else "Equal")

            ov_chart_df = pd.DataFrame(
                [
                    {"Phone": phone_a, "Sentiment": "Positive %", "Value": oa["pos_pct"]},
                    {"Phone": phone_a, "Sentiment": "Neutral %", "Value": oa["neu_pct"]},
                    {"Phone": phone_a, "Sentiment": "Negative %", "Value": oa["neg_pct"]},
                    {"Phone": phone_b, "Sentiment": "Positive %", "Value": ob["pos_pct"]},
                    {"Phone": phone_b, "Sentiment": "Neutral %", "Value": ob["neu_pct"]},
                    {"Phone": phone_b, "Sentiment": "Negative %", "Value": ob["neg_pct"]},
                ]
            )
            fig_ov = px.bar(
                ov_chart_df,
                x="Sentiment",
                y="Value",
                color="Phone",
                barmode="group",
                text="Value",
                title=f"Overall Sentiment Comparison: {phone_a} vs. {phone_b}",
            )
            fig_ov.update_layout(height=320, yaxis_title="Percentage (%)", yaxis_range=[0, 110])
            st.plotly_chart(fig_ov, width="stretch")

            # --- Part B: Shared Smartphone Field Breakdown (if both have review_aspects) ---
            asp_a = aspects_df[aspects_df["phone_model"] == phone_a] if not aspects_df.empty else pd.DataFrame()
            asp_b = aspects_df[aspects_df["phone_model"] == phone_b] if not aspects_df.empty else pd.DataFrame()

            cats_a = set(asp_a["aspect_category"].dropna().unique()) if not asp_a.empty else set()
            cats_b = set(asp_b["aspect_category"].dropna().unique()) if not asp_b.empty else set()
            shared_cats = sorted(cats_a.intersection(cats_b))

            if not shared_cats:
                st.info(
                    f"No shared aspect-level records for both **{phone_a}** and **{phone_b}** in `review_aspects` yet "
                    "(submit/import mobile reviews in **8. Submit Mobile Review** to unlock field-by-field comparison)."
                )
            else:
                st.success(
                    f"Found **{len(shared_cats)} shared field(s)** reviewed for both **{phone_a}** and **{phone_b}**: "
                    f"{', '.join(shared_cats)}"
                )

                shared_rows = []
                chart_rows = []
                wins_a, wins_b = 0, 0

                for cat in shared_cats:
                    sub_a = asp_a[asp_a["aspect_category"] == cat]
                    sub_b = asp_b[asp_b["aspect_category"] == cat]

                    tot_a = len(sub_a)
                    pos_a = round((sub_a["sentiment_label"] == "positive").mean() * 100, 1)
                    neg_a = round((sub_a["sentiment_label"] == "negative").mean() * 100, 1)

                    tot_b = len(sub_b)
                    pos_b = round((sub_b["sentiment_label"] == "positive").mean() * 100, 1)
                    neg_b = round((sub_b["sentiment_label"] == "negative").mean() * 100, 1)

                    net_a = pos_a - neg_a
                    net_b = pos_b - neg_b
                    if net_a > net_b:
                        winner = f"🏆 {phone_a}"
                        wins_a += 1
                    elif net_b > net_a:
                        winner = f"🏆 {phone_b}"
                        wins_b += 1
                    else:
                        winner = "🤝 Tie"

                    shared_rows.append(
                        {
                            "Shared Field": f"{SECTION_ICONS.get(cat, '📌')} {cat}",
                            f"{phone_a} Positive %": pos_a,
                            f"{phone_a} Negative %": neg_a,
                            f"{phone_a} Mentions": tot_a,
                            f"{phone_b} Positive %": pos_b,
                            f"{phone_b} Negative %": neg_b,
                            f"{phone_b} Mentions": tot_b,
                            "Field Winner": winner,
                        }
                    )

                    chart_rows.extend(
                        [
                            {"Field": cat, "Metric": f"{phone_a} (Positive %)", "Rating %": pos_a},
                            {"Field": cat, "Metric": f"{phone_b} (Positive %)", "Rating %": pos_b},
                            {"Field": cat, "Metric": f"{phone_a} (Negative %)", "Rating %": -neg_a},
                            {"Field": cat, "Metric": f"{phone_b} (Negative %)", "Rating %": -neg_b},
                        ]
                    )

                # Duel KPI Summary
                m1, m2, m3 = st.columns(3)
                m1.metric(f"{phone_a} Shared Field Wins", f"{wins_a} / {len(shared_cats)}")
                m2.metric(f"{phone_b} Shared Field Wins", f"{wins_b} / {len(shared_cats)}")
                overall_w = phone_a if wins_a > wins_b else (phone_b if wins_b > wins_a else "Tie")
                m3.metric("Overall Head-to-Head Leader", overall_w)

                shared_df = pd.DataFrame(shared_rows)
                st.dataframe(
                    shared_df,
                    column_config={
                        f"{phone_a} Positive %": st.column_config.ProgressColumn(
                            f"{phone_a} Positive %", format="%.1f%%", min_value=0, max_value=100
                        ),
                        f"{phone_a} Negative %": st.column_config.ProgressColumn(
                            f"{phone_a} Negative %", format="%.1f%%", min_value=0, max_value=100
                        ),
                        f"{phone_b} Positive %": st.column_config.ProgressColumn(
                            f"{phone_b} Positive %", format="%.1f%%", min_value=0, max_value=100
                        ),
                        f"{phone_b} Negative %": st.column_config.ProgressColumn(
                            f"{phone_b} Negative %", format="%.1f%%", min_value=0, max_value=100
                        ),
                    },
                    width="stretch",
                    hide_index=True,
                )

                # Diverging Positive (+%) vs Negative (-%) Bar Chart
                fig_shared = px.bar(
                    pd.DataFrame(chart_rows),
                    x="Field",
                    y="Rating %",
                    color="Metric",
                    barmode="group",
                    color_discrete_map={
                        f"{phone_a} (Positive %)": "#10B981",
                        f"{phone_b} (Positive %)": "#3B82F6",
                        f"{phone_a} (Negative %)": "#EF4444",
                        f"{phone_b} (Negative %)": "#F97316",
                    },
                    title=f"Shared Field Sentiment Rating: {phone_a} vs. {phone_b} (+Positive % above 0, -Negative % below 0)",
                )
                fig_shared.update_layout(height=400, yaxis_range=[-105, 105])
                st.plotly_chart(fig_shared, width="stretch")
    else:
        st.info(
            "Submit or import reviews for at least **2 phones** on **8. Submit Mobile Review** to run shared-field smartphone comparisons."
        )

    # Bonus: Also compare CSV Topic Analysis themes if active session has topic_label
    if (
        not valid_sess.empty
        and "topic_label" in valid_sess.columns
        and "product" in valid_sess.columns
        and "sentiment_label" in valid_sess.columns
    ):
        csv_phones = sorted(valid_sess["product"].dropna().unique().tolist())
        if len(csv_phones) >= 2:
            st.divider()
            st.subheader("🧩 CSV Topic-Analysis Shared Theme Comparison")
            tc1, tc2 = st.columns(2)
            with tc1:
                c_phone_a = st.selectbox("CSV Phone A:", options=csv_phones, index=0, key="csv_t_a")
            with tc2:
                c_phone_b = st.selectbox("CSV Phone B:", options=csv_phones, index=1, key="csv_t_b")

            if c_phone_a != c_phone_b:
                ta_df = valid_sess[valid_sess["product"] == c_phone_a]
                tb_df = valid_sess[valid_sess["product"] == c_phone_b]
                shared_topics = sorted(
                    set(ta_df["topic_label"].dropna()).intersection(set(tb_df["topic_label"].dropna()))
                )
                if not shared_topics:
                    st.info(f"**{c_phone_a}** and **{c_phone_b}** have no overlapping topic clusters in the CSV.")
                else:
                    t_rows = []
                    for top in shared_topics:
                        sa = ta_df[ta_df["topic_label"] == top]
                        sb = tb_df[tb_df["topic_label"] == top]
                        t_rows.append(
                            {
                                "Shared Topic Cluster": top,
                                f"{c_phone_a} Positive %": round((sa["sentiment_label"] == "positive").mean() * 100, 1),
                                f"{c_phone_a} Negative %": round((sa["sentiment_label"] == "negative").mean() * 100, 1),
                                f"{c_phone_b} Positive %": round((sb["sentiment_label"] == "positive").mean() * 100, 1),
                                f"{c_phone_b} Negative %": round((sb["sentiment_label"] == "negative").mean() * 100, 1),
                            }
                        )
                    st.dataframe(pd.DataFrame(t_rows), width="stretch", hide_index=True)

# ----------------------------------------------------------
# TAB 3: CSV DATASET VS MOBILE SUBMIT SOURCE COMPARISON
# ----------------------------------------------------------
with tab_source_cmp:
    c_left, c_right = st.columns(2)

    with c_left:
        rat_txt = f"{csv_stats['avg_rating']} ⭐" if csv_stats["avg_rating"] is not None else "N/A"
        conf_txt = f"{csv_stats['avg_conf']}%" if csv_stats["avg_conf"] is not None else "N/A"
        st.markdown(
            f'<div class="cmp-card-csv">'
            f'<span class="cmp-badge-csv">📂 CHANNEL 1 • BULK CSV DATASETS</span>'
            f'<div class="cmp-big">{csv_stats["total"]} Valid Reviews</div>'
            f'<div class="split-bar">'
            f'<div style="width:{csv_stats["pos_pct"]}%;background:#10B981;"></div>'
            f'<div style="width:{csv_stats["neu_pct"]}%;background:#94A3B8;"></div>'
            f'<div style="width:{csv_stats["neg_pct"]}%;background:#EF4444;"></div>'
            f"</div>"
            f'<div class="cmp-sub">'
            f"✅ <strong>{csv_stats['pos_pct']}%</strong> Positive ({csv_stats['pos']}) &nbsp;•&nbsp; "
            f"⚪ <strong>{csv_stats['neu_pct']}%</strong> Neutral ({csv_stats['neu']}) &nbsp;•&nbsp; "
            f"❌ <strong>{csv_stats['neg_pct']}%</strong> Negative ({csv_stats['neg']})<br>"
            f"📱 Products: <strong>{csv_stats['phones']}</strong> &nbsp;•&nbsp; "
            f"⭐ Avg Rating: <strong>{rat_txt}</strong> &nbsp;•&nbsp; "
            f"🤖 Avg AI Confidence: <strong>{conf_txt}</strong>"
            f"</div></div>",
            unsafe_allow_html=True,
        )

    with c_right:
        rat_txt_m = f"{mob_stats['avg_rating']} ⭐" if mob_stats["avg_rating"] is not None else "N/A"
        conf_txt_m = f"{mob_stats['avg_conf']}%" if mob_stats["avg_conf"] is not None else "N/A"
        st.markdown(
            f'<div class="cmp-card-mob">'
            f'<span class="cmp-badge-mob">📱 CHANNEL 2 • LIVE MOBILE SUBMIT REVIEWS</span>'
            f'<div class="cmp-big">{mob_stats["total"]} Collected Reviews</div>'
            f'<div class="split-bar">'
            f'<div style="width:{mob_stats["pos_pct"]}%;background:#10B981;"></div>'
            f'<div style="width:{mob_stats["neu_pct"]}%;background:#94A3B8;"></div>'
            f'<div style="width:{mob_stats["neg_pct"]}%;background:#EF4444;"></div>'
            f"</div>"
            f'<div class="cmp-sub">'
            f"✅ <strong>{mob_stats['pos_pct']}%</strong> Positive ({mob_stats['pos']}) &nbsp;•&nbsp; "
            f"⚪ <strong>{mob_stats['neu_pct']}%</strong> Neutral ({mob_stats['neu']}) &nbsp;•&nbsp; "
            f"❌ <strong>{mob_stats['neg_pct']}%</strong> Negative ({mob_stats['neg']})<br>"
            f"📱 Phones: <strong>{mob_stats['phones']}</strong> &nbsp;•&nbsp; "
            f"⭐ Avg Rating: <strong>{rat_txt_m}</strong> &nbsp;•&nbsp; "
            f"🤖 Avg AI Confidence: <strong>{conf_txt_m}</strong>"
            f"</div></div>",
            unsafe_allow_html=True,
        )

    st.write("")

    comp_chart_df = pd.DataFrame(
        [
            {"Channel": "Bulk CSV Datasets", "Sentiment": "Positive", "Percentage": csv_stats["pos_pct"]},
            {"Channel": "Bulk CSV Datasets", "Sentiment": "Neutral", "Percentage": csv_stats["neu_pct"]},
            {"Channel": "Bulk CSV Datasets", "Sentiment": "Negative", "Percentage": csv_stats["neg_pct"]},
            {"Channel": "Mobile Submit Reviews", "Sentiment": "Positive", "Percentage": mob_stats["pos_pct"]},
            {"Channel": "Mobile Submit Reviews", "Sentiment": "Neutral", "Percentage": mob_stats["neu_pct"]},
            {"Channel": "Mobile Submit Reviews", "Sentiment": "Negative", "Percentage": mob_stats["neg_pct"]},
        ]
    )

    fig_channel = px.bar(
        comp_chart_df,
        x="Sentiment",
        y="Percentage",
        color="Channel",
        barmode="group",
        text="Percentage",
        color_discrete_map={
            "Bulk CSV Datasets": "#4F46E5",
            "Mobile Submit Reviews": "#10B981",
        },
        title="Sentiment Share Comparison: Bulk CSV Datasets vs. Mobile Submit Reviews (%)",
    )
    fig_channel.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig_channel.update_layout(height=370, yaxis_range=[0, 110])
    st.plotly_chart(fig_channel, width="stretch")

# ----------------------------------------------------------
# TAB 4: COMBINED MASTER TABLE & EXPORT
# ----------------------------------------------------------
with tab_master:
    with st.container(border=True):
        f1, f2, f3 = st.columns([1.3, 1.5, 1.2])
        with f1:
            channels = sorted(combined_df["channel"].unique().tolist())
            sel_channels = st.multiselect("Compare Channel", options=channels, default=channels)
        with f2:
            prods = sorted(combined_df["product"].unique().tolist())
            sel_prods = st.multiselect("Phone / Product", options=prods, default=prods)
        with f3:
            sents = sorted(combined_df["sentiment"].unique().tolist())
            sel_sents = st.multiselect("Sentiment", options=sents, default=sents)

    filt_master = combined_df[
        combined_df["channel"].isin(sel_channels)
        & combined_df["product"].isin(sel_prods)
        & combined_df["sentiment"].isin(sel_sents)
    ]

    m1, m2 = st.columns([3, 1])
    with m1:
        st.subheader(f"Combined Reviews Table ({len(filt_master)} rows)")
    with m2:
        st.download_button(
            "⬇️ Export Comparison CSV",
            data=filt_master.to_csv(index=False).encode("utf-8"),
            file_name="csv_vs_mobile_comparison.csv",
            mime="text/csv",
            width="stretch",
        )

    display_cols = [
        c
        for c in [
            "record_id",
            "channel",
            "source",
            "product",
            "variant",
            "price_range",
            "rating",
            "sentiment",
            "confidence",
            "review_text",
            "review_time",
        ]
        if c in filt_master.columns
    ]
    st.dataframe(filt_master[display_cols], width="stretch", height=440, hide_index=True)