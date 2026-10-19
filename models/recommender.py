from models.sparse_matrix import SparseMatrix
from models.bitset import BitSet

# A rating at or above this value means "this user likes this item".
# This is the single taste policy behind BOTH the Jaccard similarity and the
# recommendation candidate filter. Applying it to only one of the two makes
# them disagree: a neighbour's 1.0 would count as shared taste while a 3.0
# would be dropped from the candidate list.
LIKE_THRESHOLD = 3.5


class Recommender:
    """User-based collaborative filtering recommender powered by SparseMatrix and BitSet."""

    def __init__(self, matrix: SparseMatrix, bitsets: dict[int, BitSet]):
        self.matrix = matrix
        self.bitsets = bitsets

    def liked_items(
        self,
        user_id: int,
        like_threshold: float = LIKE_THRESHOLD,
    ) -> BitSet | None:
        """Taste profile of a user: items rated at or above the like threshold.

        The stored bitset tracks everything the user has rated, including items
        they disliked. This narrows it to the ones they actually liked, so a
        low rating can never read as shared taste. Returns None if the user is
        unknown.
        """
        rated_items = self.bitsets.get(user_id)
        if rated_items is None:
            return None

        liked = BitSet()
        for item_id in rated_items:
            if self.matrix.get(user_id, item_id, default=0.0) >= like_threshold:
                liked.add(item_id)
        return liked

    def get_similar_users(
        self,
        target_user_id: int,
        like_threshold: float = LIKE_THRESHOLD,
    ) -> list[tuple[int, float]]:
        """Calculates Jaccard similarity over the liked items of each user."""
        target_likes = self.liked_items(target_user_id, like_threshold)
        if target_likes is None:
            return []

        similars = []
        for other_id in self.bitsets:
            if other_id == target_user_id:
                continue
            other_likes = self.liked_items(other_id, like_threshold)
            if other_likes is None:
                continue
            sim = target_likes.jaccard(other_likes)
            if sim > 0:
                similars.append((other_id, sim))

        similars.sort(key=lambda x: x[1], reverse=True)
        return similars

    def recommend(
        self,
        target_user_id: int,
        k: int = 5,
        like_threshold: float = LIKE_THRESHOLD,
    ) -> tuple[list[tuple[int, float, int]], list[tuple[int, float]], int]:
        """
        Generates top-k item recommendations for target_user_id.
        Args:
            like_threshold: the taste policy shared with get_similar_users; a
                neighbour's candidate must be rated at or above it.
        Returns:
            (recommendations, similar_users, candidate_items_count)
            where each recommendation is (item_id, predicted_score, source_user_id)
        """
        target_bitset = self.bitsets.get(target_user_id)
        if target_bitset is None:
            return [], [], 0

        similar_users = self.get_similar_users(target_user_id, like_threshold)
        weighted_sum: dict[int, float] = {}
        similarity_sum: dict[int, float] = {}
        candidate_sources: dict[int, int] = {}

        for sim_id, sim_weight in similar_users:
            sim_bitset = self.bitsets[sim_id]
            for item_id in sim_bitset:
                # If target user hasn't rated this item yet
                if not target_bitset.contains(item_id):
                    rating = self.matrix.get(sim_id, item_id, default=0.0)
                    if rating >= like_threshold:
                        if item_id not in weighted_sum:
                            weighted_sum[item_id] = 0.0
                            similarity_sum[item_id] = 0.0
                            # First contributor wins, and similar_users is sorted
                            # by descending similarity, so it is the closest match.
                            candidate_sources[item_id] = sim_id
                        weighted_sum[item_id] += rating * sim_weight
                        similarity_sum[item_id] += sim_weight

        ranked = []
        for item_id, weighted in weighted_sum.items():
            total_similarity = similarity_sum[item_id]
            # Similarity-weighted mean: sum(rating * similarity) / sum(similarity).
            # Normalising by the similarity mass keeps the score comparable to a
            # rating scale and stops corroborating neighbours from diluting it.
            score = weighted / total_similarity if total_similarity > 0 else 0.0
            ranked.append((item_id, score, candidate_sources[item_id]))

        ranked.sort(key=lambda x: x[1], reverse=True)
        return ranked[:k], similar_users, len(weighted_sum)
