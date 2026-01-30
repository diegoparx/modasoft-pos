import flet as ft
import database
import datetime

class CajaView(ft.Container):
    def __init__(self, page: ft.Page, brand_color=ft.Colors.CYAN_800):
        super().__init__(expand=True)
        self.page_ref = page
        self.brand_color = brand_color
        self.caja_activa = None
        
        # --- UI COMPONENTS ---
        self.main_content = ft.Column(expand=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        self.content = ft.Container(content=self.main_content, padding=40)
        
        self.verificar_estado_caja()

    def verificar_estado_caja(self):
        self.caja_activa = database.obtener_caja_abierta()
        self.main_content.controls.clear()
        
        if self.caja_activa:
            self.mostrar_dashboard_caja()
        else:
            self.mostrar_apertura_caja()
        
        if self.page: self.page.update()

    def mostrar_apertura_caja(self):
        self.txt_monto_inicial = ft.TextField(
            label="Monto Inicial en Efectivo (₲)",
            value="0",
            text_align="right",
            width=300,
            on_change=self.formatear_moneda_apertura,
            prefix_text="₲ ",
            border_radius=10
        )
        
        self.main_content.controls.append(
            ft.Column([
                ft.Icon(ft.Icons.LOCK_OPEN, size=100, color=ft.Colors.CYAN_800),
                ft.Text("Apertura de Caja", size=32, weight="bold", color=ft.Colors.CYAN_900),
                ft.Text("Ingresa el monto de efectivo con el que inicias el día:", color=ft.Colors.BLUE_GREY_400),
                ft.Container(height=20),
                self.txt_monto_inicial,
                ft.Container(height=20),
                ft.ElevatedButton(
                    "ABRIR CAJA AHORA",
                    icon=ft.Icons.PLAY_ARROW,
                    on_click=self.abrir_sesion_caja,
                    bgcolor=ft.Colors.CYAN_800,
                    color=ft.Colors.WHITE,
                    height=60,
                    width=300,
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10))
                )
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10)
        )

    def mostrar_dashboard_caja(self):
        # self.caja_activa: id, fecha_apertura, monto_apertura, ...
        f_apertura = self.caja_activa[1]
        monto_apertura = self.caja_activa[2]
        
        resumen = database.obtener_resumen_caja_actual(f_apertura)
        monto_esperado = monto_apertura + resumen['ventas'] + resumen['cobros'] - resumen['gastos']
        
        self.txt_monto_real = ft.TextField(
            label="Efectivo Físico en Caja (₲)",
            hint_text="Cuenta el dinero y ponlo aquí",
            on_change=self.calcular_arqueo,
            width=350,
            text_align="right",
            prefix_text="₲ ",
            border_radius=12
        )
        
        self.txt_diferencia = ft.Text("Diferencia: ₲0", size=24, weight="bold", color=ft.Colors.GREY_700)
        self.monto_esperado_global = monto_esperado # Store for backend
        
        self.main_content.controls.append(
            ft.Column([
                
                # Metrics
                ft.Row([
                    self.crear_card_caja("Monto Inicial", f"₲{int(monto_apertura):,}", ft.Icons.START, ft.Colors.BLUE_GREY_600),
                    self.crear_card_caja("Ventas Cash", f"₲{int(resumen['ventas']):,}", ft.Icons.SHOPPING_BAG, ft.Colors.GREEN_600),
                    self.crear_card_caja("Cobros Clientes", f"₲{int(resumen['cobros']):,}", ft.Icons.PEOPLE, ft.Colors.CYAN_600),
                    self.crear_card_caja("Gastos Realizados", f"₲{int(resumen['gastos']):,}", ft.Icons.REMOVE_CIRCLE, ft.Colors.RED_600),
                ], spacing=20),
                
                ft.Container(height=30),
                
                # Closing Area
                ft.Row([
                    ft.Container(
                        content=ft.Column([
                            ft.Text("Arqueo y Cierre", size=22, weight="bold"),
                            ft.Text("Monto que debería haber en caja:"),
                            ft.Text(f"₲{int(monto_esperado):,}", size=34, weight="bold", color=ft.Colors.CYAN_800),
                            ft.Divider(),
                            self.txt_monto_real,
                            self.txt_diferencia,
                            ft.Container(height=10),
                            ft.ElevatedButton(
                                "REALIZAR ARQUEO Y CERRAR",
                                on_click=self.procesar_cierre,
                                bgcolor=ft.Colors.CYAN_900,
                                color=ft.Colors.WHITE,
                                height=55,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10))
                            )
                        ], spacing=10),
                        padding=30, bgcolor=ft.Colors.WHITE, border_radius=20,
                        shadow=ft.BoxShadow(blur_radius=20, color=ft.Colors.with_opacity(0.1, ft.Colors.BLACK)),
                        expand=1
                    ),
                    ft.Container(expand=1) # Space or maybe a history later
                ], spacing=40)
            ], expand=True)
        )

    def crear_card_caja(self, titulo, valor, icono, color):
        return ft.Container(
            content=ft.Column([
                ft.Icon(icono, color=color, size=30),
                ft.Text(titulo, size=14, color=ft.Colors.BLUE_GREY_500),
                ft.Text(valor, size=24, weight="bold", color=color)
            ], alignment="center", horizontal_alignment="center", spacing=5),
            bgcolor=ft.Colors.WHITE, padding=20, border_radius=15, expand=True,
            shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK))
        )

    def calcular_arqueo(self, e):
        # Remove formatting to calculate
        val_str = self.txt_monto_real.value.replace('.', '').replace(',', '')
        if not val_str: val_str = "0"
        
        try:
            real = float(val_str)
            # Re-format input as they type
            self.txt_monto_real.value = f"{int(real):,}".replace(',', '.')
            
            dif = real - self.monto_esperado_global
            self.txt_diferencia.value = f"Diferencia: ₲{int(dif):,}".replace(',', '.')
            if dif == 0: self.txt_diferencia.color = ft.Colors.GREEN_600
            elif dif > 0: self.txt_diferencia.color = ft.Colors.BLUE_600
            else: self.txt_diferencia.color = ft.Colors.RED_600
        except:
            pass
        self.page.update()

    def abrir_sesion_caja(self, e):
        monto_str = self.txt_monto_inicial.value.replace('.', '')
        try:
            monto = float(monto_str)
            database.abrir_caja(monto)
            self.verificar_estado_caja()
        except:
            pass

    def procesar_cierre(self, e):
        monto_vend_str = self.txt_monto_real.value.replace('.', '')
        try:
            monto_vendedor = float(monto_vend_str)
            monto_esperado = self.monto_esperado_global
            diferencia = monto_vendedor - monto_esperado
            
            database.cerrar_caja(self.caja_activa[0], monto_esperado, monto_vendedor, diferencia)
            
            # --- BACKUP AUTOMÁTICO ---
            config = database.obtener_config_general()
            if config.get('backup_habilitado') == "1":
                ruta = config.get('backup_ruta')
                if ruta:
                    exito, _ = database.realizar_backup(ruta)
                    if exito:
                        print(f"Backup automático realizado en: {ruta}")
            # -------------------------

            self.page.snack_bar = ft.SnackBar(ft.Text("Caja cerrada satisfactoriamente"), bgcolor=ft.Colors.GREEN_800)
            self.page.snack_bar.open = True
            self.verificar_estado_caja()
        except Exception as e:
            print(f"Error en cierre: {e}")
            pass

    def formatear_moneda_apertura(self, e):
        valor = self.txt_monto_inicial.value.replace('.', '')
        if valor.isdigit():
            self.txt_monto_inicial.value = f"{int(valor):,}".replace(',', '.')
        self.page.update()
