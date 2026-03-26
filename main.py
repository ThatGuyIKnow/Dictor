import flet as ft

from src.ui.app import main as ui_main


def main() -> None:
    ft.app(target=ui_main)


if __name__ == "__main__":
    main()
