import unittest

import flet as ft

from controllers.catalog_service import CatalogService
from views.catalog_view import CatalogView


class TestCatalogViewShell(unittest.TestCase):
    """The catalog screen is a left navigation rail beside the content area.

    The rail carries the brand, the three sections stacked vertically, the theme
    toggle and the profile switcher. The content area keeps the rest of the
    width. These tests pin that shell so a redesign cannot silently drop a
    section or leave the navigation stranded in a top row.
    """

    def setUp(self):
        self.service = CatalogService()
        self.profile = self.service.profiles[0]
        self.view = CatalogView(service=self.service, current_profile=self.profile)

    def assertIsInstance(self, obj, cls, msg=None):  # noqa: N802 - unittest naming
        # Flet's __repr__ is enormous, so never let unittest dump the control.
        text = msg or f"expected {cls.__name__}, got {type(obj).__name__}"
        self.assertTrue(isinstance(obj, cls), text)

    def _flatten_text(self, control):
        """Walks a control tree collecting every text control it is made of."""
        found = []
        if isinstance(control, ft.Text):
            found.append(control)
        for child in getattr(control, "controls", None) or []:
            found.extend(self._flatten_text(child))
        inner = getattr(control, "content", None)
        if inner is not None:
            found.extend(self._flatten_text(inner))
        return found

    def test_root_is_a_row_rail_beside_content(self):
        root = self.view.build()

        self.assertIsInstance(root, ft.Row)
        self.assertEqual(len(root.controls), 2, "the rail and the content area")

    def test_rail_and_content_start_at_the_same_top_edge(self):
        root = self.view.build()

        self.assertNotEqual(
            root.vertical_alignment,
            ft.CrossAxisAlignment.CENTER,
            "a centered rail floats in the middle of the window",
        )

    def test_rail_has_a_fixed_width_and_a_vertical_stack(self):
        rail = self.view.build().controls[0]

        self.assertIsInstance(rail, ft.Container)
        self.assertIsNotNone(rail.width, "a rail without a width would collapse")
        self.assertGreaterEqual(rail.width, 180)
        self.assertIsInstance(rail.content, ft.Column)

    def test_rail_carries_the_brand(self):
        rail = self.view.build().controls[0]
        brand_labels = [text.value for text in self._flatten_text(rail)]

        self.assertIn("STREAM", brand_labels)

    def test_the_three_sections_are_stacked_in_the_rail(self):
        self.view.build()

        self.assertIsInstance(self.view.nav_tabs_column, ft.Column)
        self.assertEqual(len(self.view.nav_tabs_column.controls), 3)

    def test_navigation_is_no_longer_a_top_row(self):
        self.view.build()

        self.assertFalse(
            hasattr(self.view, "nav_tabs_row"),
            "the top navigation row should be gone, not left behind",
        )

    def test_rail_holds_the_theme_toggle_and_the_profile_switcher(self):
        rail = self.view.build().controls[0]

        self.assertIn(self.view.theme_btn, rail.content.controls)
        rail_labels = [text.value for text in self._flatten_text(rail)]
        self.assertIn(self.profile.name, rail_labels)

    def test_rail_reports_the_sparse_matrix_metrics(self):
        rail = self.view.build().controls[0]
        labels = [text.value for text in self._flatten_text(rail)]

        # 5 profiles x 15 movies with 20 rated cells, hand-computed:
        #   occupancy 20 / 75            = 26.7%
        #   dense    5 * 15 * 8          = 600 B
        #   sparse   (5 + 15) * 24 + 20 * 32 = 480 + 640 = 1120 B
        #   saving   (600 - 1120) / 600  = -86.7%
        self.assertIn("Ocupación", labels)
        self.assertIn("26.7 %", labels)
        self.assertIn("600 B", labels)
        self.assertIn("1120 B", labels)
        self.assertIn("-86.7 %", labels)

    def test_rail_explains_a_negative_saving_instead_of_burying_it(self):
        rail = self.view.build().controls[0]
        labels = [text.value for text in self._flatten_text(rail)]

        self.assertTrue(
            any("nodo" in (value or "").lower() for value in labels),
            "a loss must be explained, not just printed",
        )

    def test_each_section_button_switches_the_active_section(self):
        self.view.build()

        for tab_id in ("catalog", "recommendations", "ratings"):
            self.view._switch_tab(tab_id)
            self.assertEqual(self.view.active_tab, tab_id)
            self.assertIsInstance(
                self.view.section_body.content,
                ft.Column,
                f"{tab_id} rendered no section body",
            )

    def test_content_area_owns_the_section_body(self):
        content = self.view.build().controls[-1]

        self.assertIsInstance(content, ft.Container)
        self.assertTrue(content.expand, "the content area must take the free width")
        self.assertIs(content.content, self.view.section_body)

    def test_content_area_is_separated_from_the_rail_by_a_border(self):
        content = self.view.build().controls[-1]

        self.assertIsNotNone(content.border, "the rail needs a visible edge")
        self.assertIsNotNone(content.border.left)


if __name__ == "__main__":
    unittest.main()
