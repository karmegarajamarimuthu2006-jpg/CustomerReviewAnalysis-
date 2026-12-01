import numpy as np
import pandas as pd


def get_representative_reviews(
    df: pd.DataFrame,
    embeddings: np.ndarray,
    centroids: np.ndarray,
    top_n: int = 3,
) -> dict[int, pd.DataFrame]:
    """Select the top_n real customer reviews closest to each topic's center."""
    valid_mask = df["is_valid_for_analysis"] == True
    valid_df = df[valid_mask].reset_index(drop=True)

    rep_map: dict[int, pd.DataFrame] = {}
    if valid_df.empty or centroids.size == 0:
        return rep_map

    for tid in range(len(centroids)):
        topic_positions = valid_df.index[valid_df["topic_id"] == tid].tolist()
        if not topic_positions:
            continue

        topic_embs = embeddings[topic_positions]
        centroid = centroids[tid]

        # Cosine similarity (embeddings are already normalized)
        centroid_norm = centroid / (np.linalg.norm(centroid) + 1e-10)
        sims = topic_embs @ centroid_norm

        ranked_order = np.argsort(sims)[::-1][:top_n]
        chosen_rows = valid_df.iloc[[topic_positions[i] for i in ranked_order]].copy()
        chosen_rows["similarity_score"] = [round(float(sims[i]), 4) for i in ranked_order]

        rep_map[tid] = chosen_rows

    return rep_map