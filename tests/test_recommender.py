import unittest
from models.sparse_matrix import SparseMatrix
from models.bitset import BitSet
from models.recommender import Recommender


class TestRecommender(unittest.TestCase):
    def setUp(self):
        # 3 users, 5 items
        self.matrix = SparseMatrix(n_rows=3, n_cols=5)
        self.bitsets = {0: BitSet(), 1: BitSet(), 2: BitSet()}

        # User 0 (Target): likes item 0 and item 1
        self.matrix.set(0, 0, 5.0)
        self.bitsets[0].add(0)
        self.matrix.set(0, 1, 4.5)
        self.bitsets[0].add(1)

        # User 1 (Similar to User 0): likes item 0, item 1, and also item 2 (high rating) and item 3
        self.matrix.set(1, 0, 5.0)
        self.bitsets[1].add(0)
        self.matrix.set(1, 1, 4.0)
        self.bitsets[1].add(1)
        self.matrix.set(1, 2, 5.0)  # Candidate
        self.bitsets[1].add(2)
        self.matrix.set(1, 3, 3.8)  # Candidate
        self.bitsets[1].add(3)

        # User 2 (Disjoint): only rated item 4
        self.matrix.set(2, 4, 4.0)
        self.bitsets[2].add(4)

        self.recommender = Recommender(self.matrix, self.bitsets)

    def test_similar_users(self):
        similars = self.recommender.get_similar_users(0)
        self.assertTrue(len(similars) >= 1)
        # User 1 should be the top similar user
        self.assertEqual(similars[0][0], 1)
        # Jaccard between {0, 1} and {0, 1, 2, 3} is 2/4 = 0.5
        self.assertAlmostEqual(similars[0][1], 0.5, places=4)

    def test_recommendations_ranking(self):
        recs, sims, cand_count = self.recommender.recommend(0, k=2)
        self.assertEqual(len(recs), 2)
        self.assertEqual(cand_count, 2)

        # Single neighbour with Jaccard 0.5: the weighted mean reduces to the rating
        # itself, so item 2 (rated 5.0) scores 5.0 and item 3 (rated 3.8) scores 3.8.
        top_item_id, top_score, source_user = recs[0]
        self.assertEqual(top_item_id, 2)
        self.assertEqual(source_user, 1)
        self.assertAlmostEqual(top_score, 5.0, places=4)

        second_item_id, second_score, _ = recs[1]
        self.assertEqual(second_item_id, 3)
        self.assertAlmostEqual(second_score, 3.8, places=4)

    def test_no_recommendations_for_isolated_user(self):
        # User 2 has no overlap with User 0 or User 1
        recs, sims, cand_count = self.recommender.recommend(2, k=5)
        self.assertEqual(len(recs), 0)
        self.assertEqual(len(sims), 0)

    def test_already_rated_items_are_excluded(self):
        recs, _, _ = self.recommender.recommend(0, k=5)
        recommended_items = [item_id for item_id, _, _ in recs]
        # User 0 already rated item 0 and item 1, so they MUST NOT appear
        self.assertNotIn(0, recommended_items)
        self.assertNotIn(1, recommended_items)


    def test_score_is_similarity_weighted_mean(self):
        """Two neighbours who both love an item must not dilute each other's score.

        Score must be sum(rating * similarity) / sum(similarity), so an item loved by
        two equally-similar neighbours scores 5.0, never 5.0/2.
        """
        matrix = SparseMatrix(n_rows=3, n_cols=3)
        bitsets = {user_id: BitSet() for user_id in range(3)}

        def rate(user_id, item_id, value):
            matrix.set(user_id, item_id, value)
            bitsets[user_id].add(item_id)

        # Target likes item 0.
        rate(0, 0, 5.0)
        # Two neighbours, each sharing exactly one item with the target (Jaccard 0.5),
        # both loving item 2.
        rate(1, 0, 5.0)
        rate(1, 2, 5.0)
        rate(2, 0, 5.0)
        rate(2, 2, 5.0)

        recommender = Recommender(matrix, bitsets)
        similars = recommender.get_similar_users(0)
        self.assertEqual([user_id for user_id, _ in similars], [1, 2])
        self.assertAlmostEqual(similars[0][1], 0.5, places=4)

        recs, _, _ = recommender.recommend(0, k=5)
        self.assertEqual(len(recs), 1)

        item_id, score, _ = recs[0]
        self.assertEqual(item_id, 2)
        self.assertAlmostEqual(score, 5.0, places=4)

    def test_corroborating_neighbours_hold_the_consensus_score(self):
        """A neighbour who agrees must not dilute the score.

        Note the limit of this invariant: it holds while the added neighbour
        rates at or above the current score. A neighbour who rates BELOW it
        legitimately pulls the weighted mean down toward the consensus, which
        is correct behaviour for a mean and is pinned separately by
        tests/test_core_hardening_probes.py::
        TestWeightedMean.test_more_similar_lukewarm_neighbour_is_characterised.
        """
        def build(neighbour_count):
            matrix = SparseMatrix(n_rows=1 + neighbour_count, n_cols=3)
            bitsets = {user_id: BitSet() for user_id in range(1 + neighbour_count)}
            matrix.set(0, 0, 5.0)
            bitsets[0].add(0)
            for neighbour in range(1, 1 + neighbour_count):
                matrix.set(neighbour, 0, 5.0)
                bitsets[neighbour].add(0)
                matrix.set(neighbour, 2, 5.0)
                bitsets[neighbour].add(2)
            return Recommender(matrix, bitsets).recommend(0, k=5)[0]

        one = build(1)[0][1]
        three = build(3)[0][1]
        self.assertAlmostEqual(one, 5.0, places=4)
        self.assertAlmostEqual(three, 5.0, places=4)
        self.assertGreaterEqual(three, one)


    def test_disliked_item_is_not_shared_taste(self):
        """The same item rated 5.0 and 1.0 is disagreement, not overlap."""
        matrix = SparseMatrix(n_rows=2, n_cols=3)
        bitsets = {user_id: BitSet() for user_id in range(2)}

        matrix.set(0, 0, 5.0)
        bitsets[0].add(0)
        matrix.set(1, 0, 1.0)
        bitsets[1].add(0)

        recommender = Recommender(matrix, bitsets)
        self.assertEqual(recommender.get_similar_users(0), [])

    def test_low_ratings_are_excluded_from_similarity(self):
        """Only items at or above the like threshold build the taste profile."""
        matrix = SparseMatrix(n_rows=2, n_cols=4)
        bitsets = {user_id: BitSet() for user_id in range(2)}

        for item_id in (0, 1):
            matrix.set(0, item_id, 5.0)
            bitsets[0].add(item_id)

        for item_id in (0, 1, 2):
            matrix.set(1, item_id, 5.0)
            bitsets[1].add(item_id)
        # Same user also disliked item 3; it must not dilute the shared taste.
        matrix.set(1, 3, 1.0)
        bitsets[1].add(3)

        recommender = Recommender(matrix, bitsets)
        similars = recommender.get_similar_users(0)
        self.assertEqual(len(similars), 1)
        self.assertEqual(similars[0][0], 1)
        # {0, 1} vs {0, 1, 2} => 2 / 3, not 2 / 4.
        self.assertAlmostEqual(similars[0][1], 2.0 / 3.0, places=4)

    def test_like_threshold_is_overridable(self):
        """Raising the threshold must drop a mid-rated item from the profile."""
        matrix = SparseMatrix(n_rows=2, n_cols=3)
        bitsets = {user_id: BitSet() for user_id in range(2)}

        matrix.set(0, 0, 4.0)
        bitsets[0].add(0)
        matrix.set(1, 0, 4.0)
        bitsets[1].add(0)

        recommender = Recommender(matrix, bitsets)
        self.assertEqual(len(recommender.get_similar_users(0)), 1)
        self.assertEqual(
            recommender.get_similar_users(0, like_threshold=4.5),
            [],
        )


if __name__ == "__main__":
    unittest.main()
