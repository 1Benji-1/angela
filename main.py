import flet as ft
from views import AppView


def main(page: ft.Page):
    app = AppView(page)
    page.add(app.build())


if __name__ == "__main__":
    # ft.run is the current entrypoint; ft.app() is deprecated since Flet 0.80
    # and only forwards here, but it warns on every start.
    ft.run(main)
