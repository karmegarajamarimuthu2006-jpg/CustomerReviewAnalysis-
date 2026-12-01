import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score


def extract_distinctive_keywords(
    cluster_docs: dict[int, str], top_n: int = 4
) -> dict[int, str]:
    """
    Extract distinctive keywords per topic using class-based TF-IDF across clusters
    so common words shared by all clusters don't dominate every topic label.
    """
    tids = list(cluster_docs.keys())
    docs = [cluster_docs[tid] for tid in tids]

    if not docs or all(not d.strip() for d in docs):
        return {tid: "general" for tid in tids}

    try:
        vectorizer = TfidfVectorizer(
            stop_words="english",
            max_features=200,
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        tfidf_matrix = vectorizer.fit_transform(docs).toarray()
        terms = vectorizer.get_feature_names_out()

        keywords_map: dict[int, str] = {}
        for row_idx, tid in enumerate(tids):
            scores = tfidf_matrix[row_idx]
            top_indices = scores.argsort()[::-1]
            chosen: list[str] = []
            for idx in top_indices:
                if scores[idx] <= 0:
                    break
                term = terms[idx]
                # Avoid redundant unigram/bigram overlap (e.g., "vapor" and "vapor chamber")
                if any(term in existing or existing in term for existing in chosen):
                    continue
                chosen.append(term)
                if len(chosen) >= top_n:
                    break
            keywords_map[tid] = ", ".join(chosen) if chosen else "general"
        return keywords_map
    except ValueError:
        return {tid: "general" for tid in tids}


def find_optimal_topics(
    embeddings: np.ndarray, min_k: int = 2, max_k: int = 8
) -> tuple[int, float]:
    """
    Test k from min_k to max_k using Silhouette Score and return
    (best_k, best_silhouette_score).
    """
    n_samples = len(embeddings)
    upper_k = min(max_k, n_samples - 1)
    if n_samples < 3 or upper_k < min_k:
        return 2, 0.0

    best_k = min_k
    best_score = -1.0

    for k in range(min_k, upper_k + 1):
        try:
            km = KMeans(n_clusters=k, random_state=42, n_init=10)
            labels = km.fit_predict(embeddings)
            if len(set(labels)) < 2:
                continue
            score = float(silhouette_score(embeddings, labels, metric="cosine"))
            if score > best_score:
                best_score = score
                best_k = k
        except Exception:
            continue

    return best_k, round(max(best_score, 0.0), 3)


def compute_cluster_quality(embeddings: np.ndarray, cluster_ids: np.ndarray) -> float:
    """Compute cosine Silhouette Score for the active clustering."""
    if len(embeddings) < 3 or len(set(cluster_ids)) < 2 or len(set(cluster_ids)) >= len(embeddings):
        return 0.0
    try:
        return round(float(silhouette_score(embeddings, cluster_ids, metric="cosine")), 3)
    except Exception:
        return 0.0


def project_embeddings_2d(embeddings: np.ndarray) -> np.ndarray:
    """Project high-dimensional embeddings into 2D coordinates via PCA for visualization."""
    if len(embeddings) < 2:
        return np.zeros((len(embeddings), 2), dtype=np.float32)
    pca = PCA(n_components=2, random_state=42)
    return pca.fit_transform(embeddings)


def run_topic_modeling(
    df: pd.DataFrame, embeddings: np.ndarray, num_topics: int = 4
) -> tuple[pd.DataFrame, pd.DataFrame, np.ndarray]:
    """Cluster valid reviews into topics and return updated DataFrame, topic summary, and centroids."""
    out = df.copy()
    out["topic_id"] = -1
    out["topic_label"] = "Unassigned"

    valid_mask = out["is_valid_for_analysis"] == True
    valid_indices = out.index[valid_mask].tolist()

    if len(valid_indices) < 2:
        empty_summary = pd.DataFrame(
            columns=[
                "topic_id",
                "topic_label",
                "keywords",
                "review_count",
                "positive",
                "neutral",
                "negative",
                "positive_pct",
                "negative_pct",
            ]
        )
        return out, empty_summary, np.empty((0, 0))

    k = max(2, min(num_topics, len(valid_indices) - 1))

    kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
    cluster_ids = kmeans.fit_predict(embeddings)

    # Combine all texts per cluster for class-based distinctive TF-IDF
    cluster_docs: dict[int, str] = {}
    cluster_members: dict[int, list[int]] = {}
    for tid in range(k):
        member_positions = [i for i, c in enumerate(cluster_ids) if c == tid]
        member_indices = [valid_indices[i] for i in member_positions]
        cluster_members[tid] = member_indices
        member_texts = out.loc[member_indices, "cleaned_text"].fillna("").tolist()
        cluster_docs[tid] = " ".join(member_texts)

    keywords_map = extract_distinctive_keywords(cluster_docs, top_n=4)

    topic_rows = []
    topic_label_map: dict[int, str] = {}

    for tid in range(k):
        member_indices = cluster_members[tid]
        keywords = keywords_map.get(tid, "general")
        label = f"Topic {tid + 1}: {keywords}"
        topic_label_map[tid] = label

        sentiments = (
            out.loc[member_indices, "sentiment_label"].value_counts().to_dict()
            if "sentiment_label" in out.columns
            else {}
        )

        pos = int(sentiments.get("positive", 0))
        neu = int(sentiments.get("neutral", 0))
        neg = int(sentiments.get("negative", 0))
        total = len(member_indices)

        topic_rows.append(
            {
                "topic_id": tid,
                "topic_label": label,
                "keywords": keywords,
                "review_count": total,
                "positive": pos,
                "neutral": neu,
                "negative": neg,
                "positive_pct": round((pos / total) * 100, 1) if total else 0.0,
                "negative_pct": round((neg / total) * 100, 1) if total else 0.0,
            }
        )

    for idx, cid in zip(valid_indices, cluster_ids):
        out.at[idx, "topic_id"] = int(cid)
        out.at[idx, "topic_label"] = topic_label_map[int(cid)]

    topic_summary_df = (
        pd.DataFrame(topic_rows)
        .sort_values("review_count", ascending=False)
        .reset_index(drop=True)
    )
    return out, topic_summary_df, kmeans.cluster_centers_