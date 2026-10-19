import unittest


class TestViewImportSurface(unittest.TestCase):
    """Guards the cleanup of the five legacy views.

    They were exported in `views/__init__.py` but imported nowhere: a previous
    `CatalogView` replaced them. Re-adding them silently, or breaking the
    package export surface while removing them, is what these tests catch.
    """

    LEGACY_MODULES = (
        "views.data_view",
        "views.ratings_view",
        "views.sparse_matrix_view",
        "views.bitset_view",
        "views.recommendations_view",
    )

    def test_legacy_view_modules_are_gone(self):
        for module_name in self.LEGACY_MODULES:
            with self.assertRaises(ImportError):
                __import__(module_name)

    def test_package_exports_the_live_views(self):
        import views

        for name in ("AppView", "ProfileView", "CatalogView", "theme"):
            self.assertTrue(hasattr(views, name), f"views has no {name}")

    def test_package_does_not_advertise_the_legacy_views(self):
        import views

        for name in ("DataView", "RatingsView", "SparseMatrixView", "BitsetView", "RecommendationsView"):
            self.assertFalse(hasattr(views, name), f"views still exports {name}")

    def test_live_views_construct_against_a_service(self):
        from controllers.catalog_service import CatalogService
        from views.catalog_view import CatalogView
        from views.profile_view import ProfileView

        service = CatalogService()
        profile = service.profiles[0]

        self.assertIsNotNone(CatalogView(service=service, current_profile=profile))
        self.assertIsNotNone(
            ProfileView(on_select_profile=lambda selected: None, profiles=service.profiles)
        )


if __name__ == "__main__":
    unittest.main()
