from __future__ import annotations
import asyncio, datetime, threading, random, httpx, flet as ft
from asyncio import run_coroutine_threadsafe
from typing import Callable, Any, Optional

# ================= CONFIG =================
LOGIN_N8N_URL = "http://localhost:5678/webhook/0f3e1c6d-91b4-4487-bfc6-f9cda8e97909"
REGISTER_N8N_URL = "http://localhost:5678/webhook/18e77337-71ea-44ee-a6b9-890986c9a96c"

# ================= EVENT LOOP =================
loop = asyncio.new_event_loop()

def _start_loop(lp):
    asyncio.set_event_loop(lp)
    lp.run_forever()

threading.Thread(target=_start_loop, args=(loop,), daemon=True).start()

# =============================================================================
# FUNCION BASE SEGURA PARA FINALIZAR DESDE HILO ASYNC
# =============================================================================
def _safe_finish(page: ft.Page, on_finish: Optional[Callable[[], Any]]):
    """Ejecuta on_finish() dentro del hilo principal de Flet."""
    if not on_finish:
        return
    try:
        # Ejecutar de forma síncrona dentro del hilo principal
        page.controls.clear()
        on_finish()
        page.update()
    except Exception as e:
        print("⚠️ Error ejecutando _safe_finish:", e)

# =============================================================================
# LOGIN MÉDICO EN ESPAÑOL
# =============================================================================
class LoginMedicoChatbot:
    def __init__(self, page: ft.Page, on_finish: Optional[Callable[[], Any]] = None):
        self.page = page
        self.on_finish = on_finish
        self.state = "initial"
        self.answers, self.pending_login = {}, {}
        self.list_ref, self.input_ref, self.typing_ref = ft.Ref[ft.ListView](), ft.Ref[ft.TextField](), ft.Ref[ft.Container]()
        self._speak_lock = asyncio.Lock()
        run_coroutine_threadsafe(self.start_chat(), loop)

    # -------------------------------------------------------------------------
    # UI
    # -------------------------------------------------------------------------
    def _bubble(self, sender: str, text: str) -> ft.Row:
        is_user = sender == "user"
        bg, fg = ("#4FC3F7", ft.Colors.WHITE) if is_user else ("#E6F7FF", ft.Colors.BLACK)
        cont = ft.Container(
            content=ft.Column([
                ft.Text(text, size=14, color=fg, selectable=True),
                ft.Text(datetime.datetime.now().strftime("%H:%M"), size=10, color=ft.Colors.with_opacity(0.6, fg)),
            ], spacing=3),
            bgcolor=bg, padding=ft.padding.all(10), border_radius=16,
            margin=ft.margin.only(left=60 if is_user else 8, right=8 if is_user else 60)
        )
        return ft.Row([cont], alignment=ft.MainAxisAlignment.END if is_user else ft.MainAxisAlignment.START)

    def append(self, sender, text):
        if self.list_ref.current:
            self.list_ref.current.controls.append(self._bubble(sender, text))
            self.list_ref.current.scroll_to(offset=99999, duration=200)
            self.page.update()

    def show_typing(self, show):
        if not self.list_ref.current:
            return
        if show:
            if not (self.typing_ref.current and self.typing_ref.current in self.list_ref.current.controls):
                bubble = ft.Container(
                    ref=self.typing_ref,
                    content=ft.Row([
                        ft.ProgressRing(width=16, height=16, stroke_width=2, color=ft.Colors.BLUE),
                        ft.Text("Escribiendo...", size=12, color=ft.Colors.GREY)
                    ], spacing=6),
                    padding=ft.padding.all(8)
                )
                self.list_ref.current.controls.append(bubble)
        else:
            if self.typing_ref.current and self.typing_ref.current in self.list_ref.current.controls:
                self.list_ref.current.controls.remove(self.typing_ref.current)
        self.page.update()

    async def bot_say(self, text, delay=None):
        async with self._speak_lock:
            if delay is None:
                delay = random.uniform(1.0, 1.6)
            self.show_typing(True)
            await asyncio.sleep(delay)
            self.show_typing(False)
            await asyncio.sleep(0.2)
            self.append("bot", text)

    # -------------------------------------------------------------------------
    # FLUJO DE CONVERSACIÓN
    # -------------------------------------------------------------------------
    async def start_chat(self):
        await self.bot_say("👋 Bienvenido al portal médico de VEA+.", delay=0.8)
        await self.bot_say("¿Ya tienes una cuenta? (Sí / No)")
        self.state = "have_account"

    def process_input(self, text: str):
        txt = text.strip().lower()
        if self.state == "have_account":
            if txt in {"si", "sí"}:
                self.ask_login_correo()
            elif txt == "no":
                self.ask_registration_nombre()
            else:
                run_coroutine_threadsafe(self.bot_say("Por favor responde Sí o No."), loop)
            return

        if self.state == "login_correo":
            self.pending_login["correo"] = text.strip()
            self.ask_login_password()
        elif self.state == "login_password":
            self.pending_login["password"] = text.strip()
            run_coroutine_threadsafe(self.attempt_login(**self.pending_login), loop)
        elif self.state == "reg_nombre":
            self.answers["nombre"] = text.strip()
            self.ask_registration_especialidad()
        elif self.state == "reg_especialidad":
            self.answers["especialidad"] = text.strip()
            self.ask_registration_telefono()
        elif self.state == "reg_telefono":
            self.answers["telefono"] = text.strip()
            self.ask_registration_correo()
        elif self.state == "reg_correo":
            self.answers["correo"] = text.strip()
            self.ask_registration_id_centro()
        elif self.state == "reg_id_centro":
            try:
                self.answers["id_centro"] = int(text.strip())
                self.ask_registration_password()
            except ValueError:
                run_coroutine_threadsafe(self.bot_say("El ID del centro debe ser numérico."), loop)
        elif self.state == "reg_password":
            self.answers["password"] = text.strip()
            run_coroutine_threadsafe(self.complete_registration(), loop)

    # -------------------------------------------------------------------------
    # PREGUNTAS
    # -------------------------------------------------------------------------
    def ask_login_correo(self):
        self.state = "login_correo"
        run_coroutine_threadsafe(self.bot_say("Por favor ingresa tu correo electrónico."), loop)

    def ask_login_password(self):
        self.state = "login_password"
        run_coroutine_threadsafe(self.bot_say("Ahora tu contraseña."), loop)

    def ask_registration_nombre(self):
        self.state = "reg_nombre"
        run_coroutine_threadsafe(self.bot_say("Entendido. ¿Cuál es tu nombre completo?"), loop)

    def ask_registration_especialidad(self):
        self.state = "reg_especialidad"
        run_coroutine_threadsafe(self.bot_say(f"Gracias, {self.answers['nombre']}. ¿Cuál es tu especialidad médica?"), loop)

    def ask_registration_telefono(self):
        self.state = "reg_telefono"
        run_coroutine_threadsafe(self.bot_say("Por favor ingresa tu número de teléfono."), loop)

    def ask_registration_correo(self):
        self.state = "reg_correo"
        run_coroutine_threadsafe(self.bot_say("Ahora tu correo electrónico (será tu usuario)."), loop)

    def ask_registration_id_centro(self):
        self.state = "reg_id_centro"
        run_coroutine_threadsafe(self.bot_say("Ingresa el ID de tu centro médico (solo números)."), loop)

    def ask_registration_password(self):
        self.state = "reg_password"
        run_coroutine_threadsafe(self.bot_say("Crea una contraseña segura."), loop)

    # -------------------------------------------------------------------------
    # BACKEND
    # -------------------------------------------------------------------------
    async def attempt_login(self, correo: str, password: str):
        await self.bot_say("Validando tus credenciales...")
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                r = await client.post(LOGIN_N8N_URL, json={"action": "login_medico", "correo": correo, "password": password})
                data = r.json()
            if data.get("ok"):
                await self.bot_say("✔️ Acceso concedido. ¡Bienvenido!")
                await asyncio.sleep(1)
                _safe_finish(self.page, self.on_finish)
            else:
                await self.bot_say(data.get("message", "Credenciales incorrectas."))
                await self.bot_say("¿Deseas intentar de nuevo? (Sí / No)")
                self.state = "have_account"
        except Exception as e:
            await self.bot_say(f"Error de conexión: {e}")
            self.state = "have_account"

    async def complete_registration(self):
        await self.bot_say("Procesando tu registro...")
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                r = await client.post(REGISTER_N8N_URL, json={"action": "register_medico", "data": self.answers})
                data = r.json()
            if data.get("ok"):
                await self.bot_say("✅ Registro exitoso. ¡Bienvenido a VEA+!")
                await asyncio.sleep(1)
                _safe_finish(self.page, self.on_finish)
            else:
                await self.bot_say(data.get("message", "Error desconocido."))
                self.state = "have_account"
        except Exception as e:
            await self.bot_say(f"Error en registro: {e}")
            self.state = "have_account"

    # -------------------------------------------------------------------------
    # ROOT UI
    # -------------------------------------------------------------------------
    def _send(self, e):
        text = (self.input_ref.current.value or "").strip()
        if not text:
            return
        display = "*" * len(text) if self.state in {"login_password", "reg_password"} else text
        self.append("user", display)
        self.input_ref.current.value = ""
        self.process_input(text)
        self.page.update()

    def build(self) -> ft.Control:
        lv = ft.ListView(ref=self.list_ref, expand=True, auto_scroll=True)
        input_row = ft.Row([
            ft.TextField(ref=self.input_ref, hint_text="Escribe aquí...", expand=True, on_submit=self._send),
            ft.IconButton(ft.Icons.SEND, on_click=self._send)
        ])
        return ft.Column([lv, input_row], expand=True)

# =============================================================================
# LOGIN MÉDICO EN MISKITO
# =============================================================================
class LoginMedicoChatbotMiskito(LoginMedicoChatbot):
    async def start_chat(self):
        await self.bot_say("👋 Pain nani VEA+ sika lakaia portal ra.", delay=0.8)
        await self.bot_say("Man account brisma ki? ('Ayu' / 'Apia') mâ yus.")
        self.state = "have_account"

    def ask_login_correo(self):
        self.state = "login_correo"
        run_coroutine_threadsafe(self.bot_say("Mâ manki, correo electrónico ra yus."), loop)

    def ask_login_password(self):
        self.state = "login_password"
        run_coroutine_threadsafe(self.bot_say("Naha, mâ password ra yus."), loop)

    def ask_registration_nombre(self):
        self.state = "reg_nombre"
        run_coroutine_threadsafe(self.bot_say("Mâ manki, register warkkaia. Mâ nina sut pali ki?"), loop)

    def ask_registration_especialidad(self):
        self.state = "reg_especialidad"
        run_coroutine_threadsafe(self.bot_say(f"Siksa, {self.answers['nombre']}. Mâ sika lakaia especialidad ki?"), loop)

    def ask_registration_telefono(self):
        self.state = "reg_telefono"
        run_coroutine_threadsafe(self.bot_say("Pain. Naha, mâ teléfono namba ra."), loop)

    def ask_registration_correo(self):
        self.state = "reg_correo"
        run_coroutine_threadsafe(self.bot_say("Kli takras. Mâ correo electrónico ra yus. Naha mâ username kan."), loop)

    def ask_registration_id_centro(self):
        self.state = "reg_id_centro"
        run_coroutine_threadsafe(self.bot_say("Mâ sika lakaia centro ID namba ra yus."), loop)

    def ask_registration_password(self):
        self.state = "reg_password"
        run_coroutine_threadsafe(self.bot_say("Kli, mâ password kum yus."), loop)
