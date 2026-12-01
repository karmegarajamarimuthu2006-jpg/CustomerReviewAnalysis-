import streamlit as st
from database.db_connection import test_connection
from database.db_operations import load_mobile_reviews, load_review_aspects

st.set_page_config(
    page_title="User Manual — Complete Mobile Customer Feedback Intelligence Pipeline",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==========================================================
# CUSTOM CLEAN STYLING
# ==========================================================
st.markdown(
    """
<style>
.hero-box {
    background: linear-gradient(135deg, #0F172A 0%, #1E293B 60%, #312E81 100%);
    padding: 1.8rem 2.2rem;
    border-radius: 16px;
    color: #FFFFFF;
    margin-bottom: 1.4rem;
}
.hero-box h1 {
    margin: 0;
    font-size: 1.85rem;
    font-weight: 800;
    color: #FFFFFF;
}
.hero-box p {
    margin: 0.55rem 0 0 0;
    color: #CBD5E1;
    font-size: 0.98rem;
    line-height: 1.55;
}
.badge {
    display: inline-block;
    background: rgba(99, 102, 241, 0.28);
    border: 1px solid rgba(165, 180, 252, 0.45);
    color: #E0E7FF;
    padding: 0.22rem 0.75rem;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 600;
    margin-bottom: 0.6rem;
}
.info-banner {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-top: 4px solid #4F46E5;
    border-radius: 14px;
    padding: 1.25rem 1.45rem;
    margin-bottom: 1.2rem;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
}
.info-banner h3 {
    margin: 0 0 0.5rem 0;
    font-size: 1.12rem;
    font-weight: 700;
    color: #0F172A;
}
.info-banner p {
    margin: 0 0 0.55rem 0;
    font-size: 0.93rem;
    color: #334155;
    line-height: 1.6;
}
.info-banner p:last-child {
    margin-bottom: 0;
}
.menu-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-left: 5px solid #4F46E5;
    border-radius: 12px;
    padding: 1rem 1.2rem;
    margin-bottom: 0.55rem;
}
.menu-card-v2 {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-left: 5px solid #10B981;
    border-radius: 12px;
    padding: 1rem 1.2rem;
    margin-bottom: 0.55rem;
}
.menu-title {
    font-size: 1.05rem;
    font-weight: 700;
    color: #0F172A;
    margin-bottom: 0.3rem;
}
.menu-desc {
    font-size: 0.9rem;
    color: #334155;
    margin: 0;
    line-height: 1.55;
}
.menu-desc code {
    background: #EEF2FF;
    color: #3730A3;
    padding: 0.1rem 0.4rem;
    border-radius: 5px;
    font-size: 0.82rem;
    font-weight: 600;
}
</style>
""",
    unsafe_allow_html=True,
)

# ==========================================================
# HERO HEADER
# ==========================================================
st.markdown(
    """
<div class="hero-box">
    <div class="badge">Complete Customer Feedback Intelligence Pipeline for Mobiles • 100% Local AI</div>
    <h1>📘 AI Mobile Customer Feedback Intelligence — User Manual</h1>
    <p>This application is a <strong>complete, end-to-end Customer Feedback Intelligence Pipeline for Mobiles</strong>—turning raw smartphone reviews into automated sentiment scores, aspect-level breakdowns, topic insights, human-verified audits, and live category leaderboards.</p>
</div>
""",
    unsafe_allow_html=True,
)

# ==========================================================
# LIVE SYSTEM STATUS BAR
# ==========================================================
db_ok, _ = test_connection()
total_reviews = 0
total_aspects = 0
unique_phones = 0

if db_ok:
    try:
        rev_df = load_mobile_reviews()
        asp_df = load_review_aspects()
        total_reviews = len(rev_df)
        total_aspects = len(asp_df)
        unique_phones = int(rev_df["phone_model"].nunique()) if not rev_df.empty else 0
    except Exception:
        pass

k1, k2, k3, k4 = st.columns(4)
with k1:
    with st.container(border=True):
        st.metric("System Status", "🟢 Online" if db_ok else "🔴 Offline")
with k2:
    with st.container(border=True):
        st.metric("Phones Tracked", unique_phones)
with k3:
    with st.container(border=True):
        st.metric("Mobile Reviews Saved", total_reviews)
with k4:
    with st.container(border=True):
        st.metric("AI-Extracted Sections", total_aspects)

st.write("")

# ==========================================================
# MOBILES & AUTOMATION IN MODERN DAYS
# ==========================================================
m_col1, m_col2 = st.columns(2)

with m_col1:
    st.markdown(
        """
<div class="info-banner">
    <h3>📱 Why Modern Smartphones Need Deep Review Intelligence</h3>
    <p>Smartphones have become the centerpiece of modern daily life—combining pro-grade 4K/8K cameras, high-refresh AMOLED displays, 5G connectivity, fast charging, and on-device AI into a single pocket device. With new models launching every month across tight price brackets, buyers and brands face thousands of mixed reviews every day.</p>
    <p>A simple 4-star rating rarely tells the full story: a phone can have an extraordinary display and battery yet suffer from charging heat, camera night-mode noise, or gaming frame drops. Separating real-world performance by individual hardware and software sections is essential for making smart decisions.</p>
</div>
""",
        unsafe_allow_html=True,
    )

with m_col2:
    st.markdown(
        """
<div class="info-banner" style="border-top-color: #10B981;">
    <h3>🤖 The Role of AI Automation in Modern Days</h3>
    <p>In today's fast-moving digital economy, manually reading spreadsheets of customer comments is slow, inconsistent, and impossible to scale. Modern automation shifts organizations from manual review sorting to <strong>end-to-end automated intelligence pipelines</strong> that process feedback in seconds.</p>
    <p>By combining automated text cleaning, aspect-based sentiment detection, topic clustering, and human-in-the-loop verification for uncertain cases, this pipeline eliminates repetitive busywork—delivering transparent, evidence-backed insights for product teams, business owners, and everyday smartphone buyers.</p>
</div>
""",
        unsafe_allow_html=True,
    )

# ==========================================================
# USER MANUAL TABS
# ==========================================================
tab_sidebar, tab_features, tab_workflow = st.tabs(
    [
        "📂 Sidebar Menu Guide (Pages 1–9)",
        "✨ Application Features",
        "🚀 Step-by-Step Workflows",
    ]
)

# ----------------------------------------------------------
# TAB 1: COMPLETE SIDEBAR MENU GUIDE
# ----------------------------------------------------------
with tab_sidebar:
    st.subheader("What Each Sidebar Menu Section Contains")
    st.caption(
        "Use the left sidebar (or click the quick links below) to open any section. "
        "Pages 1–7 power Bulk CSV Analytics; Pages 8–9 power Free-Text Mobile Aspect Intelligence."
    )

    col_v1, col_v2 = st.columns(2)

    with col_v1:
        st.markdown("### 📊 Bulk CSV Analytics & Common Dashboard (Pages 1–7)")

        v1_pages = [
            (
                "1. Upload Dataset",
                "pages/1_Upload_Dataset.py",
                "📂",
                "Upload any customer review CSV file. Automatically validates required columns (<code>review_text</code>) and optional metadata (<code>product</code>, <code>rating</code>, <code>review_date</code>), cleans text while preserving negations (<code>not</code>, <code>never</code>), and flags empty, noisy, or duplicate rows.",
            ),
            (
                "2. Dashboard",
                "pages/2_Dashboard.py",
                "📱",
                "Select any specific phone to inspect its Positive vs. Negative sections side-by-side with exact customer quotes, view section-level charts, and browse or export the unified All Collected Reviews table.",
            ),
            (
                "3. Sentiment Analysis",
                "pages/3_Sentiment_Analysis.py",
                "🎭",
                "Classifies every valid CSV review as Positive, Neutral, or Negative with confidence scores. Flags low-confidence predictions, mixed-sentiment reviews, and rating-vs-text mismatches.",
            ),
            (
                "4. Topic Analysis",
                "pages/4_Topic_Analysis.py",
                "🧩",
                "Automatically groups similar customer feedback into recurring topics, extracts key theme words, and pulls representative customer quotes as proof for each topic.",
            ),
            (
                "5. Customer Evidence",
                "pages/5_Customer_Evidence.py",
                "🔍",
                "Search and filter real customer reviews by product, sentiment, topic, or keyword. Includes a one-click CSV download button to export filtered evidence for reports.",
            ),
            (
                "6. Manual Review",
                "pages/6_Manual_Review.py",
                "🧑‍⚖️",
                "Human-in-the-loop review queue. Displays reviews flagged for low AI confidence or rating mismatches so you can inspect the text, confirm or override the sentiment label, and track manually verified entries.",
            ),
            (
                "7. AI Insights",
                "pages/7_AI_Insights.py",
                "💡",
                "Generates an evidence-backed Executive Summary showing Top Customer Pain Points, Top Strengths (paired with real quotes), Actionable Recommendations, Product-Level metrics, and a button to save bulk results.",
            ),
        ]

        for title, path, icon, desc in v1_pages:
            st.markdown(
                f'<div class="menu-card">'
                f'<div class="menu-title">{icon} {title}</div>'
                f'<p class="menu-desc">{desc}</p>'
                f"</div>",
                unsafe_allow_html=True,
            )
            st.page_link(path, label=f"Open {title} →", icon=icon)

    with col_v2:
        st.markdown("### 📱 Mobile Aspect Intelligence (Pages 8–9)")

        v2_pages = [
            (
                "8. Submit Mobile Review",
                "pages/8_Submit_Mobile_Review.py",
                "✍️",
                "Collects single free-text mobile reviews (or bulk imports from <code>sample_reviews.csv</code>). The pipeline automatically splits mixed sentences, detects all 9 smartphone categories, extracts technical specs (<code>50MP</code>, <code>5000mAh</code>, <code>120Hz</code>, <code>68W</code>, <code>IP68</code>, <code>5G bands</code>), and scores sentiment per section.",
            ),
            (
                "9. Phone Verdict Dashboard",
                "pages/9_Phone_Verdict_Dashboard.py",
                "🏆",
                "Live reporting hub showing which phone holds the highest positive review % across all 9 smartphone fields. Includes Positive & Negative Records per phone, Final AI Buying Verdicts, and side-by-side phone comparisons filtered by price range.",
            ),
        ]

        for title, path, icon, desc in v2_pages:
            st.markdown(
                f'<div class="menu-card-v2">'
                f'<div class="menu-title">{icon} {title}</div>'
                f'<p class="menu-desc">{desc}</p>'
                f"</div>",
                unsafe_allow_html=True,
            )
            st.page_link(path, label=f"Open {title} →", icon=icon)

        st.divider()
        st.markdown("### 📋 9 Smartphone Categories Auto-Detected by AI")
        with st.container(border=True):
            st.markdown(
                """
                * **📸 Camera:** MP, wide-angle, portrait edge detection, night light, 4K/8K, 30/60fps, OIS/EIS stabilization
                * **🔋 Battery & Cooling:** mAh capacity, normal & gaming hours, vapor chamber cooling, heating/overheating
                * **🖥️ Display:** AMOLED/LCD/LED, 120Hz/144Hz refresh rate, curved/edge screen, brightness
                * **⚙️ Processor & Gaming:** Chipset, AnTuTu score, lag, frame drops, heavy gaming performance
                * **⚡ Hardware & Charging:** Type-C, fast/wireless charging watts & time, fingerprint sensor, speakers
                * **📲 OS & Updates:** Android version, UI smoothness, security updates, bloatware/ads
                * **💧 IP Rating & Build:** IP68/IP67 water & dust resistance, build quality, weight
                * **💾 Storage & Price Value:** RAM/ROM variants (`4/64` to `12/512GB`), value for money
                * **📡 5G & Network:** 5G support, number of 5G bands, signal stability, call quality
                """
            )

# ----------------------------------------------------------
# TAB 2: CORE APPLICATION FEATURES
# ----------------------------------------------------------
with tab_features:
    st.subheader("Core Features of This Application")

    f1, f2 = st.columns(2)
    with f1:
        with st.container(border=True):
            st.markdown("#### 1. Smart Data Ingestion & Quality Control")
            st.markdown(
                """
                - **CSV Schema Validation:** Automatically checks for `review_text` and optional metadata (`product`, `rating`, `review_date`).
                - **Negation-Safe Cleaning:** Cleans raw text while keeping critical words like *"not"* and *"never"* so sentiment stays accurate.
                - **Noise & Duplicate Filtering:** Separates empty, ultra-short, or exact duplicate reviews so metrics are never skewed.
                """
            )

        with st.container(border=True):
            st.markdown("#### 2. End-to-End Automated Mobile Feedback Pipeline")
            st.markdown(
                """
                - **Zero Ongoing Costs & Full Privacy:** Runs completely locally with no external API keys required.
                - **Aspect-Based Sentiment Analysis:** Splits mixed reviews (*"Great camera, but heats up while charging"*) and scores each feature separately.
                - **Automatic Spec Extraction:** Pulls hardware specs (`50MP`, `4K 60fps`, `5000mAh`, `120Hz AMOLED`, `68W`, `IP68`, `5G bands`) directly from user text.
                """
            )

    with f2:
        with st.container(border=True):
            st.markdown("#### 3. Auditable & Human-in-the-Loop Automation")
            st.markdown(
                """
                - **Confidence & Mismatch Flagging:** Flags uncertain AI predictions, mixed-feeling reviews, and star-rating contradictions (e.g., 5-star rating with negative text).
                - **Manual Review Queue:** Lets humans verify or correct flagged labels before finalizing reports.
                - **Evidence-Backed Insights:** Every pain point, strength, and topic is backed by real customer quotes—no hallucinated summaries.
                """
            )

        with st.container(border=True):
            st.markdown("#### 4. Live Leaderboards & Side-by-Side Comparisons")
            st.markdown(
                """
                - **Live Field-by-Field Champions:** Tracks which phone holds the highest positive % in each of the 9 smartphone fields.
                - **Phone-vs-Phone Comparison:** Compares models side-by-side within the same price range.
                - **Unified History & Export:** Keeps all submitted and imported reviews searchable and downloadable as CSV reports.
                """
            )

# ----------------------------------------------------------
# TAB 3: STEP-BY-STEP WORKFLOWS
# ----------------------------------------------------------
with tab_workflow:
    st.subheader("How to Use This Application (Step-by-Step)")

    w1, w2 = st.columns(2)
    with w1:
        with st.container(border=True):
            st.markdown("### 📱 Workflow A: Mobile Review & Live Verdict (v2)")
            st.markdown(
                """
                1. Open **8. Submit Mobile Review** in the sidebar.
                2. Write a free-text review for any phone **or** upload `sample_reviews.csv` in the Import tab.
                3. The pipeline automatically splits your review into smartphone sections, extracts specs, scores sentiment, and saves it.
                4. Open **2. Dashboard** to pick any single phone and inspect its **Positive vs. Negative sections**.
                5. Open **9. Phone Verdict Dashboard** to see **Live Category Champions** and compare phones by price range.
                """
            )

    with w2:
        with st.container(border=True):
            st.markdown("### 📂 Workflow B: Bulk CSV Analytics & Audit (v1)")
            st.markdown(
                """
                1. Open **1. Upload Dataset** and upload a CSV file (`sample_reviews.csv`).
                2. Open **3. Sentiment Analysis** and run automated sentiment scoring.
                3. Open **4. Topic Analysis** to cluster reviews into themes and extract representative quotes.
                4. Open **5. Customer Evidence** to search/filter quotes or export filtered CSVs.
                5. Open **6. Manual Review** to resolve any flagged low-confidence or mismatched reviews.
                6. Open **7. AI Insights** to read the Executive Summary and save the completed analysis.
                """
            )