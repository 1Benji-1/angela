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

        # Candidate item 2 had rating 5.0 * 0.5 = 2.5
        # Candidate item 3 had rating 3.8 * 0.5 = 1.9
        top_item_id, top_score, source_user = recs[0]
        self.assertEqual(top_item_id, 2)
        self.assertEqual(source_user, 1)
        self.assertAlmostEqual(top_score, 2.5, places=4)

        second_item_id, second_score, _ = recs[1]
        self.assertEqual(second_item_id, 3)
        self.assertAlmostEqual(second_score, 1.9, places=4)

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


if __name__ == "__main__":
    unittest.main()
