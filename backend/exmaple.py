import flet as ft


def main(page: ft.Page):
    page.title = 'Increment counter'
    page.vertical_alignment = ft.MainAxisAlignment.CENTER

    text_number= ft.TextField(value='0', text_align=ft.TextAlign.LEFT, width=100)

    def decrement(e: ft.ControlEvent):
        text_number.value = str(int(text_number.value) - 1)
        page.update()

    def increment(e: ft.ControlEvent):
        text_number.value = str(int(text_number.value) + 1)
        page.update()


    page.add(
        ft.Row(
            controls=[
            ft.IconButton(icon=ft.Icons.REMOVE, on_click=decrement),
            text_number,
            ft.IconButton(icon=ft.Icons.ADD, on_click=increment)
            ],

            alignment=ft.MainAxisAlignment.CENTER
        )

    )

ft.app(target=main)