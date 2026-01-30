import flet as ft
import database
import datetime
import time
import threading
from ventas import VentasView
from inventario import InventarioView
from clientes import ClientesView
from cobros import CobrosView
from reportes import ReportesView
from gastos import GastosView
from proveedores import ProveedoresView
from caja import CajaView
from usuarios import UsuariosView
from configuracion import ConfigView
from dashboard import DashboardView
from etiquetas import EtiquetasView
from auditoria import AuditoriaView
from marketing import MarketingView
from bi import BIView
from style_system import StyleSystem
from version import APP_NAME, APP_VERSION

class LoginView(ft.Container):
    def __init__(self, on_login_success, config):
        super().__init__(expand=True)
        self.on_login_success = on_login_success
        self.config = config
        self.bgcolor = ft.Colors.CYAN_50 if config.get('tema_modo') == 'light' else ft.Colors.BLUE_GREY_900
        self.alignment = ft.alignment.center
        
        self.txt_user = ft.TextField(label="Usuario", width=300, border_radius=10, prefix_icon=ft.Icons.PERSON)
        self.txt_pass = ft.TextField(label="Contraseña", width=300, border_radius=10, prefix_icon=ft.Icons.LOCK, password=True, can_reveal_password=True, on_submit=self.intentar_login)
        
        # Logo Logic
        logo_src = self.config.get('negocio_logo', '')
        if logo_src:
            header_icon = ft.Container(
                content=ft.Image(src=logo_src, width=150, height=150, fit=ft.ImageFit.COVER, border_radius=75),
                alignment=ft.alignment.center,
                width=150, height=150, border_radius=75,
                border=ft.border.all(1, ft.Colors.CYAN_100)
            )
        else:
            header_icon = ft.Icon(ft.Icons.STYLE, size=80, color=ft.Colors.CYAN_800)

        self.content = ft.Container(
            content=ft.Column([
                header_icon,
                ft.Text(self.config.get('negocio_nombre', 'ModaSoft POS'), size=30, weight="bold", color=ft.Colors.CYAN_900 if config.get('tema_modo') == 'light' else ft.Colors.CYAN_200),
                ft.Text("Inicia sesión para continuar", color=ft.Colors.CYAN_700),
                ft.Container(height=20),
                self.txt_user,
                self.txt_pass,
                ft.Container(height=10),
                ft.ElevatedButton(
                    "INGRESAR AL SISTEMA",
                    on_click=self.intentar_login,
                    bgcolor=ft.Colors.CYAN_800,
                    color=ft.Colors.WHITE,
                    width=300,
                    height=50,
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10))
                )
            ], horizontal_alignment="center", spacing=10),
            padding=40, bgcolor=ft.Colors.WHITE if config.get('tema_modo') == 'light' else ft.Colors.BLUE_GREY_800, 
            border_radius=20,
            shadow=ft.BoxShadow(blur_radius=20, color=ft.Colors.with_opacity(0.1, ft.Colors.BLACK))
        )

    def intentar_login(self, e):
        user_data = database.verificar_usuario(self.txt_user.value, self.txt_pass.value)
        if user_data:
            database.registrar_auditoria(user_data[0], user_data[1], "Inicio de Sesión", "Seguridad", f"Usuario {user_data[1]} ingresó al sistema.")
            self.on_login_success(user_data)
        else:
            self.page.snack_bar = ft.SnackBar(ft.Text("Usuario o contraseña incorrectos"), bgcolor=ft.Colors.RED_700)
            self.page.snack_bar.open = True
            self.page.update()

def main(page: ft.Page):
    page.title = "ModaSoft - Punto de Venta"
    page.padding = 0
    
    # Inicializar Base de Datos
    database.inicializar_db()
    
    usuario_actual = None
    config_actual = database.obtener_config_general()
    
    # Aplicar tema inicial
    page.theme_mode = ft.ThemeMode.DARK if config_actual.get('tema_modo') == "dark" else ft.ThemeMode.LIGHT
    
    container_principal = ft.Container(expand=True)
    sidebar_ref = ft.Ref[ft.NavigationRail]()

    # Forzar maximizado
    page.window.maximized = True
    page.window.resizable = True

    # --- COMPONENTES GLOBALES DE HEADER ---
    def get_contrast_color(bg_hex):
        mapping = {
            "#E0F7FA": ft.Colors.CYAN_800,
            "#F3E5F5": ft.Colors.PURPLE_800,
            "#E8F5E9": ft.Colors.GREEN_800,
            "#FFF3E0": ft.Colors.ORANGE_800,
            "#ECEFF1": ft.Colors.BLUE_GREY_800,
            "#E3F2FD": ft.Colors.BLUE_800,
            "#263238": ft.Colors.CYAN_400,
            "#000000": ft.Colors.CYAN_400,
        }
        return mapping.get(bg_hex, ft.Colors.CYAN_800)

    lbl_reloj = ft.Text("", size=18, weight="bold", color="bluegrey700")
    lbl_fecha = ft.Text("", size=13, color="bluegrey400")
    icon_header = ft.Icon(ft.Icons.HOME, size=32, color=ft.Colors.CYAN_800)
    lbl_titulo_modulo = ft.Text("Inicio", size=28, weight="bold", color=ft.Colors.CYAN_900)
    divider_header = ft.Divider(height=2, thickness=2, color=ft.Colors.CYAN_100)

    header_global = ft.Container(
        content=ft.Column([
            ft.Row([
                ft.Row([icon_header, lbl_titulo_modulo], spacing=15),
                ft.Container(expand=True),
                ft.Column([lbl_reloj, lbl_fecha], horizontal_alignment="end", spacing=-5)
            ], alignment="start", vertical_alignment="center"),
            divider_header
        ]),
        padding=ft.padding.only(left=25, right=25, top=20, bottom=5)
    )

    def actualizar_reloj_hilo():
        while True:
            ahora = datetime.datetime.now()
            lbl_reloj.value = ahora.strftime("%H:%M")
            # Fecha formateada tipo: Lun, 26 Ene
            dias = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
            meses = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
            lbl_fecha.value = f"{dias[ahora.weekday()]}, {ahora.day} {meses[ahora.month-1]}"
            try:
                page.update()
            except:
                break
            time.sleep(60)

    thread_reloj = threading.Thread(target=actualizar_reloj_hilo, daemon=True)
    thread_reloj.start()

    def refrescar_interfaz():
        nonlocal config_actual
        config_actual = database.obtener_config_general()
        
        # 1. Actualizar Tema
        page.theme_mode = ft.ThemeMode.DARK if config_actual.get('tema_modo') == "dark" else ft.ThemeMode.LIGHT
        
        if usuario_actual:
            # 2. Re-generar Destinos y Sidebar si estamos logueados
            destinos = [
                ft.NavigationRailDestination(icon=ft.Icon(ft.Icons.HOME_OUTLINED, color=ft.Colors.CYAN_800), selected_icon=ft.Icon(ft.Icons.HOME, color=ft.Colors.CYAN_900), label="Inicio"),
                ft.NavigationRailDestination(icon=ft.Icon(ft.Icons.STOREFRONT_OUTLINED, color=ft.Colors.CYAN_800), selected_icon=ft.Icon(ft.Icons.STOREFRONT, color=ft.Colors.CYAN_900), label="Ventas"),
                ft.NavigationRailDestination(icon=ft.Icon(ft.Icons.POINT_OF_SALE_OUTLINED, color=ft.Colors.CYAN_800), selected_icon=ft.Icon(ft.Icons.POINT_OF_SALE, color=ft.Colors.CYAN_900), label="Caja"),
                ft.NavigationRailDestination(icon=ft.Icon(ft.Icons.ATTACH_MONEY, color=ft.Colors.GREEN_700), label="Cobros"),
                ft.NavigationRailDestination(icon=ft.Icon(ft.Icons.INVENTORY_2_OUTLINED, color=ft.Colors.AMBER_700), label="Inventario"),
                ft.NavigationRailDestination(icon=ft.Icon(ft.Icons.PEOPLE_OUTLINED, color=ft.Colors.PURPLE_700), label="Clientes"),
                ft.NavigationRailDestination(icon=ft.Icon(ft.Icons.LABEL_OUTLINED, color=ft.Colors.CYAN_700), label="Etiquetas"),
                ft.NavigationRailDestination(icon=ft.Icon(ft.Icons.CAMPAIGN_OUTLINED, color=StyleSystem.PRIMARY), label="Marketing"),
            ]
            
            if usuario_actual[4] == "Admin":
                destinos.append(ft.NavigationRailDestination(icon=ft.Icon(ft.Icons.REMOVE_CIRCLE_OUTLINE, color=ft.Colors.RED_700), label="Gastos"))
                destinos.append(ft.NavigationRailDestination(icon=ft.Icon(ft.Icons.INSERT_CHART_OUTLINED, color=ft.Colors.INDIGO_700), label="Reportes"))
                destinos.append(ft.NavigationRailDestination(icon=ft.Icon(ft.Icons.INSIGHTS, color=StyleSystem.PRIMARY), label="Inteligencia"))
                destinos.append(ft.NavigationRailDestination(icon=ft.Icon(ft.Icons.LOCAL_SHIPPING_OUTLINED, color=ft.Colors.BLUE_GREY_700), label="Proveedores"))
                destinos.append(ft.NavigationRailDestination(icon=ft.Icon(ft.Icons.MANAGE_ACCOUNTS_OUTLINED, color=ft.Colors.PURPLE_700), label="Usuarios"))
                destinos.append(ft.NavigationRailDestination(icon=ft.Icon(ft.Icons.SETTINGS_OUTLINED, color=ft.Colors.GREY_700), label="Config"))
                destinos.append(ft.NavigationRailDestination(icon=ft.Icon(ft.Icons.SHIELD_OUTLINED, color=ft.Colors.CYAN_800), label="Seguridad"))

            logo_path = config_actual.get('negocio_logo', '')
            if logo_path:
                leading_icon = ft.Container(
                    content=ft.Image(src=logo_path, width=80, height=80, fit=ft.ImageFit.COVER, border_radius=40),
                    width=80, height=80, border_radius=40,
                    alignment=ft.alignment.center,
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS
                )
            else:
                leading_icon = ft.Icon(ft.Icons.STYLE, color="white")

            if sidebar_ref.current:
                sidebar_ref.current.destinations = destinos
                sidebar_ref.current.bgcolor = config_actual.get('color_sidebar', ft.Colors.CYAN_100)
                sidebar_ref.current.leading.content = leading_icon
            
            # Actualizar Header Global
            brand_bg = config_actual.get('color_sidebar', "#E0F7FA")
            brand_contrast = get_contrast_color(brand_bg)
            
            divider_header.color = brand_contrast
            icon_header.color = brand_contrast
            divider_header.opacity = 0.3 # Suavizar el divisor
        
        page.update()

    def cerrar_sesion(e):
        nonlocal usuario_actual
        usuario_actual = None
        page.controls.clear()
        page.add(LoginView(iniciar_app, database.obtener_config_general()))
        page.update()

    def cambiar_tab(e):
        if hasattr(e, 'control'):
            idx = e.control.selected_index
            label = e.control.destinations[idx].label
        else:
            label = e # Caso saltar_a_tab (String)
        
        brand_color = config_actual.get('color_sidebar', ft.Colors.CYAN_100)
        
        # Diccionario de Iconos por Módulo
        iconos_modulos = {
            "Inicio": ft.Icons.DASHBOARD,
            "Caja": ft.Icons.MONETIZATION_ON,
            "Ventas": ft.Icons.SHOPPING_CART_CHECKOUT,
            "Cobros": ft.Icons.ACCOUNT_BALANCE_WALLET,
            "Gastos": ft.Icons.PAYMENTS,
            "Reportes": ft.Icons.ANALYTICS,
            "Inventario": ft.Icons.INVENTORY_2,
            "Clientes": ft.Icons.GROUPS,
            "Proveedores": ft.Icons.LOCAL_SHIPPING,
            "Usuarios": ft.Icons.MANAGE_ACCOUNTS,
            "Config": ft.Icons.SETTINGS_SUGGEST,
            "Etiquetas": ft.Icons.LABEL,
            "Seguridad": ft.Icons.SHIELD,
            "Marketing": ft.Icons.CAMPAIGN,
            "Inteligencia": ft.Icons.INSIGHTS
        }

        # Actualizar Header
        brand_bg = config_actual.get('color_sidebar', "#E0F7FA")
        brand_contrast = get_contrast_color(brand_bg)
        
        lbl_titulo_modulo.value = label
        icon_header.name = iconos_modulos.get(label, ft.Icons.STYLE)
        icon_header.color = brand_contrast
        divider_header.color = brand_contrast
        divider_header.opacity = 0.3

        if    label == "Inicio":      container_principal.content = DashboardView(page, on_action=saltar_a_tab, brand_color=brand_color)
        elif  label == "Caja":        container_principal.content = CajaView(page, brand_color=brand_color)
        elif  label == "Ventas":      container_principal.content = VentasView(page, brand_color=brand_color)
        elif  label == "Cobros":      container_principal.content = CobrosView(page, brand_color=brand_color)
        elif  label == "Gastos":      container_principal.content = GastosView(page, brand_color=brand_color)
        elif  label == "Reportes":    container_principal.content = ReportesView(page, brand_color=brand_color)
        elif  label == "Inventario":  container_principal.content = InventarioView(page, brand_color=brand_color)
        elif  label == "Clientes":    container_principal.content = ClientesView(page, brand_color=brand_color)
        elif  label == "Proveedores": container_principal.content = ProveedoresView(page, brand_color=brand_color)
        elif  label == "Usuarios":    container_principal.content = UsuariosView(page, usuario_actual, brand_color=brand_color)
        elif  label == "Config":      container_principal.content = ConfigView(page, usuario_actual=usuario_actual, on_save_callback=refrescar_interfaz, brand_color=brand_color)
        elif  label == "Etiquetas":   container_principal.content = EtiquetasView(page, brand_color=brand_color)
        elif label == "Seguridad": container_principal.content = AuditoriaView(page) # Manejar la nueva vista de Auditoría
        elif label == "Marketing": container_principal.content = MarketingView(page, brand_color=brand_color)
        elif label == "Inteligencia": container_principal.content = BIView(page, brand_color=brand_color)
            
        page.update()

    def saltar_a_tab(nombre_tab):
        if sidebar_ref.current:
            for i, dest in enumerate(sidebar_ref.current.destinations):
                if dest.label == nombre_tab:
                    sidebar_ref.current.selected_index = i
                    cambiar_tab(nombre_tab)
                    break

    def iniciar_app(user_data):
        nonlocal usuario_actual
        usuario_actual = user_data
        
        # Cargar config actualizada
        conf = database.obtener_config_general()
        
        sidebar = ft.NavigationRail(
            ref=sidebar_ref,
            selected_index=0,
            height=1200, # Altura fija suficiente para todos los módulos
            label_type=ft.NavigationRailLabelType.ALL,
            bgcolor=conf.get('color_sidebar', ft.Colors.CYAN_100),
            indicator_color=ft.Colors.CYAN_200,
            leading=ft.Container(
                content=ft.Icon(ft.Icons.STYLE, color="white"),
                bgcolor=ft.Colors.BLUE_GREY_900, width=80, height=80, border_radius=40,
                margin=ft.margin.only(top=15, bottom=15),
                alignment=ft.alignment.center
            ),
            trailing=ft.IconButton(ft.Icons.LOGOUT, on_click=cerrar_sesion, tooltip="Cerrar Sesión"),
            destinations=[], # Se llenan en refrescar_interfaz
            on_change=cambiar_tab
        )

        container_principal.content = DashboardView(page, on_action=saltar_a_tab)
        
        page.controls.clear()
        # Layout Robusto: Contenedor con scroll para el menú
        # Estructura del Menú Lateral (Sidebar)
        sidebar_scrollable = ft.Column(
            [sidebar],
            scroll=ft.ScrollMode.ADAPTIVE,
            width=135,
            spacing=0,
        )

        page.add(
            ft.Row([
                sidebar_scrollable,
                ft.VerticalDivider(width=1),
                ft.Column([
                    header_global,
                    container_principal
                ], expand=True, spacing=0)
            ], expand=True)
        )
        refrescar_interfaz() # Esto llena destinos y logo

    # Pantalla de Inicio
    page.add(LoginView(iniciar_app, config_actual))

if __name__ == "__main__":
    database.inicializar_db() # Garantizar inicialización y limpieza de BD
    ft.app(target=main)