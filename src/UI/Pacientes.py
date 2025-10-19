import flet as ft
from typing import List, Dict, Optional
import json
import time
import os

# Alias explícito: usar Colors (no ft.Colors) para evitar confusión.
Colors = ft.Colors

# =====================
# Clase principal: MostrarPacientes
# - Mantiene compatibilidad con la versión original
# - Añade notas, herramientas gráficas (simuladas), export/import, búsqueda,
#   filtros, ordenamiento, edición rápida y varias utilidades de UX
# - Todo contenido, datos y comportamiento están encapsulados en la clase
# =====================

class MostrarPacientes(ft.Column):
    """Componente visual que lista pacientes y proporciona herramientas para
    que el médico pueda contactarlos, dejar notas y usar utilidades gráficas.

    Diseño y requisitos:
        - Mantener nombre de clase: MostrarPacientes
        - Debe ser importable desde otro archivo main
        - Usar Colors como alias para ft.Colors
        - No depende de ejecutar la app en este archivo
        - Interfaz pensada en Android: controles grandes, táctiles, layouts adaptativos
    """

    def __init__(self, page: ft.Page, pacientes: Optional[List[Dict]] = None):
        super().__init__()
        self.page = page
        self.pacientes = pacientes or self._generar_pacientes_simulados()
        self.list_view_ref = ft.Ref[ft.ListView]()

        # Estado interno
        self.selected_patient: Optional[Dict] = None
        self.notes_store: Dict[str, List[Dict]] = {}  # key: patient name -> list of notes
        self.filters = {
            "query": "",
            "sort_by": "nombre",
            "favorites_only": False,
        }
        self.view_mode = "cards"  # or 'compact' or 'table'
        self.dark_mode = False
        self.search_field = ft.Ref[ft.TextField]()
        self.notes_field = ft.Ref[ft.TextField]()
        self.notes_list_ref = ft.Ref[ft.ListView]()
        self._ensure_notes_keys()

        # Estilos reutilizables
        self._styles = self._get_styles()

        # Contenido de la columna
        self.controls = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text("👥 Panel de Pacientes - VEA+", size=20, weight="bold", color=Colors.BLUE_700),
                    ft.Row(
                        controls=[
                            ft.IconButton(ft.Icons.CREATE_NEW_FOLDER, tooltip="Exportar notas", on_click=self._export_all_notes),
                            ft.IconButton(ft.Icons.UPLOAD_FILE, tooltip="Importar notas (JSON)", on_click=self._import_notes_dialog),
                            ft.IconButton(ft.Icons.DARK_MODE, tooltip="Alternar tema", on_click=self._toggle_theme),
                        ],
                    ),
                ],
            ),
            ft.Row(
                controls=[
                    ft.TextField(ref=self.search_field, hint_text="Buscar paciente por nombre, correo o teléfono...", expand=True, on_change=self._on_search_change),
                    ft.Dropdown(
                        width=180,
                        value="nombre",
                        options=[
                            ft.dropdown.Option("nombre", "Nombre"),
                            ft.dropdown.Option("correo", "Correo"),
                            ft.dropdown.Option("telefono", "Teléfono"),
                        ],
                        on_change=self._on_sort_change,
                    ),
                    ft.Switch(label="Favoritos", value=False, on_change=self._on_fav_switch)
                ]
            ),
            ft.Divider(thickness=1),
            self._crear_lista(),
            ft.Divider(thickness=1),
            self._panel_inferior(),
        ]

        # Layout y estilo de la columna
        self.scroll = ft.ScrollMode.AUTO
        self.expand = True
        self.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        self.spacing = 12

    # -------------------------------------------------
    # Datos de ejemplo
    def _generar_pacientes_simulados(self) -> List[Dict]:
        """Genera datos estáticos de ejemplo con campos extendidos."""
        datos = [
            {"id": "p1", "nombre": "Juan Pérez", "correo": "juanperez@gmail.com", "telefono": "8888-1234", "edad": 34, "sexo": "M", "favorite": False},
            {"id": "p2", "nombre": "María López", "correo": "mlopez@hotmail.com", "telefono": "8877-9988", "edad": 29, "sexo": "F", "favorite": True},
            {"id": "p3", "nombre": "Carlos Ruiz", "correo": "carlosruiz@gmail.com", "telefono": "8765-4321", "edad": 45, "sexo": "M", "favorite": False},
            {"id": "p4", "nombre": "Ana Castillo", "correo": "anacastillo@yahoo.com", "telefono": "8523-1479", "edad": 50, "sexo": "F", "favorite": False},
            {"id": "p5", "nombre": "José Martínez", "correo": "jmartinez@gmail.com", "telefono": "8899-6543", "edad": 61, "sexo": "M", "favorite": True},
            {"id": "p6", "nombre": "Sofía Gómez", "correo": "sofia.gomez@outlook.com", "telefono": "8700-1122", "edad": 22, "sexo": "F", "favorite": False},
            {"id": "p7", "nombre": "Pedro Ramírez", "correo": "pedroramirez@gmail.com", "telefono": "8654-7890", "edad": 38, "sexo": "M", "favorite": False},
            {"id": "p8", "nombre": "Daniela Vargas", "correo": "danielav@hotmail.com", "telefono": "8555-6677", "edad": 31, "sexo": "F", "favorite": False},
            {"id": "p9", "nombre": "Luis Torres", "correo": "luis.torres@gmail.com", "telefono": "8999-4455", "edad": 47, "sexo": "M", "favorite": False},
            {"id": "p10", "nombre": "Marta Sánchez", "correo": "marta.sanchez@gmail.com", "telefono": "8777-3344", "edad": 55, "sexo": "F", "favorite": True},
        ]
        return datos

    def _ensure_notes_keys(self):
        for p in self.pacientes:
            if p["id"] not in self.notes_store:
                self.notes_store[p["id"]] = []

    # -------------------------------------------------
    # Estilos
    def _get_styles(self):
        return {
            "primary_color": Colors.BLUE_700,
            "accent": Colors.TEAL_400,
            "card_bg": Colors.WHITE,
            "muted": Colors.GREY_600,
            "danger": Colors.RED_600,
        }

    # -------------------------------------------------
    # Búsqueda y filtros
    def _on_search_change(self, e: ft.ControlEvent):
        self.filters["query"] = self.search_field.current.value or ""
        self._refresh_list()

    def _on_sort_change(self, e: ft.ControlEvent):
        self.filters["sort_by"] = e.control.value
        self._refresh_list()

    def _on_fav_switch(self, e: ft.ControlEvent):
        self.filters["favorites_only"] = e.control.value
        self._refresh_list()

    # -------------------------------------------------
    # Lista de pacientes (compatibilidad con la clase original)
    def _crear_lista(self) -> ft.ListView:
        lista = ft.ListView(
            ref=self.list_view_ref,
            expand=True,
            spacing=12,
            padding=ft.padding.symmetric(horizontal=12, vertical=6),
            auto_scroll=False,
        )
        # Llenado inicial
        for p in self._filtrar_y_ordenar(self.pacientes):
            lista.controls.append(self._crear_card_de_paciente(p))
        return lista

    def _filtrar_y_ordenar(self, lista: List[Dict]) -> List[Dict]:
        q = (self.filters.get("query") or "").lower()
        favorites_only = self.filters.get("favorites_only", False)
        sort_by = self.filters.get("sort_by", "nombre")

        resultado = []
        for p in lista:
            text = f"{p['nombre']} {p['correo']} {p['telefono']}".lower()
            if q and q not in text:
                continue
            if favorites_only and not p.get("favorite", False):
                continue
            resultado.append(p)

        resultado.sort(key=lambda x: x.get(sort_by) or "")
        return resultado

    def _crear_card_de_paciente(self, p: Dict) -> ft.Card:
        # Elementos reutilizables
        fav_icon = ft.Icons.FAVORITE if p.get("favorite") else ft.Icons.FAVORITE_BORDER
        card = ft.Card(
            content=ft.Container(
                padding=12,
                border_radius=12,
                bgcolor=self._styles["card_bg"],
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Column(
                            spacing=4,
                            controls=[
                                ft.Text(p["nombre"], size=16, weight="bold", color=Colors.BLUE_900),
                                ft.Text(f"📧 {p['correo']}", size=12, color=Colors.GREY_600),
                                ft.Text(f"📞 {p['telefono']}", size=12, color=Colors.GREY_600),
                                ft.Row(
                                    spacing=8,
                                    controls=[
                                        ft.Text(f"Edad: {p.get('edad', '?')}", size=11, color=Colors.GREY_600),
                                        ft.Text(f"Sexo: {p.get('sexo', '?')}", size=11, color=Colors.GREY_600),
                                    ]
                                ),
                            ],
                        ),
                        ft.Row(
                            controls=[
                                ft.IconButton(icon=fav_icon, tooltip="Marcar favorito", on_click=lambda e, pid=p['id']: self._toggle_favorite(pid)),
                                ft.ElevatedButton(text="Contactar", icon=ft.Icons.CHAT, height=42, on_click=lambda e, n=p['nombre'], pid=p['id']: self.contactar_paciente(n, pid)),
                            ],
                        ),
                    ],
                ),
            ),
        )
        return card

    # -------------------------------------------------
    # Actualización de lista (redibujo)
    def _refresh_list(self):
        lv = self.list_view_ref.current
        if not lv:
            return
        lv.controls.clear()
        for p in self._filtrar_y_ordenar(self.pacientes):
            lv.controls.append(self._crear_card_de_paciente(p))
        self.page.update()

    # -------------------------------------------------
    # Funcionalidad: marcar favorito
    def _toggle_favorite(self, patient_id: str):
        for p in self.pacientes:
            if p["id"] == patient_id:
                p["favorite"] = not p.get("favorite", False)
                break
        self._refresh_list()

    # -------------------------------------------------
    # Contacto con paciente (extendido)
    def contactar_paciente(self, nombre: str, patient_id: Optional[str] = None):
        """Abre un diálogo con varias acciones: Mensaje rápido, Notas, Herramientas gráficas."""
        self.selected_patient = self._get_patient_by_id(patient_id) if patient_id else self._get_patient_by_name(nombre)
        if not self.selected_patient:
            self._snack("Paciente no encontrado.")
            return

        # Diálogo: tres pestañas (Conversación simulada / Notas / Gráficas)
        tabs = ft.Tabs(
            selected_index=0,
            tabs=[
                ft.Tab(text="Mensaje", content=self._contact_tab()),
                ft.Tab(text="Notas", content=self._notes_tab()),
                ft.Tab(text="Gráficas", content=self._graphics_tab()),
            ],
            expand=True,
        )

        dlg = ft.AlertDialog(
            content=ft.Container(width=720, height=520, content=tabs),
            actions=[ft.TextButton("Cerrar", on_click=lambda e: self.page.close(dlg))],
        )
        self.page.dialog = dlg
        dlg.open = True
        self.page.update()

    def _contact_tab(self) -> ft.Column:
        """Simula una conversación con opciones de mensaje rápido y registro de 'llamada'."""
        # Mensajes simulados (lista temporal)
        conv_list = ft.ListView(expand=True, spacing=6, padding=ft.padding.symmetric(8, 6))
        conv_list.controls.append(ft.Text("-- Conversación (simulada) --", italic=True, size=12, color=Colors.GREY_600))

        texto_ref = ft.Ref[ft.TextField]()
        send_btn = ft.ElevatedButton(text="Enviar", on_click=lambda e: self._send_quick_message(texto_ref))

        return ft.Column(spacing=8, controls=[
            conv_list,
            ft.Row(controls=[ft.TextField(ref=texto_ref, expand=True, hint_text="Escribe un mensaje rápido..."), send_btn])
        ], expand=True)

    def _send_quick_message(self, texto_ref: ft.Ref[ft.TextField]):
        msg = texto_ref.current.value if texto_ref.current else ""
        if not msg:
            self._snack("Escribe algo antes de enviar.")
            return
        # Simular envío y registro de nota breve
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        note = {"timestamp": timestamp, "author": "Doctor", "content": f"Mensaje rápido: {msg}"}
        pid = self.selected_patient.get("id")
        self.notes_store.setdefault(pid, []).append(note)
        texto_ref.current.value = ""
        self._snack("Mensaje enviado y guardado como nota.")
        self.page.update()

    # -------------------------------------------------
    # Notas: agregar, editar, borrar
    def _notes_tab(self) -> ft.Column:
        pid = self.selected_patient.get("id")
        notes_lv = ft.ListView(ref=self.notes_list_ref, expand=True, spacing=6, padding=6)
        for n in self.notes_store.get(pid, []):
            notes_lv.controls.append(self._crear_nota_item(n, pid))

        self.notes_field = ft.Ref[ft.TextField]()
        add_btn = ft.ElevatedButton(text="Agregar nota", on_click=lambda e: self._agregar_nota(pid))

        return ft.Column(spacing=8, controls=[
            ft.Row(controls=[ft.Text(f"Notas de {self.selected_patient.get('nombre')}", weight="bold"), ft.IconButton(ft.Icons.FILE_DOWNLOAD, tooltip="Exportar notas de este paciente", on_click=lambda e: self._export_notes_of_patient(pid))]),
            notes_lv,
            ft.Row(controls=[ft.TextField(ref=self.notes_field, expand=True, hint_text="Escribe una nota clínica..."), add_btn]),
        ], expand=True)

    def _crear_nota_item(self, nota: Dict, pid: str) -> ft.Card:
        c = ft.Card(content=ft.Container(padding=8, content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
            ft.Column(controls=[ft.Text(nota.get("timestamp"), size=11, color=Colors.GREY_600), ft.Text(nota.get("content"), size=13)]),
            ft.Row(controls=[
                ft.IconButton(ft.Icons.EDIT, tooltip="Editar", on_click=lambda e, n=nota, p=pid: self._editar_nota_dialog(p, n)),
                ft.IconButton(ft.Icons.DELETE, tooltip="Eliminar", on_click=lambda e, n=nota, p=pid: self._eliminar_nota(p, n)),
            ])
        ])))
        return c

    def _agregar_nota(self, pid: str):
        text = self.notes_field.current.value if self.notes_field.current else ""
        if not text.strip():
            self._snack("La nota está vacía.")
            return
        nota = {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S"), "author": "Doctor", "content": text.strip()}
        self.notes_store.setdefault(pid, []).append(nota)
        # refrescar panel de notas
        self._refresh_notes_list(pid)
        self._snack("Nota añadida.")

    def _refresh_notes_list(self, pid: str):
        lv = self.notes_list_ref.current
        if not lv:
            return
        lv.controls.clear()
        for n in self.notes_store.get(pid, []):
            lv.controls.append(self._crear_nota_item(n, pid))
        # También actualizar la lista principal por si hay vistas que muestren conteos
        self._refresh_list()
        self.page.update()

    def _editar_nota_dialog(self, pid: str, nota: Dict):
        tf = ft.TextField(value=nota.get("content", ""), multiline=True)
        dlg = ft.AlertDialog(
            title=ft.Text("Editar nota"),
            content=tf,
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self.page.close(dlg)),
                ft.TextButton("Guardar", on_click=lambda e: self._guardar_edicion_nota(dlg, pid, nota, tf))
            ],
        )
        self.page.dialog = dlg
        dlg.open = True
        self.page.update()

    def _guardar_edicion_nota(self, dlg: ft.AlertDialog, pid: str, nota: Dict, tf: ft.TextField):
        nota["content"] = tf.value
        self.page.close(dlg)
        self._refresh_notes_list(pid)
        self._snack("Nota actualizada.")

    def _eliminar_nota(self, pid: str, nota: Dict):
        self.notes_store[pid] = [n for n in self.notes_store.get(pid, []) if n != nota]
        self._refresh_notes_list(pid)
        self._snack("Nota eliminada.")

    # -------------------------------------------------
    # Gráficas y herramientas visuales (simuladas y táctiles)
    def _graphics_tab(self) -> ft.Column:
        """Panel con herramientas para monitoreo rápido: signos vitales simulados,
        gráficos sparkline representados como texto, recordatorios y calculadoras simples.
        """
        # Generar datos simulados
        vitals = self._generate_simulated_vitals()

        # Sparkline como texto (usamos bloques unicode para simple visual)
        sparkline = self._sparkline_text(vitals["heart_rate"])

        # Crear controles interactivos
        hr_label = ft.Text(f"Frecuencia cardiaca (últimos 10): {vitals['heart_rate']}")
        hr_spark = ft.Text(sparkline, selectable=False)

        # Slider interactivo para simular actualizar vitals
        slider = ft.Slider(min=50, max=140, divisions=90, label="Simular HR", value=80, on_change=lambda e: self._simulate_hr_change(e, hr_label, hr_spark))

        # Pequeña calculadora de IMC
        peso = ft.TextField(label="Peso (kg)", width=120)
        altura = ft.TextField(label="Altura (m)", width=120)
        imc_btn = ft.ElevatedButton(text="Calcular IMC", on_click=lambda e: self._calcular_imc(peso.value, altura.value))

        # Recordatorio rápido (crear horario)
        reminder_time = ft.TextField(label="Recordatorio (hh:mm)", width=120, hint_text="08:30")
        reminder_btn = ft.ElevatedButton(text="Crear recordatorio", on_click=lambda e: self._create_reminder(reminder_time.value))

        return ft.Column(spacing=10, controls=[
            ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Monitor rápido de signos vitales", weight="bold"), ft.IconButton(ft.Icons.REFRESH, on_click=lambda e: self._refresh_graphics(hr_label, hr_spark))]),
            hr_label,
            hr_spark,
            slider,
            ft.Row(controls=[peso, altura, imc_btn]),
            ft.Row(controls=[reminder_time, reminder_btn]),
        ], expand=True)

    def _generate_simulated_vitals(self) -> Dict[str, List[int]]:
        # Genera listas pequeñas de ejemplo
        import random
        hr = [random.randint(60, 95) for _ in range(10)]
        syst = [random.randint(110, 140) for _ in range(10)]
        dias = [random.randint(70, 95) for _ in range(10)]
        return {"heart_rate": hr, "systolic": syst, "diastolic": dias}

    def _sparkline_text(self, numbers: List[int]) -> str:
        """Crea una representación tipo sparkline usando bloques unicode.
        Esto evita depender de librerías gráficas externas y funciona bien en Android.
        """
        blocks = "▁▂▃▄▅▆▇█"
        if not numbers:
            return ""
        mn = min(numbers)
        mx = max(numbers)
        if mx == mn:
            return "".join([blocks[0] for _ in numbers])
        res = []
        for n in numbers:
            idx = int((n - mn) / (mx - mn) * (len(blocks) - 1))
            res.append(blocks[idx])
        return "".join(res)

    def _simulate_hr_change(self, e: ft.ControlEvent, hr_label: ft.Text, hr_spark: ft.Text):
        val = int(e.control.value)
        # convertir sparkline a lista, agregar valor y recalc
        lst_text = hr_spark.value
        # reconstruir lista simple a partir del texto no es fiable; generamos nueva simulación
        import random
        new_list = [max(50, min(140, val + random.randint(-6, 6))) for _ in range(10)]
        hr_label.value = f"Frecuencia cardiaca (últimos 10): {new_list}"
        hr_spark.value = self._sparkline_text(new_list)
        self.page.update()

    def _calcular_imc(self, peso: str, altura: str):
        try:
            p = float(peso)
            a = float(altura)
            imc = p / (a * a)
            self._snack(f"IMC = {imc:.1f}")
        except Exception:
            self._snack("Valores de peso/altura inválidos.")

    def _create_reminder(self, hhmm: str):
        # Validar formato simple
        if not hhmm or ":" not in hhmm:
            self._snack("Formato inválido. Usa hh:mm")
            return
        self._snack(f"Recordatorio creado para {hhmm} (simulado)")

    def _refresh_graphics(self, hr_label: ft.Text, hr_spark: ft.Text):
        vit = self._generate_simulated_vitals()
        hr_label.value = f"Frecuencia cardiaca (últimos 10): {vit['heart_rate']}"
        hr_spark.value = self._sparkline_text(vit['heart_rate'])
        self.page.update()

    # -------------------------------------------------
    # Utilidades: obtener paciente por id o nombre
    def _get_patient_by_id(self, pid: str) -> Optional[Dict]:
        for p in self.pacientes:
            if p["id"] == pid:
                return p
        return None

    def _get_patient_by_name(self, name: str) -> Optional[Dict]:
        for p in self.pacientes:
            if p["nombre"] == name:
                return p
        return None

    # -------------------------------------------------
    # Export/Import de notas (JSON)
    def _export_all_notes(self, e: Optional[ft.ControlEvent] = None):
        # Construir estructura exportable
        export = {pid: notes for pid, notes in self.notes_store.items()}
        data = json.dumps(export, indent=2, ensure_ascii=False)
        # Guardar en archivos locales accesibles en Android/PC
        filename = f"vea_notes_export_{int(time.time())}.json"
        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(data)
            self._snack(f"Notas exportadas: {os.path.abspath(filename)}")
        except Exception as ex:
            self._snack(f"Error al exportar: {ex}")

    def _export_notes_of_patient(self, pid: str):
        data = json.dumps({pid: self.notes_store.get(pid, [])}, indent=2, ensure_ascii=False)
        filename = f"vea_notes_{pid}_{int(time.time())}.json"
        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(data)
            self._snack(f"Notas de paciente exportadas: {os.path.abspath(filename)}")
        except Exception as ex:
            self._snack(f"Error al exportar: {ex}")

    def _import_notes_dialog(self, e: Optional[ft.ControlEvent] = None):
        tf = ft.TextField(label="Pega aquí el JSON de notas...", multiline=True, width=600, height=260)
        dlg = ft.AlertDialog(title=ft.Text("Importar notas (JSON)"), content=tf, actions=[ft.TextButton("Cancelar", on_click=lambda ev: self.page.close(dlg)), ft.TextButton("Importar", on_click=lambda ev: self._import_notes_from_text(tf.value, dlg))])
        self.page.dialog = dlg
        dlg.open = True
        self.page.update()

    def _import_notes_from_text(self, text: str, dlg: ft.AlertDialog):
        try:
            obj = json.loads(text)
            if not isinstance(obj, dict):
                raise ValueError("Formato JSON inválido")
            # Mezclar con notas existentes
            for pid, notes in obj.items():
                if not isinstance(notes, list):
                    continue
                self.notes_store.setdefault(pid, []).extend(notes)
            self.page.close(dlg)
            self._snack("Notas importadas correctamente.")
            self._refresh_list()
        except Exception as ex:
            self._snack(f"Error importando JSON: {ex}")

    # -------------------------------------------------
    # Panel inferior con acciones globales y ayuda
    # def _panel_inferior(self) -> ft.Container:
    #     return ft.Container(
    #         padding=ft.padding.symmetric(8, 6),
    #         content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
    #             ft.Text("Herramientas clínicas rápidas", weight="bold"),
    #             ft.Row(controls=[
    #                 ft.ElevatedButton(text="Añadir paciente", icon=ft.Icons.PERSON_ADD, on_click=self._add_patient_dialog),
    #                 ft.ElevatedButton(text="Exportar notas", icon=ft.Icons.FILE_DOWNLOAD, on_click=self._export_all_notes),
    #             ])
    #         ])
    #     )
    def _panel_inferior(self) -> ft.Container:
        return ft.Container(
            padding=ft.padding.symmetric(8, 6),
            content=ft.Column(
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    ft.Text("Herramientas clínicas rápidas", weight="bold"),
                    ft.Row(
                        spacing=10,
                        wrap=True,
                        alignment=ft.MainAxisAlignment.START,
                        controls=[
                            ft.ElevatedButton(
                                text="Añadir paciente",
                                icon=ft.Icons.PERSON_ADD,
                                on_click=self._add_patient_dialog
                            ),
                            ft.ElevatedButton(
                                text="Exportar notas",
                                icon=ft.Icons.FILE_DOWNLOAD,
                                on_click=self._export_all_notes
                            ),
                        ],
                    ),
                ],
            ),
        )

    # -------------------------------------------------
    # Añadir paciente (diálogo)
    def _add_patient_dialog(self, e: Optional[ft.ControlEvent] = None):
        nombre = ft.TextField(label="Nombre completo")
        correo = ft.TextField(label="Correo electrónico")
        telefono = ft.TextField(label="Teléfono")
        edad = ft.TextField(label="Edad")
        sexo = ft.Dropdown(options=[ft.dropdown.Option("M", "M"), ft.dropdown.Option("F", "F")], value="M")
        dlg = ft.AlertDialog(title=ft.Text("Agregar nuevo paciente"), content=ft.Column(controls=[nombre, correo, telefono, edad, sexo]), actions=[ft.TextButton("Cancelar", on_click=lambda ev: self.page.close(dlg)), ft.TextButton("Agregar", on_click=lambda ev: self._agregar_paciente_from_fields(nombre, correo, telefono, edad, sexo, dlg))])
        self.page.dialog = dlg
        dlg.open = True
        self.page.update()

    def _agregar_paciente_from_fields(self, nombre, correo, telefono, edad, sexo, dlg):
        try:
            edad_v = int(edad.value)
        except Exception:
            edad_v = None
        pid = f"p{int(time.time())}"
        nuevo = {"id": pid, "nombre": nombre.value, "correo": correo.value, "telefono": telefono.value, "edad": edad_v, "sexo": sexo.value, "favorite": False}
        self.pacientes.append(nuevo)
        self.notes_store[pid] = []
        self.page.close(dlg)
        self._refresh_list()
        self._snack("Paciente agregado.")

    # -------------------------------------------------
    # Notificaciones / Snack bar
    def _snack(self, text: str):
        self.page.snack_bar = ft.SnackBar(ft.Text(text))
        self.page.snack_bar.open = True
        self.page.update()

    # -------------------------------------------------
    # Tema
    def _toggle_theme(self, e: Optional[ft.ControlEvent] = None):
        self.dark_mode = not self.dark_mode
        # Ajusta colores básicos
        if self.dark_mode:
            self._styles["card_bg"] = Colors.GREY_900
            self._styles["muted"] = Colors.GREY_300
        else:
            self._styles["card_bg"] = Colors.WHITE
            self._styles["muted"] = Colors.GREY_600
        self._refresh_list()

    # -------------------------------------------------
    # Exportar notas con diálogo (compatibilidad táctil)
    def _export_all_notes_dialog(self, e: Optional[ft.ControlEvent] = None):
        # Alternativa: ofrecer copiar al portapapeles
        dlg = ft.AlertDialog(title=ft.Text("Exportar notas"), content=ft.Text("¿Deseas exportar las notas a archivo local?"), actions=[ft.TextButton("Cancelar", on_click=lambda ev: self.page.close(dlg)), ft.TextButton("Exportar", on_click=self._export_all_notes)])
        self.page.dialog = dlg
        dlg.open = True
        self.page.update()

    # -------------------------------------------------
    # Helper: snack con error
    def _snack_error(self, text: str):
        self.page.snack_bar = ft.SnackBar(ft.Text(text), bgcolor=Colors.RED_600)
        self.page.snack_bar.open = True
        self.page.update()

# End of class MostrarPacientes

# NOTA: Este archivo está pensado para importarse desde otro módulo que ejecuta ft.app(target=main)
# Ejemplo de uso (en otro archivo main.py):
#
# from mostrar_pacientes_enhanced import MostrarPacientes
# import flet as ft
#
# def main(page: ft.Page):
#     page.title = "Panel de Pacientes - VEA+"
#     view = MostrarPacientes(page)
#     page.add(view)

# ft.app(target=main)

# =====================
# Fin del archivo
# =====================
