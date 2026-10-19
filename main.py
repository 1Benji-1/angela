import flet as ft
from views import AppView


def main(page: ft.Page):
    app = AppView(page)
    page.add(app.build())


if __name__ == "__main__":
    ft.app(target=main)
