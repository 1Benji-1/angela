import unittest

from controllers.catalog_service import CatalogService, Profile, PROFILES
from models.movie import CATALOG, GENRE_DRAMA, Movie


class TestRatingRemoval(unittest.TestCase):
    """Removing a rating must free the stored cell, not just zero it."""

    def setUp(self):
        self.service = CatalogService()

    def test_remove_rating_frees_the_matrix_cell(self):
        self.service.rate(0, 5, 4.0)
        self.assertEqual(self.service.get_rating(0, 5), 4.0)
        occupied_before = self.service.matrix.size()

        self.service.remove_rating(0, 5)

        self.assertEqual(self.service.get_rating(0, 5), 0.0)
        self.assertEqual(self.service.matrix.size(), occupied_before - 1)

    def test_remove_rating_clears_the_profile_bit(self):
        self.service.rate(0, 5, 4.0)
        self.assertTrue(self.service.bitsets[0].contains(5))

        self.service.remove_rating(0, 5)

        self.assertFalse(self.service.bitsets[0].contains(5))

    def test_remove_rating_is_idempotent(self):
        self.service.rate(0, 5, 4.0)
        self.service.remove_rating(0, 5)
        occupied_once = self.service.matrix.size()

        self.service.remove_rating(0, 5)

        self.assertEqual(self.service.matrix.size(), occupied_once)

    def test_size_equals_the_number_of_cells_with_a_real_value(self):
        self.service.rate(0, 5, 4.0)
        self.service.rate(0, 6, 2.0)
        self.service.remove_rating(0, 5)

        counted = sum(
            1
            for user_index in range(len(self.service.profiles))
            for movie_index in range(len(self.service.movies))
            if self.service.get_rating(user_index, movie_index) != 0.0
        )

        self.assertEqual(self.service.matrix.size(), counted)


if __name__ == "__main__":
    unittest.main()
