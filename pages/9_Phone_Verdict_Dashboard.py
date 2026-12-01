import html

import pandas as pd
import plotly.express as px
import streamlit as st
from database.db_operations import load_mobile_reviews, load_review_aspects
from modules.verdict_engine import (
    build_phone_aspect_summary,
    compare_phones,
    generate_phone_verdict,
)

st.set_page_config(page_title="Live Phone Verdict Report", page_icon="🏆", layout="wide")

ALL_CATEGORIES = [
    ("Camera", "📸"),
    ("Battery & Cooling", "🔋"),
    ("Display", "🖥️"),
    ("Processor & Gaming", "⚙️"),
    ("Hardware & Charging", "⚡"),
    ("OS & Updates", "📲"),
    ("IP Rating & Build", "💧"),
    ("Storage & Price Value", "💾"),
    ("5G & Network", "📡"),
]
CAT_ICONS = dict(ALL_CATEGORIES)

# ==========================================================
# CUSTOM CLEAN STYLING
# ==========================================================
st.markdown(
    """
<style>
.champ-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-top: 4px solid #4F46E5;
    border-radius: 14px;
    padding: 1.05rem 1.15rem;
    margin-bottom: 0.9rem;
    min-height: 205px;
    box-shadow: 0 3px 10px rgba(15, 23, 42, 0.04);
}
.champ-card-empty {
    background: #F8FAFC;
    border: 1px dashed #CBD5E1;
    border-radius: 14px;
    padding: 1.05rem 1.15rem;
    margin-bottom: 0.9rem;
    min-height: 205px;
}
.champ-cat {
    font-size: 0.8rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: #4F46E5;
    margin-bottom: 0.35rem;
}
.champ-phone {
    font-size: 1.12rem;
    font-weight: 800;
    color: #0F172A;
    margin-bottom: 0.3rem;
}
.bar-track {
    width: 100%;
    height: 8px;
    background: #E2E8F0;
    border-radius: 999px;
    overflow: hidden;
    margin: 0.4rem 0;
}
.bar-fill {
    height: 100%;
    background: linear-gradient(90deg, #10B981, #059669);
    border-radius: 999px;
}
.champ-meta {
    font-size: 0.8rem;
    color: #475569;
    margin-bottom: 0.45rem;
}
.champ-quote {
    font-size: 0.8rem;
    color: #334155;
    font-style: italic;
    background: #F8FAFC;
    padding: 0.4rem 0.6rem;
    border-radius: 8px;
    border-left: 3px solid #10B981;
}
.champ-runner {
    font-size: 0.76rem;
    color: #64748B;
    margin-top: 0.45rem;
}
.verdict-hero {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-left: 6px solid #4F46E5;
    border-radius: 14px;
    padding: 1.2rem 1.4rem;
    margin-bottom: 1rem;
    box-shadow: 0 3px 10px rgba(15, 23, 42, 0.04);
}
.spec-pill {
    display: inline-block;
    background: #EEF2FF;
    color: #3730A3;
    border: 1px solid #C7D2FE;
    padding: 0.15rem 0.58rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 600;
    margin: 0.2rem 0.25rem 0 0;
}
.rec-pos {
    background: #FFFFFF;
    border: 1px solid #BBF7D0;
    border-left: 5px solid #10B981;
    border-radius: 12px;
    padding: 0.95rem 1.1rem;
    margin-bottom: 0.75rem;
}
.rec-neg {
    background: #FFFFFF;
    border: 1px solid #FECACA;
    border-left: 5px solid #EF4444;
    border-radius: 12px;
    padding: 0.95rem 1.1rem;
    margin-bottom: 0.75rem;
}
.rec-quote {
    font-size: 0.84rem;
    color: #334155;
    font-style: italic;
    margin-top: 0.35rem;
}
</style>
""",
    unsafe_allow_html=True,
)


def esc(val) -> str:
    return html.escape(str(val)) if val is not None and pd.notna(val) else ""


def build_verdict_markdown(phone: str, verdict: dict, price_filter: str) -> str:
    clean_dec = verdict["final_decision"].replace("**", "")
    lines = [
        f"# AI Smartphone Verdict Report — {phone}",
        f"**Price Filter:** {price_filter}",
        "",
        "## Final Buying Decision",
        clean_dec,
        "",
    ]
    if verdict.get("detected_specs"):
        lines.append(f"**Detected Specs:** {', '.join(verdict['detected_specs'])}")
        lines.append("")

    lines.append("## Positive Record (Strengths)")
    if verdict.get("positive_record"):
        for item in verdict["positive_record"]:
            lines.append(
                f"- **{item['category']}**: {item['positive_pct']}% positive "
                f"({item['positive']}/{item['total_mentions']} mentions)"
            )
            if item.get("quote"):
                lines.append(f"  > *\"{item['quote']}\"*")
    else:
        lines.append("- No strong positive categories recorded yet.")

    lines.append("\n## Negative Record (Weaknesses)")
    if verdict.get("negative_record"):
        for item in verdict["negative_record"]:
            lines.append(
                f"- **{item['category']}**: {item['negative_pct']}% negative "
                f"({item['negative']}/{item['total_mentions']} mentions)"
            )
            if item.get("quote"):
                lines.append(f"  > *\"{item['quote']}\"*")
    else:
        lines.append("- No major negative categories recorded yet.")

    return "\n".join(lines)


# ==========================================================
# HEADER & DATA LOADING
# ==========================================================
h_col1, h_col2 = st.columns([4.5, 1])
with h_col1:
    st.title("🏆 Live Phone Champions & Verdict Dashboard")
    st.caption(
        "Real-time smartphone leaderboard, head-to-head category duels, and AI buying verdicts powered by MySQL."
    )
with h_col2:
    st.write("")
    if st.button("🔄 Refresh Live Data", type="primary", width="stretch"):
        st.rerun()

try:
    reviews_df = load_mobile_reviews()
    aspects_df = load_review_aspects()
except Exception as e:
    st.error(f"Failed to load data from MySQL: {e}")
    st.stop()

if reviews_df.empty or aspects_df.empty:
    st.warning("No mobile reviews collected yet. Submit a review or import `sample_reviews.csv` first!")
    st.page_link("pages/8_Submit_Mobile_Review.py", label="✍️ Go to Submit / Import Reviews →")
    st.stop()

# ==========================================================
# GLOBAL FILTER BAR
# ==========================================================
with st.container(border=True):
    f1, f2, f3 = st.columns([1.5, 1.5, 1.2])
    with f1:
        price_options = ["All"] + sorted(
            [p for p in aspects_df["price_range"].dropna().unique().tolist() if str(p).strip()]
        )
        selected_price = st.selectbox("💰 Filter by Price Range", options=price_options)
    with f2:
        has_variant = "variant" in aspects_df.columns and aspects_df["variant"].notna().any()
        variant_options = ["All"] + (
            sorted([v for v in aspects_df["variant"].dropna().unique().tolist() if str(v).strip()])
            if has_variant
            else []
        )
        selected_variant = st.selectbox(
            "💾 Filter by RAM / Storage Variant",
            options=variant_options,
            disabled=not has_variant,
        )
    with f3:
        min_mentions = st.number_input(
            "📊 Min Mentions to Rank",
            min_value=1,
            max_value=20,
            value=1,
            step=1,
            help="Require at least N mentions in a category before naming a leader.",
        )

filtered_aspects = aspects_df.copy()
if selected_price != "All":
    filtered_aspects = filtered_aspects[filtered_aspects["price_range"] == selected_price]
if has_variant and selected_variant != "All":
    filtered_aspects = filtered_aspects[filtered_aspects["variant"] == selected_variant]

if filtered_aspects.empty:
    st.info("No aspect records match the selected Price Range / Variant filter. Try setting filters back to **All**.")
    st.stop()

summary_all = build_phone_aspect_summary(filtered_aspects)
if not summary_all.empty and "total_mentions" in summary_all.columns:
    summary_ranked = summary_all[summary_all["total_mentions"] >= min_mentions].copy()
else:
    summary_ranked = summary_all.copy()

# ==========================================================
# TOP 4-CARD LIVE KPI STRIP
# ==========================================================
phones_in_view = sorted(filtered_aspects["phone_model"].dropna().unique().tolist())
reviews_in_view = (
    int(filtered_aspects["review_id"].nunique())
    if "review_id" in filtered_aspects.columns
    else len(reviews_df)
)
mentions_in_view = len(filtered_aspects)
pos_signal_pct = (
    round((filtered_aspects["sentiment_label"] == "positive").mean() * 100, 1)
    if mentions_in_view
    else 0.0
)

k1, k2, k3, k4 = st.columns(4)
with k1:
    with st.container(border=True):
        st.metric("Phones Compared", len(phones_in_view))
with k2:
    with st.container(border=True):
        st.metric("Reviews Analyzed", reviews_in_view)
with k3:
    with st.container(border=True):
        st.metric("Feature Mentions", mentions_in_view)
with k4:
    with st.container(border=True):
        st.metric("Positive Signal Rate", f"{pos_signal_pct}%")

st.write("")

# ==========================================================
# 3 ORGANIZED TABS
# ==========================================================
tab_champions, tab_compare, tab_verdict = st.tabs(
    [
        "🏆 Live Field Champions (All 9 Fields)",
        "⚖️ Head-to-Head Comparison",
        "🔍 Individual Phone Verdict & Export",
    ]
)

# ----------------------------------------------------------
# TAB 1: 3x3 LIVE FIELD CHAMPIONS GRID
# ----------------------------------------------------------
with tab_champions:
    st.subheader("🥇 Live Category Leaders (Highest Positive Review % per Field)")

    for row_start in range(0, len(ALL_CATEGORIES), 3):
        cols = st.columns(3)
        for col, (cat_name, icon) in zip(cols, ALL_CATEGORIES[row_start : row_start + 3]):
            with col:
                cat_df = (
                    summary_ranked[summary_ranked["aspect_category"] == cat_name]
                    if not summary_ranked.empty
                    else pd.DataFrame()
                )

                if cat_df.empty:
                    st.markdown(
                        f'<div class="champ-card-empty">'
                        f'<div class="champ-cat">{icon} {esc(cat_name)}</div>'
                        f'<div class="champ-phone" style="color:#94A3B8;">No qualifying data</div>'
                        f'<div class="champ-meta">Needs at least {min_mentions} mention(s) in this category.</div>'
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    ranked = cat_df.sort_values(
                        ["positive_pct", "net_score", "total_mentions"], ascending=False
                    ).reset_index(drop=True)
                    leader = ranked.iloc[0]

                    if float(leader["positive_pct"]) > 0:
                        pct = float(leader["positive_pct"])
                        quote_txt = str(leader.get("sample_positive_quote", "") or "").strip()
                        quote_html = (
                            f'<div class="champ-quote">"{esc(quote_txt)}"</div>'
                            if quote_txt
                            else ""
                        )
                        runner_html = ""
                        if len(ranked) > 1:
                            runner = ranked.iloc[1]
                            runner_html = (
                                f'<div class="champ-runner">🥈 Runner-up: '
                                f'<strong>{esc(runner["phone_model"])}</strong> ({runner["positive_pct"]}% positive)</div>'
                            )

                        st.markdown(
                            f'<div class="champ-card">'
                            f'<div class="champ-cat">{icon} {esc(cat_name)}</div>'
                            f'<div class="champ-phone">🏆 {esc(leader["phone_model"])}</div>'
                            f'<div class="bar-track"><div class="bar-fill" style="width:{min(pct, 100)}%;"></div></div>'
                            f'<div class="champ-meta"><strong>{pct:.1f}% Positive</strong> '
                            f'({int(leader["positive"])}/{int(leader["total_mentions"])} mentions)</div>'
                            f"{quote_html}{runner_html}</div>",
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            f'<div class="champ-card" style="border-top-color:#EF4444;">'
                            f'<div class="champ-cat">{icon} {esc(cat_name)}</div>'
                            f'<div class="champ-phone" style="color:#DC2626;">⚠️ No Positive Leader</div>'
                            f'<div class="champ-meta">{esc(leader["phone_model"])} has {leader["negative_pct"]}% negative feedback.</div>'
                            f"</div>",
                            unsafe_allow_html=True,
                        )

# ----------------------------------------------------------
# TAB 2: FULL MATRIX, CHART & 1-VS-1 DUEL
# ----------------------------------------------------------
with tab_compare:
    st.subheader("📊 Full Live Scoreboard (All Phones × All Sections)")

    selected_compare = st.multiselect(
        "Select Phones to Compare Side-by-Side:",
        options=phones_in_view,
        default=phones_in_view,
        key="verdict_multi_cmp",
    )

    if selected_compare:
        pivot_df, winners_df = compare_phones(
            filtered_aspects,
            phone_models=selected_compare,
            price_range=selected_price,
        )

        if not pivot_df.empty:
            safe_pivot = pivot_df.fillna(0.0)
            c1, c2 = st.columns([1.45, 1])
            with c1:
                st.markdown("**Positive Review % Matrix (Every Field)**")
                col_cfg = {
                    phone: st.column_config.ProgressColumn(
                        phone, format="%.1f%%", min_value=0, max_value=100
                    )
                    for phone in safe_pivot.columns
                }
                st.dataframe(safe_pivot, column_config=col_cfg, width="stretch")

            with c2:
                st.markdown("**Category Winners Summary**")
                genuine_winners = winners_df[winners_df["Net Score"] > 0]
                if genuine_winners.empty:
                    st.info("No category has a clear positive winner yet.")
                else:
                    st.dataframe(genuine_winners, width="stretch", hide_index=True)

            melt_cmp = safe_pivot.reset_index().melt(
                id_vars="aspect_category", var_name="Phone", value_name="Positive %"
            )
            fig_cmp = px.bar(
                melt_cmp,
                x="aspect_category",
                y="Positive %",
                color="Phone",
                barmode="group",
                title="Live Phone-vs-Phone Positive % Across Every Section",
            )
            fig_cmp.update_layout(height=380)
            st.plotly_chart(fig_cmp, width="stretch")

            # 1-vs-1 Direct Duel
            if len(selected_compare) >= 2:
                st.divider()
                st.subheader("⚔️ 1-vs-1 Head-to-Head Duel")
                d1, d2 = st.columns(2)
                with d1:
                    phone_a = st.selectbox("Phone A", options=selected_compare, index=0, key="duel_a")
                with d2:
                    phone_b = st.selectbox("Phone B", options=selected_compare, index=1, key="duel_b")

                if phone_a != phone_b and phone_a in safe_pivot.columns and phone_b in safe_pivot.columns:
                    duel_rows = []
                    wins_a, wins_b = 0, 0
                    for cat in safe_pivot.index:
                        val_a = float(safe_pivot.at[cat, phone_a])
                        val_b = float(safe_pivot.at[cat, phone_b])
                        if val_a > val_b:
                            edge = f"🏆 {phone_a}"
                            wins_a += 1
                        elif val_b > val_a:
                            edge = f"🏆 {phone_b}"
                            wins_b += 1
                        else:
                            edge = "🤝 Tie"
                        duel_rows.append(
                            {
                                "Category": f"{CAT_ICONS.get(cat, '📌')} {cat}",
                                f"{phone_a} (%)": round(val_a, 1),
                                f"{phone_b} (%)": round(val_b, 1),
                                "Category Edge": edge,
                            }
                        )

                    m1, m2, m3 = st.columns(3)
                    m1.metric(f"{phone_a} Category Wins", wins_a)
                    m2.metric(f"{phone_b} Category Wins", wins_b)
                    overall_edge = (
                        phone_a if wins_a > wins_b else (phone_b if wins_b > wins_a else "Tie")
                    )
                    m3.metric("Overall Duel Leader", overall_edge)

                    st.dataframe(pd.DataFrame(duel_rows), width="stretch", hide_index=True)

# ----------------------------------------------------------
# TAB 3: INDIVIDUAL PHONE DEEP-DIVE & EXPORT
# ----------------------------------------------------------
with tab_verdict:
    st.subheader("🔍 Deep-Dive Individual Phone Verdict")

    sel_col, dl_col = st.columns([3, 1])
    with sel_col:
        selected_phone = st.selectbox(
            "Choose a Phone for Full Positive & Negative Record:",
            options=phones_in_view,
            key="deep_dive_phone",
        )

    verdict = generate_phone_verdict(filtered_aspects, selected_phone)
    report_md = build_verdict_markdown(selected_phone, verdict, selected_price)

    with dl_col:
        st.write("")
        st.write("")
        st.download_button(
            label="⬇️ Download Verdict (.md)",
            data=report_md.encode("utf-8"),
            file_name=f"verdict_{selected_phone.lower().replace(' ', '_')}.md",
            mime="text/markdown",
            width="stretch",
        )

    clean_decision = verdict["final_decision"].replace("**", "")
    specs_html = "".join(
        f'<span class="spec-pill">{esc(s)}</span>' for s in verdict.get("detected_specs", [])
    )
    st.markdown(
        f'<div class="verdict-hero">'
        f'<div style="font-size:0.8rem;font-weight:700;text-transform:uppercase;color:#4F46E5;margin-bottom:0.3rem;">'
        f'Final AI Buying Decision • {esc(selected_phone)}</div>'
        f'<div style="font-size:1.02rem;color:#0F172A;line-height:1.55;">{esc(clean_decision)}</div>'
        f'<div style="margin-top:0.5rem;">{specs_html}</div>'
        f"</div>",
        unsafe_allow_html=True,
    )

    col_pos, col_neg = st.columns(2)
    with col_pos:
        st.markdown("#### ✅ Positive Record (Good For)")
        if verdict.get("positive_record"):
            for item in verdict["positive_record"]:
                icon = CAT_ICONS.get(item["category"], "✅")
                q_html = (
                    f'<div class="rec-quote">"{esc(item["quote"])}"</div>'
                    if item.get("quote")
                    else ""
                )
                st.markdown(
                    f'<div class="rec-pos">'
                    f'<strong>{icon} {esc(item["category"])}</strong> — '
                    f'<span style="color:#166534;font-weight:700;">{item["positive_pct"]}% positive</span> '
                    f'({item["positive"]}/{item["total_mentions"]} mentions)'
                    f"{q_html}</div>",
                    unsafe_allow_html=True,
                )
        else:
            st.info("No strong positive categories recorded yet.")

    with col_neg:
        st.markdown("#### ❌ Negative Record (Weak In)")
        if verdict.get("negative_record"):
            for item in verdict["negative_record"]:
                icon = CAT_ICONS.get(item["category"], "❌")
                q_html = (
                    f'<div class="rec-quote">"{esc(item["quote"])}"</div>'
                    if item.get("quote")
                    else ""
                )
                st.markdown(
                    f'<div class="rec-neg">'
                    f'<strong>{icon} {esc(item["category"])}</strong> — '
                    f'<span style="color:#991B1B;font-weight:700;">{item["negative_pct"]}% negative</span> '
                    f'({item["negative"]}/{item["total_mentions"]} mentions)'
                    f"{q_html}</div>",
                    unsafe_allow_html=True,
                )
        else:
            st.info("No major negative categories recorded yet.")