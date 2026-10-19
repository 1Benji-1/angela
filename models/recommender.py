from models.sparse_matrix import SparseMatrix
from models.bitset import BitSet


class Recommender:
    """User-based collaborative filtering recommender powered by SparseMatrix and BitSet."""

    def __init__(self, matrix: SparseMatrix, bitsets: dict[int, BitSet]):
        self.matrix = matrix
        self.bitsets = bitsets

    def get_similar_users(self, target_user_id: int) -> list[tuple[int, float]]:
        """Calculates Jaccard similarity between target user and all other users in bitsets."""
        target_bitset = self.bitsets.get(target_user_id)
        if target_bitset is None:
            return []

        similars = []
        for other_id, other_bitset in self.bitsets.items():
            if other_id == target_user_id:
                continue
            sim = target_bitset.jaccard(other_bitset)
            if sim > 0:
                similars.append((other_id, sim))

        similars.sort(key=lambda x: x[1], reverse=True)
        return similars

    def recommend(
        self,
        target_user_id: int,
        k: int = 5,
        min_rating: float = 3.5,
    ) -> tuple[list[tuple[int, float, int]], list[tuple[int, float]], int]:
        """
        Generates top-k item recommendations for target_user_id.
        Returns:
            (recommendations, similar_users, candidate_items_count)
            where each recommendation is (item_id, predicted_score, source_user_id)
        """
        target_bitset = self.bitsets.get(target_user_id)
        if target_bitset is None:
            return [], [], 0

        similar_users = self.get_similar_users(target_user_id)
        candidate_scores: dict[int, list[float]] = {}
        candidate_sources: dict[int, int] = {}

        for sim_id, sim_weight in similar_users:
            sim_bitset = self.bitsets[sim_id]
            for item_id in sim_bitset:
                # If target user hasn't rated this item yet
                if not target_bitset.contains(item_id):
                    rating = self.matrix.get(sim_id, item_id, default=0.0)
                    if rating >= min_rating:
                        if item_id not in candidate_scores:
                            candidate_scores[item_id] = []
                            candidate_sources[item_id] = sim_id
                        candidate_scores[item_id].append(rating * sim_weight)

        ranked = []
        for item_id, scores in candidate_scores.items():
            avg_score = sum(scores) / len(scores)
            ranked.append((item_id, avg_score, candidate_sources[item_id]))

        ranked.sort(key=lambda x: x[1], reverse=True)
        return ranked[:k], similar_users, len(candidate_scores)
