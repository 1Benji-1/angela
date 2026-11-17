import flet as ft

FONT_MONO = "monospace"

# Below this page width (px) the app switches to its phone layout.
COMPACT_BREAKPOINT = 720


def safe_update(*controls: ft.Control | None) -> None:
    """Updates controls safely without failing if they are not yet mounted."""
    for c in controls:
        if c is not None:
            try:
                c.update()
            except RuntimeError:
                pass
