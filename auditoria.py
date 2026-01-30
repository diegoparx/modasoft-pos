import flet as ft
import database
import datetime
from style_system import StyleSystem

class AuditoriaView(ft.Container):
    def __init__(self, page: ft.Page):
        super().__init__(expand=True)
        self.page_ref = page
        
        # --- UI COMPONENTS ---
        self.txt_buscar = ft.TextField(
            label="Buscar por usuario o acción...",
            prefix_icon=ft.Icons.SEARCH,
            expand=True,
            on_submit=self.filtrar,
            border_radius=12
        )
        
        self.dd_modulo = ft.Dropdown(
            label="Módulo",
            width=200,
            options=[
                ft.dropdown.Option("", "Todos"),
                ft.dropdown.Option("Ventas", "Ventas"),
                ft.dropdown.Option("Inventario", "Inventario"),
                ft.dropdown.Option("Caja", "Caja"),
                ft.dropdown.Option("Seguridad", "Seguridad"),
                ft.dropdown.Option("Configuración", "Configuración"),
            ],
            on_change=self.filtrar,
            border_radius=12
        )
        
        self.tabla = ft.DataTable(
            heading_row_color=ft.Colors.BLUE_GREY_50,
            column_spacing=20,
            columns=[
                ft.DataColumn(ft.Text("Fecha", weight="bold")),
                ft.DataColumn(ft.Text("Usuario", weight="bold")),
                ft.DataColumn(ft.Text("Módulo", weight="bold")),
                ft.DataColumn(ft.Text("Acción", weight="bold")),
                ft.DataColumn(ft.Text("Detalle", weight="bold")),
            ],
            rows=[]
        )
        
        self.setup_ui()
        self.cargar_datos()

    def setup_ui(self):
        header = ft.Row([
            ft.Icon(ft.Icons.SHIELD_MOON, size=30, color=StyleSystem.PRIMARY),
            ft.Text("Auditoría de Sistema", size=24, weight="bold", color=StyleSystem.PRIMARY_DARK),
        ], spacing=15)
        
        controles = ft.Row([
            self.txt_buscar,
            self.dd_modulo,
            ft.IconButton(ft.Icons.REFRESH, on_click=lambda _: self.cargar_datos(), icon_color=StyleSystem.PRIMARY)
        ], spacing=10)
        
        # Contenedor de tabla con scroll
        tabla_cont = ft.Container(
            content=ft.Column([self.tabla], scroll=ft.ScrollMode.ALWAYS),
            expand=True,
            bgcolor=ft.Colors.WHITE,
            padding=10,
            border_radius=15,
            border=ft.border.all(1, ft.Colors.BLUE_GREY_100)
        )
        
        self.content = ft.Container(
            content=ft.Column([
                header,
                ft.Text("Historial detallado de todas las acciones críticas realizadas por los usuarios.", color=ft.Colors.BLUE_GREY_400),
                ft.Container(height=10),
                controles,
                ft.Container(height=10),
                tabla_cont
            ], spacing=10),
            padding=30
        )

    def filtrar(self, e):
        self.cargar_datos()

    def cargar_datos(self):
        logs = database.obtener_auditoria(self.txt_buscar.value, self.dd_modulo.value)
        self.tabla.rows.clear()
        
        for log in logs:
            # Color por módulo
            mod_color = ft.Colors.GREY_700
            if log['modulo'] == "Ventas": mod_color = ft.Colors.GREEN_700
            elif log['modulo'] == "Inventario": mod_color = ft.Colors.AMBER_800
            elif log['modulo'] == "Caja": mod_color = ft.Colors.RED_600
            elif log['modulo'] == "Seguridad": mod_color = StyleSystem.PRIMARY
            
            self.tabla.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(log['fecha'], size=12)),
                    ft.DataCell(ft.Text(log['usuario_nombre'], weight="bold", size=13)),
                    ft.DataCell(ft.Container(
                        content=ft.Text(log['modulo'], size=11, weight="bold", color="white"),
                        bgcolor=mod_color, padding=ft.padding.symmetric(horizontal=8, vertical=2),
                        border_radius=10
                    )),
                    ft.DataCell(ft.Text(log['accion'], size=13, weight="w500")),
                    ft.DataCell(ft.Text(log['detalle'] or "-", size=12, color=ft.Colors.BLUE_GREY_600, italic=True)),
                ])
            )
            
        if self.page_ref: self.page_ref.update()
