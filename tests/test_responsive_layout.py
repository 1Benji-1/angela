import unittest

import flet as ft

from controllers.catalog_service import CatalogService
from models.movie import GENRE_MAP, GENRE_THRILLER
from views.catalog_view import CatalogView, COMPACT_BREAKPOINT
from views.profile_view import ProfileView


PHONE_WIDTH = 360
DESKTOP_WIDTH = 1280


def _flatten(control):
    """Walks a control tree and yields every control it is made of."""
    yield control
    for child in getattr(control, "controls", None) or []:
        yield from _flatten(child)
    inner = getattr(control, "content", None)
    if isinstance(inner, ft.Control):
        yield from _flatten(inner)


class TestCatalogCompactLayout(unittest.TestCase):
    """On a phone-width screen the rail gives way to a bottom navigation bar."""

    def setUp(self):
        self.service = CatalogService()
        self.view = CatalogView(service=self.service, current_profile=self.service.profiles[0])

    def test_breakpoint_splits_phone_from_desktop(self):
        self.view.set_layout(PHONE_WIDTH)
        self.assertTrue(self.view.compact)

        self.view.set_layout(DESKTOP_WIDTH)
        self.assertFalse(self.view.compact)

        self.view.set_layout(COMPACT_BREAKPOINT)
        self.assertFalse(self.view.compact, "the breakpoint itself is already wide")

    def test_unknown_width_keeps_the_desktop_layout(self):
        self.view.set_layout(None)
        self.assertFalse(self.view.compact)

    def test_compact_root_is_a_column_without_the_rail(self):
        self.view.set_layout(PHONE_WIDTH)
        root = self.view.build()

        self.assertTrue(isinstance(root, ft.Column), "compact layout stacks vertically")
        widths = [c.width for c in _flatten(root) if isinstance(c, ft.Container)]
        self.assertNotIn(232, widths, "the fixed-width rail must not appear on a phone")
        self.assertIn(self.view.section_body, root.controls)

    def test_compact_layout_keeps_theme_toggle_and_profile_switcher(self):
        self.view.set_layout(PHONE_WIDTH)
        root = self.view.build()
        controls = list(_flatten(root))

        self.assertIn(self.view.theme_btn, controls)
        labels = [c.value for c in controls if isinstance(c, ft.Text)]
        self.assertIn(self.view.current_profile.name, labels)

    def test_navigation_bar_has_the_four_sections(self):
        bar = self.view.navigation_bar

        self.assertTrue(isinstance(bar, ft.NavigationBar))
        self.assertEqual(
            [d.label for d in bar.destinations],
            ["Inicio", "Catálogo", "Mi lista", "Mis notas"],
        )

    def test_navigation_bar_switches_the_active_section(self):
        self.view.set_layout(PHONE_WIDTH)
        self.view.build()

        for index, tab_id in enumerate(("home", "catalog", "my_list", "ratings")):
            self.view.navigation_bar.selected_index = index
            self.view._on_nav_change(None)
            self.assertEqual(self.view.active_tab, tab_id)

    def test_switching_tabs_keeps_the_navigation_bar_in_sync(self):
        self.view._switch_tab("ratings")
        self.assertEqual(self.view.navigation_bar.selected_index, 3)

    def test_two_cards_fit_side_by_side_on_a_phone(self):
        self.view.set_layout(PHONE_WIDTH)
        self.view.build()

        card = self.view.container_catalog.controls[0]
        spacing = self.view.container_catalog.spacing
        self.assertLessEqual(
            2 * card.width + spacing,
            PHONE_WIDTH - 2 * self.view.page_padding,
        )

    def test_desktop_cards_keep_their_width(self):
        self.view.set_layout(DESKTOP_WIDTH)
        self.view.build()

        self.assertEqual(self.view.container_catalog.controls[0].width, 175)

    def test_detail_dialog_fits_a_phone_screen(self):
        self.view.set_layout(PHONE_WIDTH)

        self.assertLess(self.view.detail_dialog.content.width, PHONE_WIDTH)

    def test_detail_dialog_keeps_its_desktop_width(self):
        self.view.set_layout(DESKTOP_WIDTH)

        self.assertEqual(self.view.detail_dialog.content.width, 420)


class TestProfileCompactLayout(unittest.TestCase):

    def _title(self, view):
        return next(
            c for c in _flatten(view.build())
            if isinstance(c, ft.Text) and c.value == "¿Quién está viendo?"
        )

    def test_title_shrinks_on_a_phone(self):
        view = ProfileView(on_select_profile=lambda p: None)
        wide_size = self._title(view).size

        view.set_layout(PHONE_WIDTH)
        self.assertLess(self._title(view).size, wide_size)


class TestSpanishCopy(unittest.TestCase):

    def test_thriller_genre_label_is_spanish(self):
        self.assertEqual(GENRE_MAP[GENRE_THRILLER][0], "Suspenso")


if __name__ == "__main__":
    unittest.main()
