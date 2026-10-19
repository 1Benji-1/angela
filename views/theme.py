import flet as ft

FONT_MONO = "monospace"


def safe_update(*controls: ft.Control | None) -> None:
    """Updates controls safely without failing if they are not yet mounted."""
    for c in controls:
        if c is not None:
            try:
                c.update()
            except RuntimeError:
                pass
