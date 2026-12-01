CREATE DATABASE IF NOT EXISTS customer_review_db;
USE customer_review_db;

CREATE TABLE IF NOT EXISTS datasets (
    dataset_id INT AUTO_INCREMENT PRIMARY KEY,
    dataset_name VARCHAR(255) NOT NULL,
    total_rows INT DEFAULT 0,
    valid_rows INT DEFAULT 0,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS analyzed_reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    dataset_id INT NOT NULL,
    internal_id INT,
    product VARCHAR(150),
    review_date DATE NULL,
    review_text TEXT,
    cleaned_text TEXT,
    rating FLOAT NULL,
    is_valid_for_analysis BOOLEAN DEFAULT TRUE,
    sentiment_label VARCHAR(20),
    sentiment_confidence FLOAT NULL,
    needs_manual_review BOOLEAN DEFAULT FALSE,
    review_flag_reason VARCHAR(255),
    topic_id INT DEFAULT -1,
    topic_label VARCHAR(255),
    FOREIGN KEY (dataset_id) REFERENCES datasets(dataset_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS mobile_reviews (
    review_id INT AUTO_INCREMENT PRIMARY KEY,
    phone_model VARCHAR(150) NOT NULL,
    variant VARCHAR(50),
    price_range VARCHAR(50),
    rating FLOAT NULL,
    review_text TEXT NOT NULL,
    overall_sentiment VARCHAR(20),
    overall_confidence FLOAT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS review_aspects (
    aspect_id INT AUTO_INCREMENT PRIMARY KEY,
    review_id INT NOT NULL,
    aspect_category VARCHAR(100) NOT NULL,
    extracted_clause TEXT NOT NULL,
    detected_specs VARCHAR(255),
    sentiment_label VARCHAR(20) NOT NULL,
    sentiment_confidence FLOAT NULL,
    FOREIGN KEY (review_id) REFERENCES mobile_reviews(review_id) ON DELETE CASCADE
);