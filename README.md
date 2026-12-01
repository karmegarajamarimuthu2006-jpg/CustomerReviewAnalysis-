# AI Mobile Customer Feedback Intelligence Pipeline

A 100% local AI-powered Streamlit + MySQL (XAMPP / phpMyAdmin) application for analyzing smartphone customer reviews, extracting hardware specs and aspect-level sentiment, clustering topics, flagging low-confidence or contradictory reviews for human review, and generating phone-vs-phone buying verdicts.

## Key Features

- **v1 Bulk CSV Analytics & Audit** (`pages/1_Upload_Dataset.py` – `pages/7_AI_Insights.py`)
  - CSV upload & validation (`review_text` required; `product`, `review_date`, `rating` optional)
  - Preprocessing: HTML/URL stripping, noise/short-text filtering, MD5 exact-duplicate detection
  - Local Transformer Sentiment Analysis (`cardiffnlp/twitter-roberta-base-sentiment-latest`)
  - Topic Clustering with local embeddings (`sentence-transformers`) & representative quote extraction
  - Confidence & Rating-Mismatch Flagging with Human-in-the-Loop Manual Review Queue
  - Executive AI Insights & MySQL persistence

- **v2 Mobile Review & Live Verdict Engine** (`pages/8_Submit_Mobile_Review.py`, `pages/9_Phone_Verdict_Dashboard.py`, `pages/2_Dashboard.py`)
  - Free-text mobile review submission & bulk CSV import
  - Automatic clause splitting across **9 smartphone categories** (Camera, Battery & Cooling, Display, OS & Updates, Processor & Gaming, Hardware & Charging, IP Rating & Build, Storage & Price Value, 5G & Network)
  - Regex-based hardware spec extraction (`50MP`, `4K`, `60fps`, `7100mAh`, `120Hz`, `AMOLED`, `IP68`, etc.)
  - Live category champions, phone-vs-phone comparisons, and positive/negative verdict records

## Project Structure

```text
CustomerReviewAnalysis/
├── app.py                          # Main Streamlit entry point & User Manual
├── evaluate.py                     # End-to-end health check & pipeline evaluation script
├── requirements.txt                # Python dependencies
├── sample_reviews.csv              # Sample smartphone review dataset
├── .env.example                    # Example MySQL environment configuration
├── .streamlit/config.toml          # Streamlit UI theme
├── sql/schema.sql                  # MySQL / phpMyAdmin database schema
├── database/
│   ├── db_connection.py            # SQLAlchemy + PyMySQL connection helper
│   └── db_operations.py            # CRUD & unified query operations
├── modules/
│   ├── preprocessing.py            # Text cleaning, noise & duplicate detection
│   ├── sentiment.py                # Local RoBERTa sentiment pipeline
│   ├── confidence.py               # Low-confidence & rating-mismatch flagging
│   ├── embeddings.py               # Sentence-transformer embeddings
│   ├── topic_model.py              # Topic clustering & labeling
│   ├── representative_reviews.py   # Representative quote selection
│   ├── aspect_extractor.py         # 9-category aspect & spec extraction
│   ├── verdict_engine.py           # Phone verdict & leaderboard aggregation
│   └── summarization.py            # Evidence-backed executive summaries
├── pages/                          # Streamlit multi-page UI (1 through 9)
└── utils/
    ├── validation.py               # CSV loading & schema validation
    └── helpers.py                  # Formatting & evaluation helpers
```

## Setup (XAMPP / phpMyAdmin + Python)

1. **Start XAMPP Services**
   - Open **XAMPP Control Panel** and start **Apache** and **MySQL**.

2. **Create the Database in phpMyAdmin**
   - Open `http://localhost/phpmyadmin`.
   - Go to **Import** and select `sql/schema.sql` (or paste its contents into the **SQL** tab and click **Go**).
   - This creates `customer_review_db` with tables: `datasets`, `analyzed_reviews`, `mobile_reviews`, and `review_aspects`.

3. **Configure Environment Variables**
   - Copy `.env.example` to `.env` and update credentials if needed (default XAMPP uses `MYSQL_USER=root` and empty `MYSQL_PASSWORD=`).

4. **Install Python Dependencies**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

## Running the App & Evaluation

- **Start the Streamlit web app:**
  ```powershell
  .\venv\Scripts\streamlit.exe run app.py
  ```

- **Run the end-to-end evaluation & database health check:**
  ```powershell
  .\venv\Scripts\python.exe evaluate.py
  ```
  Use `--quick` to skip loading the Hugging Face models and only verify database connectivity, preprocessing, and regex spec extraction:
  ```powershell
  .\venv\Scripts\python.exe evaluate.py --quick
  ```
