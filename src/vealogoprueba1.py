import flet as ft

def main(page: ft.Page):
    page.title = "Mostrar imagen centrada"
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    # Cargar la imagen desde una ruta relativa
    imagen = ft.Image(
        src="src/assets/VEAIMAGEN.png",
        width=400,
        height=400,
        fit=ft.ImageFit.CONTAIN
    )

    page.add(imagen)

ft.app(target=main)
