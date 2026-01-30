import flet as ft
import database
import datetime
import urllib.parse
from style_system import StyleSystem

class MarketingView(ft.Container):
    def __init__(self, page: ft.Page, brand_color=StyleSystem.PRIMARY):
        super().__init__(expand=True)
        self.page_ref = page
        self.brand_color = brand_color
        
        # --- TAB CONTROLS ---
        self.tabs = ft.Tabs(
            selected_index=0,
            animation_duration=300,
            tabs=[
                ft.Tab(text="Promociones", icon=ft.Icons.LOCAL_OFFER),
                ft.Tab(text="Fidelización (WhatsApp)", icon=ft.Icons.CHAT),
            ],
            on_change=self.cambiar_tab
        )
        
        # --- PROMOCIONES UI ---
        self.tabla_promos = ft.DataTable(
            heading_row_color=ft.Colors.BLUE_GREY_50,
            columns=[
                ft.DataColumn(ft.Text("Nombre", weight="bold")),
                ft.DataColumn(ft.Text("Tipo", weight="bold")),
                ft.DataColumn(ft.Text("Valor", weight="bold")),
                ft.DataColumn(ft.Text("Vigencia", weight="bold")),
                ft.DataColumn(ft.Text("Estado", weight="bold")),
                ft.DataColumn(ft.Text("Acciones", weight="bold")),
            ],
            rows=[]
        )
        
        # --- WHATSAPP UI ---
        self.txt_mensaje = ft.TextField(
            label="Mensaje de Marketing",
            multiline=True,
            min_lines=3,
            max_lines=5,
            hint_text="¡Hola! Te escribimos de ModaSoft para contarte que...",
            border_radius=12
        )
        self.lista_clientes = ft.ListView(expand=True, spacing=10)
        
        self.setup_ui()
        self.cargar_promos()

    def setup_ui(self):
        # Header
        header = ft.Row([
            ft.Icon(ft.Icons.CAMPAIGN, color=StyleSystem.PRIMARY, size=30),
            ft.Text("Marketing y Fidelización", size=24, weight="bold", color=StyleSystem.PRIMARY_DARK),
        ], alignment="start")
        
        # Panel de Promociones
        btn_nueva_promo = ft.ElevatedButton(
            "NUEVA PROMOCIÓN",
            icon=ft.Icons.ADD,
            on_click=self.abrir_dialogo_promo,
            bgcolor=StyleSystem.SUCCESS,
            color="white",
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10))
        )
        
        self.panel_promos = ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Text("Ofertas y Descuentos Activos", size=18, weight="w600"),
                    ft.Container(expand=True),
                    btn_nueva_promo
                ]),
                ft.Container(
                    content=ft.Column([self.tabla_promos], scroll=ft.ScrollMode.ALWAYS),
                    expand=True,
                    bgcolor=ft.Colors.WHITE,
                    border_radius=15,
                    border=ft.border.all(1, ft.Colors.BLUE_GREY_100),
                    padding=10
                )
            ], spacing=15),
            visible=True,
            expand=True
        )
        
        # Panel de WhatsApp
        self.panel_whatsapp = ft.Container(
            content=ft.Column([
                ft.Text("Envío Masivo de Mensajes (CRM)", size=18, weight="w600"),
                ft.Row([
                    ft.Container(
                        content=ft.Column([
                            ft.Text("1. Escribe el mensaje", weight="bold"),
                            self.txt_mensaje,
                            ft.Text("Tips: Usa el nombre del cliente para más impacto.", size=11, italic=True, color=ft.Colors.BLUE_GREY_400),
                        ], spacing=10),
                        expand=1,
                        bgcolor=ft.Colors.WHITE,
                        padding=20,
                        border_radius=15,
                        border=ft.border.all(1, ft.Colors.BLUE_GREY_100)
                    ),
                    ft.Container(
                        content=ft.Column([
                            ft.Text("2. Selecciona Clientes", weight="bold"),
                            ft.Row([
                                ft.TextField(label="Buscar cliente...", expand=True, on_change=self.buscar_clientes_wa),
                                ft.IconButton(ft.Icons.REFRESH, on_click=lambda _: self.cargar_clientes_wa())
                            ]),
                            ft.Container(content=self.lista_clientes, expand=True)
                        ], spacing=10),
                        expand=1,
                        bgcolor=ft.Colors.WHITE,
                        padding=20,
                        border_radius=15,
                        border=ft.border.all(1, ft.Colors.BLUE_GREY_100)
                    )
                ], expand=True, spacing=20)
            ], spacing=15),
            visible=False,
            expand=True
        )
        
        self.content = ft.Container(
            content=ft.Column([
                header,
                self.tabs,
                ft.Container(height=10),
                self.panel_promos,
                self.panel_whatsapp
            ], spacing=10),
            padding=30
        )

    def cambiar_tab(self, e):
        idx = self.tabs.selected_index
        self.panel_promos.visible = (idx == 0)
        self.panel_whatsapp.visible = (idx == 1)
        if idx == 1: self.cargar_clientes_wa()
        if self.page: self.update()

    # --- LÓGICA DE PROMOCIONES ---
    def cargar_promos(self):
        promos = database.obtener_promociones()
        self.tabla_promos.rows.clear()
        for p in promos:
            vigencia = f"{p['fecha_inicio']} al {p['fecha_fin']}"
            tipo_label = "2x1" if p['tipo'] == "2x1" else f"{p['tipo']} ({p['valor']})"
            
            status_color = ft.Colors.GREEN_600 if p['estado'] == 'Activo' else ft.Colors.RED_600
            
            self.tabla_promos.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(p['nombre'], weight="bold")),
                    ft.DataCell(ft.Text(p['tipo'])),
                    ft.DataCell(ft.Text(p['valor'] if p['tipo'] != '2x1' else "N/A")),
                    ft.DataCell(ft.Text(vigencia, size=12)),
                    ft.DataCell(ft.Container(
                        content=ft.Text(p['estado'], color="white", size=10, weight="bold"),
                        bgcolor=status_color, padding=ft.padding.symmetric(horizontal=8, vertical=2),
                        border_radius=10
                    )),
                    ft.DataCell(ft.Row([
                        ft.IconButton(ft.Icons.DELETE_OUTLINE, icon_color=ft.Colors.RED_400, on_click=lambda _, pid=p['id']: self.borrar_promo(pid))
                    ]))
                ])
            )
        if self.page: self.update()

    def abrir_dialogo_promo(self, e):
        self.txt_nombre_p = ft.TextField(label="Nombre de la Promo", hint_text="Ej: Especial Verano", border_radius=10, bgcolor=ft.Colors.GREY_50)
        
        self.dd_tipo_p = ft.Dropdown(
            label="Tipo",
            options=[
                ft.dropdown.Option("Porcentaje", "Porcentaje (%)"),
                ft.dropdown.Option("Monto Fijo", "Monto Fijo (₲)"),
                ft.dropdown.Option("2x1", "2x1"),
            ],
            value="Porcentaje",
            border_radius=10,
            expand=2
        )
        self.txt_valor_p = ft.TextField(label="Valor", value="0", border_radius=10, expand=1, text_align="right")
        
        self.dd_alcance = ft.Dropdown(
            label="Aplicar a",
            options=[
                ft.dropdown.Option("Global", "Todo el Inventario"),
                ft.dropdown.Option("Categoria", "Una Categoría específica"),
                ft.dropdown.Option("Producto", "Un Producto específico"),
            ],
            value="Global",
            on_change=self.cambiar_alcance_promo,
            border_radius=10
        )
        
        # Selectores dinámicos
        self.dd_categorias_p = ft.Dropdown(label="Seleccionar Categoría", visible=False, border_radius=10)
        self.txt_buscar_prod = ft.TextField(
            label="Buscar Producto (Nombre o Código)", 
            hint_text="Escribí para filtrar...",
            prefix_icon=ft.Icons.SEARCH,
            visible=False,
            border_radius=10,
            on_change=self.filtrar_productos_promo,
            on_submit=self.seleccionar_por_codigo_promo
        )
        self.dd_productos_p = ft.Dropdown(label="Producto", visible=False, border_radius=10)
        
        # Cargar datos iniciales
        for cat in database.obtener_categorias():
            self.dd_categorias_p.options.append(ft.dropdown.Option(str(cat[0]), cat[1]))
            
        self.todos_los_productos = database.obtener_productos_inteligencia('all')
        self.actualizar_dropdown_productos("")

        self.txt_inicio_p = ft.TextField(label="Inicio", value=datetime.datetime.now().strftime("%Y-%m-%d"), border_radius=10, expand=True)
        self.txt_fin_p = ft.TextField(label="Fin", value=(datetime.datetime.now() + datetime.timedelta(days=30)).strftime("%Y-%m-%d"), border_radius=10, expand=True)
        
        def guardar(ev):
            if not self.txt_nombre_p.value: return
            p_id = self.dd_productos_p.value if self.dd_alcance.value == "Producto" and self.dd_productos_p.value else None
            c_id = int(self.dd_categorias_p.value) if self.dd_alcance.value == "Categoria" and self.dd_categorias_p.value else None

            data = {
                'nombre': self.txt_nombre_p.value,
                'tipo': self.dd_tipo_p.value,
                'valor': float(self.txt_valor_p.value or 0),
                'categoria_id': c_id,
                'producto_id': p_id,
                'fecha_inicio': self.txt_inicio_p.value,
                'fecha_fin': self.txt_fin_p.value,
                'estado': 'Activo'
            }
            database.guardar_promocion(data)
            self.dlg_promo.open = False
            self.cargar_promos()
            self.page_ref.update()

        self.dlg_promo = ft.AlertDialog(
            title=ft.Row([ft.Icon(ft.Icons.LOCAL_OFFER, color=StyleSystem.SUCCESS), ft.Text("Nueva Promoción")], spacing=10),
            content=ft.Container(
                content=ft.Column([
                    self.txt_nombre_p,
                    ft.Row([self.dd_tipo_p, self.txt_valor_p], spacing=10),
                    self.dd_alcance,
                    self.dd_categorias_p,
                    self.txt_buscar_prod,
                    self.dd_productos_p,
                    ft.Row([self.txt_inicio_p, self.txt_fin_p], spacing=10)
                ], tight=True, spacing=15, scroll=ft.ScrollMode.ALWAYS),
                width=450,
                padding=5
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda _: setattr(self.dlg_promo, "open", False) or self.page_ref.update()),
                ft.ElevatedButton("CREAR PROMOCIÓN", on_click=guardar, bgcolor=StyleSystem.SUCCESS, color="white", height=45)
            ],
            shape=ft.RoundedRectangleBorder(radius=20)
        )
        self.page_ref.overlay.append(self.dlg_promo)
        self.dlg_promo.open = True
        self.page_ref.update()

    def filtrar_productos_promo(self, e):
        self.actualizar_dropdown_productos(e.control.value)
        self.dd_productos_p.update()

    def actualizar_dropdown_productos(self, filtro):
        filtro = filtro.lower()
        self.dd_productos_p.options.clear()
        cont = 0
        for p in self.todos_los_productos:
            if filtro in str(p[0]).lower() or filtro in str(p[1]).lower():
                self.dd_productos_p.options.append(ft.dropdown.Option(str(p[0]), f"{p[1]} (Ref: {p[0]})"))
                cont += 1
            if cont >= 50: break # Limite para fluidez
        if cont == 0:
            self.dd_productos_p.options.append(ft.dropdown.Option("0", "No se encontraron productos"))

    def seleccionar_por_codigo_promo(self, e):
        codigo = e.control.value.strip()
        if not codigo: return
        
        # Buscar coincidencia exacta por ID (Código)
        for p in self.todos_los_productos:
            if str(p[0]) == codigo:
                self.dd_productos_p.value = str(p[0])
                self.dd_productos_p.update()
                self.page_ref.snack_bar = ft.SnackBar(ft.Text(f"Producto seleccionado: {p[1]}"), bgcolor=StyleSystem.SUCCESS)
                self.page_ref.snack_bar.open = True
                self.page_ref.update()
                return
        
        # Si no hay coincidencia exacta, avisar
        self.page_ref.snack_bar = ft.SnackBar(ft.Text("No se encontró ningún producto con ese código"), bgcolor=ft.Colors.ORANGE_800)
        self.page_ref.snack_bar.open = True
        self.page_ref.update()

    def cambiar_alcance_promo(self, e):
        alcance = self.dd_alcance.value
        self.dd_categorias_p.visible = (alcance == "Categoria")
        self.txt_buscar_prod.visible = (alcance == "Producto")
        self.dd_productos_p.visible = (alcance == "Producto")
        self.dlg_promo.update()

    def borrar_promo(self, pid):
        def confirmar(e):
            database.eliminar_promocion(pid)
            self.cargar_promos()
            self.dlg_confirm_borrar.open = False
            self.page_ref.update()

        self.dlg_confirm_borrar = ft.AlertDialog(
            title=ft.Text("Confirmar"),
            content=ft.Text("¿Seguro que querés eliminar esta promoción?"),
            actions=[
                ft.TextButton("No", on_click=lambda _: setattr(self.dlg_confirm_borrar, 'open', False) or self.page_ref.update()),
                ft.ElevatedButton("Sí, Eliminar", bgcolor=ft.Colors.RED, color="white", on_click=confirmar)
            ]
        )
        self.page_ref.overlay.append(self.dlg_confirm_borrar)
        self.dlg_confirm_borrar.open = True
        self.page_ref.update()

    # --- LÓGICA DE WHATSAPP ---
    def cargar_clientes_wa(self, filtro=""):
        clientes = database.obtener_clientes(filtro)
        self.lista_clientes.controls.clear()
        for c in clientes:
            # c[6] es el teléfono según el esquema de la tabla clientes
            if not c[6]: continue
            
            self.lista_clientes.controls.append(
                ft.Container(
                    content=ft.Row([
                        ft.CircleAvatar(content=ft.Text(c[1][0] if c[1] else "C")),
                        ft.Column([
                            ft.Text(f"{c[1]} {c[2]}", weight="bold"),
                            ft.Text(c[6], size=12, color=ft.Colors.BLUE_GREY_400),
                        ], spacing=-2, expand=True),
                        ft.IconButton(
                            ft.Icons.SEND, 
                            icon_color=ft.Colors.GREEN_600,
                            tooltip="Enviar mensaje",
                            on_click=lambda _, tel=c[6], nom=c[1]: self.enviar_wa(tel, nom)
                        )
                    ], spacing=15),
                    padding=10,
                    border_radius=10,
                    bgcolor=ft.Colors.GREY_50
                )
            )
        if self.page: self.update()

    def buscar_clientes_wa(self, e):
        self.cargar_clientes_wa(e.control.value)

    def enviar_wa(self, telefono, nombre):
        mensaje = self.txt_mensaje.value.replace("{nombre}", nombre) if self.txt_mensaje.value else "¡Hola!"
        if not mensaje: return
        
        # Limpiar teléfono
        tel_limpio = ''.join(filter(str.isdigit, telefono))
        if not tel_limpio.startswith("595"): tel_limpio = "595" + tel_limpio
            
        texto_enc = urllib.parse.quote(mensaje)
        url = f"https://wa.me/{tel_limpio}?text={texto_enc}"
        self.page_ref.launch_url(url)
