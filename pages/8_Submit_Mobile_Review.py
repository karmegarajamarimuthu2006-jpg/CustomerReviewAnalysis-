import pandas as pd
import streamlit as st
from database.db_operations import load_mobile_reviews, save_mobile_review
from modules.aspect_extractor import analyze_mobile_review

st.set_page_config(page_title="Submit Mobile Review", page_icon="✍️", layout="wide")
st.title("✍️ Submit or Import Mobile Reviews")
st.caption(
    "Write freely about any phone or import your sample CSV—everything is analyzed automatically and added to the Live Report."
)

VARIANT_OPTIONS = [
    "4GB / 64GB",
    "4GB / 128GB",
    "6GB / 128GB",
    "8GB / 128GB",
    "8GB / 256GB",
    "12GB / 256GB",
    "12GB / 512GB",
    "Other",
]

PRICE_RANGE_OPTIONS = [
    "Under ₹15,000",
    "₹15,000 - ₹20,000",
    "₹20,000 - ₹30,000",
    "₹30,000 - ₹50,000",
    "Above ₹50,000",
]

tab_single, tab_csv = st.tabs(["✍️ Write a Single Review", "📥 Import Reviews from CSV (sample_reviews.csv)"])

# ==========================================================
# TAB 1: SINGLE FREE-TEXT REVIEW (WITH BEGINNER HELPERS)
# ==========================================================
with tab_single:
    with st.expander("💡 Beginner Tip: What should I write? (Click for examples)", expanded=False):
        st.markdown(
            """
            Just write naturally like you are telling a friend about your phone. Mention anything you liked or disliked:
            * **Camera:** *"50MP portrait edge detection is sharp, 4K 60fps video is stable, but night photos are grainy."*
            * **Battery & Heating:** *"5000mAh lasts all day, but heats up after 30 mins of 68W charging."*
            * **Gaming & Display:** *"120Hz AMOLED curved display is bright, zero frame drops in BGMI."*
            """
        )

    if st.button("✨ Fill a Sample Review to Try It Out"):
        st.session_state["prefill_phone"] = "Motorola Edge 70 Fusion"
        st.session_state["prefill_review"] = (
            "The 120Hz curved AMOLED display, IP68 water resistance, and clean Android OS with no bloatware feel premium. "
            "50MP portrait edge detection and 4K 60fps OIS video are sharp. "
            "But it heats up after 30 mins of 68W charging and drops frames in heavy gaming."
        )

    with st.container(border=True):
        with st.form("mobile_review_form", clear_on_submit=False):
            c1, c2, c3, c4 = st.columns([2, 1.2, 1.5, 1])
            with c1:
                phone_model = st.text_input(
                    "Phone Model *",
                    value=st.session_state.get("prefill_phone", ""),
                    placeholder="e.g., OnePlus Nord CE5 5G, iQOO Neo 10R",
                )
            with c2:
                variant = st.selectbox("RAM / Storage", options=VARIANT_OPTIONS, index=4)
            with c3:
                price_range = st.selectbox("Price Range", options=PRICE_RANGE_OPTIONS, index=2)
            with c4:
                rating = st.slider("Rating", min_value=1.0, max_value=5.0, value=4.0, step=0.5)

            review_text = st.text_area(
                "Your Review *",
                value=st.session_state.get("prefill_review", ""),
                height=140,
                placeholder="Write freely about camera, battery, heating, display, gaming, 5G, charging, OS, IP rating, or price...",
            )

            submitted = st.form_submit_button("🚀 Analyze & Save to Live Report", type="primary")

    if submitted:
        if not phone_model.strip() or not review_text.strip():
            st.error("Please enter both the **Phone Model** and **Your Review**.")
        else:
            with st.spinner("AI is detecting sections, specs, and sentiment..."):
                result = analyze_mobile_review(review_text)

            try:
                review_id = save_mobile_review(
                    phone_model=phone_model,
                    variant=variant,
                    price_range=price_range,
                    rating=rating,
                    review_text=review_text,
                    overall_sentiment=result["overall_sentiment"],
                    overall_confidence=result["overall_confidence"],
                    aspects=result["aspects"],
                )
                st.success(f"Saved to MySQL (Review ID: {review_id})! Your Live Report is updated.")
                st.page_link(
                    "pages/9_Phone_Verdict_Dashboard.py",
                    label="🏆 View Updated Live Category Winners →",
                )
            except Exception as e:
                st.error(f"Could not save to MySQL: {e}")

            st.subheader("Instant AI Breakdown")
            m1, m2, m3 = st.columns(3)
            m1.metric("Overall Sentiment", result["overall_sentiment"].capitalize())
            m2.metric("Confidence", f"{result['overall_confidence'] * 100:.1f}%")
            m3.metric("Sections Detected", len(result["aspects"]))

            if result["aspects"]:
                asp_df = pd.DataFrame(result["aspects"])
                asp_df.columns = ["Section", "Extracted Comment", "Specs", "Sentiment", "Confidence"]
                st.dataframe(asp_df, width="stretch")

# ==========================================================
# TAB 2: BULK IMPORT FROM CSV INTO LIVE MOBILE REPORT
# ==========================================================
with tab_csv:
    st.info(
        "Upload `sample_reviews.csv` (or any CSV with `product` and `review_text` columns). "
        "Every valid review will be analyzed by the AI and added directly to your Live Mobile Report in MySQL."
    )
    uploaded_csv = st.file_uploader("Upload Mobile Reviews CSV", type=["csv"])

    if uploaded_csv is not None:
        csv_df = pd.read_csv(uploaded_csv)
        st.dataframe(csv_df.head(10), width="stretch")

        default_price = st.selectbox(
            "Default Price Range for Imported Rows (if not in CSV)",
            options=PRICE_RANGE_OPTIONS,
            index=2,
            key="csv_price_range",
        )

        if st.button("⚡ Analyze & Import All CSV Reviews into Live Report", type="primary"):
            if "product" not in csv_df.columns or "review_text" not in csv_df.columns:
                st.error("CSV must contain at least `product` and `review_text` columns.")
            else:
                progress = st.progress(0)
                imported = 0
                skipped = 0
                total = len(csv_df)

                for idx, row in csv_df.iterrows():
                    text_val = str(row.get("review_text", "")).strip()
                    phone_val = str(row.get("product", "")).strip()
                    if not phone_val or len(text_val.split()) < 3:
                        skipped += 1
                    else:
                        res = analyze_mobile_review(text_val)
                        rat_val = pd.to_numeric(row.get("rating", None), errors="coerce")
                        save_mobile_review(
                            phone_model=phone_val,
                            variant=str(row.get("variant", "Standard")),
                            price_range=str(row.get("price_range", default_price)),
                            rating=None if pd.isna(rat_val) else float(rat_val),
                            review_text=text_val,
                            overall_sentiment=res["overall_sentiment"],
                            overall_confidence=res["overall_confidence"],
                            aspects=res["aspects"],
                        )
                        imported += 1
                    progress.progress((idx + 1) / total)

                st.success(f"Imported **{imported}** reviews into MySQL (skipped {skipped} noisy/short rows).")
                st.page_link(
                    "pages/9_Phone_Verdict_Dashboard.py",
                    label="🏆 View Live Category Winners Report →",
                )

# --- Recent Collected Reviews ---
st.divider()
st.subheader("🗂️ Recently Collected Mobile Reviews (Live from MySQL)")
try:
    saved_reviews = load_mobile_reviews()
    if saved_reviews.empty:
        st.info("No reviews collected yet. Submit one above or import `sample_reviews.csv`!")
    else:
        st.dataframe(saved_reviews, width="stretch")
except Exception as e:
    st.warning(f"MySQL connection error: {e}")