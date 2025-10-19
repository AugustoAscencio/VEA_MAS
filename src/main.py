from __future__ import annotations
import flet as ft
from estado import Estado_de_la_aplicación, ROUTES
from UI.componentes import Tokens
from UI.vistas.inicio import Vista_del_panel, Vista_del_panel_Miskito
from UI.vistas.graficos import Vista_de_gráficos
from UI.vistas.consultas import ConsultasVer, ConsultasVerMiskito
from UI.vistas.historial import HistoriaVer, HistoriaVerMiskito
from UI.vistas.prediccion import PredicciónVer, PredicciónVerMiskito
from UI.vistas.chatbot import ChatVer, ChatVerMiskito
from UI.barra_inferior import Barra_inferior
from UI.Login import LoginChatbot, LoginChatbotMiskito
from UI.vistas.psicologo import VeaAllInOne, VeaAllInOneMiskito
from UI.vistas.InformacionMinsa import MINSAInfoVerEspañol, MINSAInfoVerMiskito

# ✅ CAMBIO 1: Importa las clases para AMBOS perfiles de usuario
from UI.LoginMedicos import LoginMedicoChatbot, LoginMedicoChatbotMiskito
from UI.Pacientes import MostrarPacientes

import json

# =============================================================================
# CLASE App (Panel del Paciente - sin cambios)
# =============================================================================
class App:
    def __init__(self, page: ft.Page, lang: str = "es"):
        self.page = page
        self.state = Estado_de_la_aplicación(idioma=lang)
        self.content_ref: ft.Ref[ft.Container] = ft.Ref[ft.Container]()
        self.nav = Barra_inferior(self)
        page.title = "VEA+"
        page.theme_mode = ft.ThemeMode.LIGHT
        page.padding = 0
        page.bgcolor = Tokens.BG
        page.window_bgcolor = Tokens.BG
        page.scroll = ft.ScrollMode.AUTO
        self.content_container = ft.Container(ref=self.content_ref, expand=True)
        root = ft.Column([self._route_to_view(self.state.active_route), self.nav],
                         spacing=0, expand=True)
        self.root = root
        page.views.clear()
        page.views.append(ft.View(route="/", controls=[root], padding=0, bgcolor=Tokens.BG))
        page.update()

    def go(self, route: str):
        if route not in ROUTES:
            route = "/"
        self.state.active_route = route
        self._set_content(self._route_to_view(route))
        self.nav.refresh()

    def _set_content(self, control: ft.Control):
        self.root.controls[0] = control
        self.page.update()

    def _route_to_view(self, route: str) -> ft.Control:
        es = self.state.idioma == "es"
        if route == "/": return (Vista_del_panel if es else Vista_del_panel_Miskito)(self).build()
        if route == "/gráficos": return Vista_de_gráficos(self).build()
        if route == "/consultas": return (ConsultasVer if es else ConsultasVerMiskito)(self).build()
        if route == "/historia": return (HistoriaVer if es else HistoriaVerMiskito)(self).build()
        if route == "/predicción": return (PredicciónVer if es else PredicciónVerMiskito)(self).build()
        if route == "/chat": return (ChatVer if es else ChatVerMiskito)(self).build()
        if route == "/psicologico":
            if not hasattr(self, "psicologo_view"):
                self.psicologo_view = (VeaAllInOne if es else VeaAllInOneMiskito)(self.page)
            return self.psicologo_view.build()
        if route == "/InfoMinsa": return (MINSAInfoVerEspañol if es else MINSAInfoVerMiskito)(self).build()
        return ft.Container(ft.Text("Ruta no encontrada"), expand=True)

# =============================================================================
# LÓGICA PRINCIPAL DE LA APLICACIÓN (MODIFICADA)
# =============================================================================
def main(page: ft.Page):
    page.client_storage.clear()

    def launch_app_paciente(lang: str):
        """Lanza la aplicación principal para el PACIENTE."""
        page.controls.clear()
        App(page, lang=lang) # La clase App es el dashboard del paciente
        page.update()

    # ✅ CAMBIO 2: Crea una nueva función para lanzar la vista del MÉDICO
    def launch_app_medico():
        """Limpia la página y muestra la vista de la lista de pacientes."""
        page.controls.clear()
        
        # Centra la vista de login, pero la lista de pacientes debe empezar arriba
        page.vertical_alignment = ft.MainAxisAlignment.START
        page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        
        # Instancia y muestra la vista que importaste de UI.Pacientes
        vista_pacientes = MostrarPacientes(page)
        page.add(vista_pacientes)
        page.update()

    def show_login(lang: str, user_type: str):
        """Muestra el chatbot de login apropiado según el rol y el idioma."""
        page.controls.clear()
        
        # Asegura que la vista de login esté centrada
        page.vertical_alignment = ft.MainAxisAlignment.CENTER
        page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        
        login_instance = None

        if user_type == "paciente":
            # El login del paciente sigue llamando a la app del paciente
            on_finish_paciente = lambda: launch_app_paciente(lang)
            login_class = LoginChatbot if lang == "es" else LoginChatbotMiskito
            login_instance = login_class(page, on_finish=on_finish_paciente)
            
        else:  # user_type == "medico"
            # ✅ CAMBIO 3: El login del médico AHORA llama a la nueva función `launch_app_medico`
            on_finish_medico = launch_app_medico
            login_class = LoginMedicoChatbot if lang == "es" else LoginMedicoChatbotMiskito
            login_instance = login_class(page, on_finish=on_finish_medico)
        
        page.add(login_instance.build())
        page.update()

    def language_selector(user_type: str):
        """Muestra la pantalla de selección de idioma (sin cambios)."""
        page.bgcolor = ft.Colors.WHITE
        titulo = ft.Container(
            content=ft.Column(
                [
                    ft.Text("Seleccione su idioma / Lasi la gune", size=28, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900, text_align=ft.TextAlign.CENTER),
                    ft.Text("Español / Miskito", size=18, color=ft.Colors.BLUE_GREY_600, text_align=ft.TextAlign.CENTER)
                ],
                spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER
            ),
            padding=ft.padding.symmetric(vertical=60, horizontal=20), alignment=ft.alignment.center, expand=True
        )
        botones = ft.Row(
            [
                ft.ElevatedButton("Español", on_click=lambda _: show_login("es", user_type), height=55, width=150, bgcolor=ft.Colors.LIGHT_BLUE_100, color=ft.Colors.BLUE_900, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12))),
                ft.ElevatedButton("Misquito", on_click=lambda _: show_login("mi", user_type), height=55, width=150, bgcolor=ft.Colors.LIGHT_GREEN_100, color=ft.Colors.GREEN_900, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12)))
            ],
            alignment=ft.MainAxisAlignment.CENTER, spacing=30, expand=True
        )
        container = ft.Column([titulo, botones], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER, expand=True, spacing=50)
        page.controls.clear()
        page.add(container)
        page.update()

    def user_type_selector():
        """Pantalla para seleccionar el tipo de usuario (sin cambios)."""
        page.bgcolor = ft.Colors.WHITE
        titulo = ft.Container(
            content=ft.Column(
                [
                    ft.Text("Bienvenido a VEA+", size=32, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900, text_align=ft.TextAlign.CENTER),
                    ft.Text("Por favor, selecciona tu rol para continuar", size=18, color=ft.Colors.BLUE_GREY_600, text_align=ft.TextAlign.CENTER)
                ],
                spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER
            ),
             padding=ft.padding.symmetric(vertical=60, horizontal=20), alignment=ft.alignment.center, expand=True
        )
        
        botones = ft.Row(
            [
                ft.ElevatedButton("Soy Paciente", on_click=lambda _: language_selector("paciente"), height=60, width=180, icon=ft.Icons.PERSON_OUTLINE),
                ft.ElevatedButton("Soy Médico", on_click=lambda _: language_selector("medico"), height=60, width=180, icon=ft.Icons.MEDICAL_INFORMATION),
            ],
            alignment=ft.MainAxisAlignment.CENTER, spacing=30
        )
        container = ft.Column([titulo, botones], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER, expand=True, spacing=50)
        page.controls.clear()
        page.add(container)
        page.update()
    
    # Inicia la aplicación mostrando el selector de rol.
    user_type_selector()

if __name__ == "__main__":
    ft.app(target=main, view=ft.AppView.FLET_APP)