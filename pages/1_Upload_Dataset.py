import io
import socket
import urllib.parse

import pandas as pd
import streamlit as st
from modules.preprocessing import preprocess_reviews
from utils.validation import load_csv, validate_dataframe

st.set_page_config(page_title="Upload Dataset", page_icon="📂", layout="wide")

# ==========================================================
# CUSTOM STYLING FOR DRAG & DROP + MOBILE CARD
# ==========================================================
st.markdown(
    """
<style>
[data-testid="stFileUploaderDropzone"] {
    border: 2px dashed #4F46E5 !important;
    border-radius: 14px !important;
    background-color: #F8FAFC !important;
    padding: 1.5rem !important;
}
[data-testid="stFileUploaderDropzone"]:hover {
    border-color: #2563EB !important;
    background-color: #EEF2FF !important;
}
.mobile-box {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-left: 5px solid #10B981;
    border-radius: 12px;
    padding: 1.2rem 1.4rem;
}
</style>
""",
    unsafe_allow_html=True,
)

st.title("📂 1. Upload Customer Reviews Dataset")
st.write(
    "Upload a CSV file containing a `review_text` column and optional metadata "
    "(`review_id`, `product`, `review_date`, `rating`)."
)


def get_local_ip() -> str:
    """Detect this computer's local Wi-Fi/LAN IP address for mobile access."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "localhost"


def process_and_display(df: pd.DataFrame, dataset_name: str) -> None:
    """Validate, preprocess, store in session_state, and display quality reports."""
    is_valid, errors, report = validate_dataframe(df)

    if not is_valid:
        for err in errors:
            st.error(err)
        return

    st.session_state["raw_df"] = df
    st.session_state["dataset_name"] = dataset_name

    st.success(f"Loaded `{dataset_name}` successfully!")

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Rows", report["row_count"])
    col2.metric("Total Columns", report["column_count"])
    col3.metric("Optional Columns Found", len(report["present_optional_columns"]))

    st.subheader("Data Preview")
    st.dataframe(df.head(20), width="stretch")

    st.subheader("Missing Values Report")
    missing_df = pd.DataFrame(
        list(report["missing_values"].items()),
        columns=["Column", "Missing Count"],
    )
    st.dataframe(missing_df, width="stretch")

    # --- Data Cleaning & Quality Report ---
    st.divider()
    st.subheader("Data Cleaning & Quality Report")

    processed_df, quality_report = preprocess_reviews(df)
    st.session_state["processed_df"] = processed_df
    st.session_state["quality_report"] = quality_report

    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Valid for Analysis", quality_report["valid_for_analysis"])
    q2.metric("Empty Reviews", quality_report["empty_rows"])
    q3.metric("Noisy / Short", quality_report["noisy_short_rows"])
    q4.metric("Exact Duplicates", quality_report["exact_duplicate_rows"])

    flagged_df = processed_df[~processed_df["is_valid_for_analysis"]][
        ["internal_id", "review_text", "is_empty", "is_noisy", "is_exact_duplicate"]
    ]
    if not flagged_df.empty:
        st.write("Flagged / Excluded Rows (Preserved for Audit):")
        st.dataframe(flagged_df, width="stretch")


# ==========================================================
# UPLOAD OPTIONS TABS
# ==========================================================
tab_upload, tab_mobile, tab_quick = st.tabs(
    [
        "💻 Drag & Drop / Browse File",
        "📱 Upload from Mobile",
        "📋 Quick Paste CSV",
    ]
)

loaded_df = None
loaded_name = None

# ----------------------------------------------------------
# TAB 1: DRAG & DROP + STANDARD FILE UPLOAD
# ----------------------------------------------------------
with tab_upload:
    st.caption(
        "Drag and drop your `.csv` file into the dashed box below, or click **Browse files** "
        "(works on both Desktop and Mobile browsers)."
    )
    uploaded_file = st.file_uploader(
        "Drag & Drop CSV here or Browse files",
        type=["csv"],
        key="desktop_drag_drop_uploader",
    )

    if uploaded_file is not None:
        df_tmp, load_error = load_csv(uploaded_file)
        if load_error:
            st.error(load_error)
        else:
            loaded_df = df_tmp
            loaded_name = uploaded_file.name

# ----------------------------------------------------------
# TAB 2: UPLOAD FROM MOBILE (QR CODE + WI-FI LINK ONLY)
# ----------------------------------------------------------
with tab_mobile:
    local_ip = get_local_ip()
    mobile_url = f"http://{local_ip}:8501/Upload_Dataset"
    qr_api_url = (
        "https://api.qrserver.com/v1/create-qr-code/?size=200x200&data="
        + urllib.parse.quote(mobile_url, safe="")
    )

    m_col1, m_col2 = st.columns([1.4, 1])

    with m_col1:
        st.markdown(
            f"""
<div class="mobile-box">
    <h4>📱 How to Upload Directly from Your Mobile Phone</h4>
    <ol>
        <li>Make sure your <strong>phone and computer are on the same Wi-Fi</strong>.</li>
        <li>Start the app with network access:<br>
            <code>streamlit run app.py --server.address 0.0.0.0</code>
        </li>
        <li><strong>Scan the QR code</strong> on the right (or open <code>{mobile_url}</code> on your phone browser).</li>
        <li>Use the <strong>Drag &amp; Drop / Browse File</strong> tab on your phone to pick a CSV from <em>Downloads</em>, <em>Files</em>, or <em>Google Drive</em>.</li>
    </ol>
</div>
""",
            unsafe_allow_html=True,
        )

    with m_col2:
        with st.container(border=True):
            st.markdown("**Scan with Phone Camera**")
            st.image(qr_api_url, width=180, caption=mobile_url)

# ----------------------------------------------------------
# TAB 3: QUICK PASTE CSV ONLY
# ----------------------------------------------------------
with tab_quick:
    with st.container(border=True):
        st.markdown("#### 📋 Paste CSV Text Directly")
        pasted_csv = st.text_area(
            "Paste CSV content (must include `review_text` header)",
            height=160,
            placeholder="product,rating,review_text\nMoto Edge,5,Great 120Hz AMOLED display and battery life",
        )
        if st.button("Parse & Load Pasted CSV", type="primary"):
            if not pasted_csv.strip():
                st.error("Please paste CSV text first.")
            else:
                try:
                    loaded_df = pd.read_csv(io.StringIO(pasted_csv.strip()))
                    loaded_name = "pasted_reviews.csv"
                except Exception as e:
                    st.error(f"Invalid CSV format: {e}")

# ==========================================================
# RUN VALIDATION & PREPROCESSING OR SHOW CURRENT DATASET
# ==========================================================
if loaded_df is not None and loaded_name is not None:
    st.divider()
    process_and_display(loaded_df, loaded_name)
elif "raw_df" in st.session_state:
    st.divider()
    st.info(f"Currently loaded dataset: `{st.session_state.get('dataset_name', 'Unknown')}`")
    st.dataframe(st.session_state["raw_df"].head(10), width="stretch")