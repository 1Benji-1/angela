import unittest

import flet as ft

from controllers.catalog_service import CatalogService
from models.movie import CATALOG, Movie, POSTER_BASE_URL
from views.catalog_view import CatalogView


class TestPosterUrls(unittest.TestCase):

    def test_every_catalog_movie_has_a_tmdb_poster(self):
        for movie in CATALOG:
            self.assertTrue(
                (movie.poster_url or "").startswith(POSTER_BASE_URL),
                f"{movie.title} has no TMDB poster",
            )

    def test_posters_are_not_shared_between_movies(self):
        urls = [movie.poster_url for movie in CATALOG]
        self.assertEqual(len(urls), len(set(urls)))

    def test_poster_is_optional(self):
        movie = Movie(99, "Sin póster", 1, 2000, "Descripción")
        self.assertIsNone(movie.poster_url)


def _flatten(control):
    yield control
    for child in getattr(control, "controls", None) or []:
        yield from _flatten(child)
    inner = getattr(control, "content", None)
    if isinstance(inner, ft.Control):
        yield from _flatten(inner)


class TestPosterRendering(unittest.TestCase):

    def setUp(self):
        self.service = CatalogService()
        self.view = CatalogView(service=self.service, current_profile=self.service.profiles[0])

    def test_card_paints_the_poster_over_the_genre_color(self):
        movie = self.service.movie_by_id(0)
        card = self.view._build_movie_card(movie)

        self.assertIsInstance(card.image, ft.DecorationImage)
        self.assertEqual(card.image.src, movie.poster_url)
        self.assertEqual(card.image.fit, ft.BoxFit.COVER)
        # Without internet the image never loads and the genre color shows.
        self.assertEqual(card.bgcolor, movie.get_primary_color())

    def test_card_text_sits_on_a_dark_gradient(self):
        card = self.view._build_movie_card(self.service.movie_by_id(0))

        self.assertIsInstance(card.content.gradient, ft.LinearGradient)

    def test_card_without_poster_has_no_image(self):
        from dataclasses import replace

        no_poster = replace(self.service.movie_by_id(0), poster_url=None)
        card = self.view._build_movie_card(no_poster)

        self.assertIsNone(card.image)

    def test_banner_shows_the_whole_poster_beside_the_text(self):
        # A portrait poster stretched across a wide banner only shows its top
        # strip, so the banner places it as an image at its own proportions.
        banner = self.view._build_banner()
        posters = [c for c in _flatten(banner) if isinstance(c, ft.Image)]

        self.assertEqual(len(posters), 1)
        self.assertEqual(posters[0].src, self.view.banner.current().poster_url)
        self.assertIsNone(banner.image)
        self.assertIsInstance(banner.gradient, ft.LinearGradient)

    def test_player_uses_the_poster(self):
        session = self.service.session(self.view.current_profile.id)
        session.play_now(3)

        screen = self.view._build_player()[0]

        self.assertEqual(screen.image.src, self.service.movie_by_id(3).poster_url)

    def test_the_rail_credits_tmdb(self):
        from tests.test_netflix_screens import texts

        rail_texts = texts(self.view.build().controls[0])

        self.assertTrue(any("TMDB" in (t or "") for t in rail_texts))


if __name__ == "__main__":
    unittest.main()
