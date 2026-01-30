import flet as ft
import database
from ticket_service import TicketDialog

class CobrosView(ft.Row):
    def __init__(self, page: ft.Page, brand_color=ft.Colors.CYAN_800):
        super().__init__(expand=True)
        self.page_ref = page
        self.brand_color = brand_color
        self.cliente_seleccionado = None
        
        # Verificar si hay una caja abierta
        if not database.obtener_caja_abierta():
            self.controls = [
                ft.Container(
                    content=ft.Column([
                        ft.Icon(ft.Icons.LOCK_ROUNDED, size=100, color=ft.Colors.RED_400),
                        ft.Text("Módulo de Cobros Bloqueado", size=30, weight="bold"),
                        ft.Text("Debes realizar la APERTURA DE CAJA para poder recibir pagos.", size=16, color=ft.Colors.GREY_600),
                        ft.Container(height=20),
                        ft.ElevatedButton(
                            "IR A APERTURA DE CAJA",
                            icon=ft.Icons.SENSORS,
                            on_click=lambda _: self.ir_a_caja(),
                            bgcolor=ft.Colors.CYAN_800,
                            color=ft.Colors.WHITE,
                            height=50
                        )
                    ], alignment="center", horizontal_alignment="center", spacing=10),
                    expand=True, alignment=ft.alignment.center
                )
            ]
            return

        # --- UI Componentes ---
        
        # 1. Lista Lateral de Clientes
        self.lista_clientes = ft.ListView(expand=True, spacing=2)
        self.input_buscar = ft.TextField(
            hint_text="Buscar cliente...", 
            prefix_icon=ft.Icons.SEARCH, 
            height=40, 
            text_size=14, 
            content_padding=10, 
            border_radius=20,
            on_change=self.filtrar_clientes
        )
        
        self.panel_clientes = ft.Container(
            width=300,
            bgcolor=ft.Colors.GREY_100,
            padding=10,
            content=ft.Column([
                ft.Text("Clientes", size=20, weight="bold", color=ft.Colors.BLUE_GREY_800),
                self.input_buscar,
                ft.Divider(),
                self.lista_clientes
            ])
        )
        
        # 2. Área Principal (Detalle)
        self.contenedor_detalle = ft.Container(
            expand=True, 
            padding=30, 
            content=ft.Column([
                ft.Icon(ft.Icons.TOUCH_APP, size=60, color=ft.Colors.GREY_300),
                ft.Text("Selecciona un cliente para ver su estado de cuenta", color=ft.Colors.GREY_400, size=18)
            ], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )
        

        self.controls = [
            ft.Container(
                content=ft.Column([
                    ft.Row([self.panel_clientes, ft.VerticalDivider(width=1), self.contenedor_detalle], spacing=0, expand=True)
                ]),
                expand=True, padding=15
            )
        ]
        
        self.cargar_clientes()

    def cargar_clientes(self, filtro=""):
        self.lista_clientes.controls.clear()
        clientes = database.obtener_clientes(filtro)
        
        for c in clientes:
            # c: (id, nombre, apellido, ...)
            # Calculamos deuda visualmente (idealmente vendría de DB, pero si ya agregamos la columna, la usamos)
            # Asegúrate que obtener_clientes traiga todas las columnas nuevas. Si no, ajustar database.py
            # Asumiremos que database.py trae SELECT *
            
            # Ajuste rápido por si el len(c) varía tras la migración
            nombre = f"{c[1]} {c[2]}"
            # id=0, nom=1, ape=2, ..., lim=8, deuda=9 (si es la ultima)
            # Para estar seguros, obtendremos detalle al clickear
            
            self.lista_clientes.controls.append(
                ft.Container(
                    content=ft.Row([
                        ft.CircleAvatar(content=ft.Text(nombre[:2].upper()), bgcolor=ft.Colors.CYAN_700, radius=15),
                        ft.Column([
                            ft.Text(nombre, weight="bold", size=14),
                            ft.Text(f"RUC: {c[4]}", size=11, color=ft.Colors.GREY_600)
                        ], spacing=2)
                    ]),
                    padding=10,
                    border_radius=8,
                    on_click=lambda e, cli=c: self.mostrar_detalle_cliente(cli),
                    ink=True
                )
            )
        if self.page:
            self.update()

    def filtrar_clientes(self, e):
        self.cargar_clientes(e.control.value)
        self.lista_clientes.update()

    def mostrar_detalle_cliente(self, cliente):
        self.cliente_seleccionado = cliente
        # Refrescar datos del cliente desde DB para tener deuda actualizada
        # Necesitamos una funcion get_cliente_by_id o re-buscar.
        # Por simplicidad, usaremos el cliente pasado PERO el saldo puede estar desactualizado si acaba de pagar.
        # Mejor buscarlo de nuevo en la lista completa o una query especifica.
        
        # Simulamos refresh buscando en la lista completa de la DB
        # Para v1 usaremos los datos pasados, pero updatearemos tras pago.
        
        nombre = f"{cliente[1]} {cliente[2]}"
        # Indices correctos según esquema: 
        # 0:id, 1:nom, 2:ape, 3:nac, 4:ciu, 5:dir, 6:tel, 7:email, 8:tipo, 9:limite, 10:deuda
        try:
            limite = float(cliente[9]) if len(cliente) > 9 and cliente[9] is not None else 0.0
            deuda = float(cliente[10]) if len(cliente) > 10 and cliente[10] is not None else 0.0
        except (ValueError, IndexError):
            limite = 0.0
            deuda = 0.0
        
        # Calcular porcentaje barra
        progreso = 0
        if limite > 0:
            progreso = min(deuda / limite, 1.0)
            
        color_progreso = ft.Colors.GREEN
        if progreso > 0.5: color_progreso = ft.Colors.ORANGE
        if progreso > 0.8: color_progreso = ft.Colors.RED

        # Historial Detallado de Ventas a Crédito
        ventas_credito = database.obtener_ventas_credito_detalladas(cliente[0])
        
        acordiones_ventas = []
        for v in ventas_credito:
            # Calcular saldo de esta venta
            total_venta = v['total']
            pagado_venta = v['entrega_inicial'] + sum(c['monto'] for c in v['cuotas'] if c['estado'] == 'PAGADO')
            saldo_venta = total_venta - pagado_venta
            
            # Lista de productos
            lista_productos = ft.Column([
                ft.Row([
                    ft.Text(f"• {det['cantidad']}x {det['nombre']}", size=13),
                    ft.Container(expand=True),
                    ft.Text(f"₲{int(det['subtotal']):,}".replace(',', '.'), size=13, weight="bold")
                ]) for det in v['detalles']
            ], spacing=2)

            # Lista de cuotas
            lista_cuotas = ft.Column([
                ft.Row([
                    ft.Text(f"Cuota {c['nro_cuota']}", size=12),
                    ft.Text(f"({c['fecha_vencimiento']})", size=11, color=ft.Colors.GREY_600),
                    ft.Container(expand=True),
                    ft.Text(f"₲{int(c['monto']):,}".replace(',', '.'), size=12, weight="bold"),
                    ft.Icon(
                        ft.Icons.CHECK_CIRCLE if c['estado'] == 'PAGADO' else ft.Icons.PENDING,
                        color=ft.Colors.GREEN if c['estado'] == 'PAGADO' else ft.Colors.ORANGE,
                        size=16
                    )
                ]) for c in v['cuotas']
            ], spacing=2)

            acordiones_ventas.append(
                ft.Container(
                    content=ft.Column([
                        ft.Row([
                            ft.Column([
                                ft.Text(f"Venta #{v['id']} - {v['fecha']}", weight="bold", size=15),
                                ft.Text(f"Total: ₲{int(total_venta):,}".replace(',', '.'), size=12, color=ft.Colors.CYAN_900),
                            ]),
                            ft.Container(expand=True),
                            ft.Column([
                                ft.Text("Saldo Pendiente", size=10, color=ft.Colors.GREY_600),
                                ft.Text(f"₲{int(saldo_venta):,}".replace(',', '.'), size=16, weight="bold", color=ft.Colors.RED_700 if saldo_venta > 0 else ft.Colors.GREEN_700),
                            ], horizontal_alignment="end")
                        ]),
                        ft.Divider(height=10),
                        ft.Text("Productos:", size=12, weight="bold", color=ft.Colors.BLUE_GREY_700),
                        lista_productos,
                        ft.Container(height=5),
                        ft.Text("Plan de Cuotas:", size=12, weight="bold", color=ft.Colors.BLUE_GREY_700),
                        lista_cuotas,
                        ft.Row([
                            ft.Text(f"Entrega Inicial: ₲{int(v['entrega_inicial']):,}".replace(',', '.'), size=11, italic=True),
                        ])
                    ], spacing=8),
                    padding=15,
                    border=ft.border.all(1, ft.Colors.GREY_300),
                    border_radius=10,
                    bgcolor=ft.Colors.GREY_50
                )
            )

        if not acordiones_ventas:
            acordiones_ventas = [ft.Text("No hay ventas a crédito registradas.", italic=True, color=ft.Colors.GREY_500)]

        self.contenedor_detalle.content = ft.Column([
            # Cabecera
            ft.Container(
                padding=20, border_radius=15, bgcolor=ft.Colors.WHITE,
                shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.1, ft.Colors.BLACK)),
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.Icons.ACCOUNT_CIRCLE, size=50, color=ft.Colors.CYAN_800),
                        ft.Column([
                            ft.Text(nombre, size=24, weight="bold"),
                            ft.Text(f"ID Cliente: {cliente[0]}", color=ft.Colors.GREY_600)
                        ])
                    ]),
                    ft.Divider(),
                    ft.Row([
                        self.crear_kpi_mini("Deuda Total", f"₲{int(deuda):,}".replace(',', '.'), ft.Colors.RED_700),
                        self.crear_kpi_mini("Límite", f"₲{int(limite):,}".replace(',', '.'), ft.Colors.BLUE_GREY_800),
                        self.crear_kpi_mini("Disponible", f"₲{int(limite - deuda):,}".replace(',', '.'), ft.Colors.GREEN_700),
                    ], alignment=ft.MainAxisAlignment.SPACE_AROUND),
                    ft.Container(height=10),
                    ft.ProgressBar(value=progreso, color=color_progreso, bgcolor=ft.Colors.GREY_200, height=10, border_radius=5),
                ])
            ),
            
            ft.Text("Detalle de Compras y Cuotas", size=18, weight="bold", color=ft.Colors.CYAN_900),
            
            # Lista scrollable de ventas
            ft.Container(
                content=ft.Column(acordiones_ventas, scroll=ft.ScrollMode.ALWAYS, spacing=15),
                expand=True
            ),
            
            # Botón Cobrar
            ft.Container(
                alignment=ft.alignment.bottom_right,
                padding=10,
                content=ft.FloatingActionButton(
                    icon=ft.Icons.ATTACH_MONEY, 
                    text="REGISTRAR PAGO", 
                    bgcolor=ft.Colors.GREEN_600, 
                    on_click=self.abrir_dialogo_cobro
                )
            )
        ], spacing=15)
        self.update()

    def crear_kpi_mini(self, titulo, valor, color):
        return ft.Column([
            ft.Text(titulo, size=11, color=ft.Colors.GREY_600, weight="bold"), 
            ft.Text(valor, size=17, weight="bold", color=color)
        ], horizontal_alignment="center")

    def abrir_dialogo_cobro(self, e):
        # Obtener deuda actual para pre-completar
        try:
            deuda_actual = float(self.cliente_seleccionado[10]) if len(self.cliente_seleccionado) > 10 else 0.0
        except:
            deuda_actual = 0.0

        self.txt_monto_entrega = ft.TextField(
            label="Monto Entrega", 
            value=str(int(deuda_actual)),
            prefix_text="₲ ", 
            keyboard_type=ft.KeyboardType.NUMBER, 
            text_size=16, 
            autofocus=True
        )
        self.txt_nota = ft.TextField(label="Nota", hint_text="Ej: Pago total de cuenta")
        
        def confirmar(e):
            try:
                monto = float(self.txt_monto_entrega.value)
                if monto <= 0: return
                datos_pago = database.registrar_pago_cliente(self.cliente_seleccionado[0], monto, self.txt_nota.value)
                
                # Cerrar Diálogo de Cobro
                self.dialogo_cobro.open = False
                self.page_ref.update()
                
                # Mostrar Recibo (Ticket)
                dlg_recibo = TicketDialog(self.page_ref, datos_pago, tipo="RECIBO")
                self.page_ref.open(dlg_recibo)
                
                # Recargar datos del cliente
                clientes = database.obtener_clientes()
                cliente_actualizado = next((c for c in clientes if c[0] == self.cliente_seleccionado[0]), None)
                if cliente_actualizado:
                    self.mostrar_detalle_cliente(cliente_actualizado)
                    
            except ValueError:
                pass

        self.dialogo_cobro = ft.AlertDialog(
            title=ft.Text("Registrar Cobro"),
            content=ft.Column([
                ft.Text(f"Cliente: {self.cliente_seleccionado[1]} {self.cliente_seleccionado[2]}", weight="bold"),
                ft.Text(f"Deuda Actual: ₲{int(deuda_actual):,}".replace(',', '.'), color=ft.Colors.RED_700),
                self.txt_monto_entrega,
                self.txt_nota
            ], tight=True),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda _: setattr(self.dialogo_cobro, 'open', False) or self.page_ref.update()),
                ft.ElevatedButton("CONFIRMAR Y RECIBO", bgcolor=ft.Colors.GREEN_600, color="white", on_click=confirmar)
            ]
        )
        self.page_ref.overlay.append(self.dialogo_cobro)
        self.dialogo_cobro.open = True
        self.page_ref.update()

    def ir_a_caja(self):
        from caja import CajaView
        try:
            for control in self.page_ref.controls:
                if isinstance(control, ft.Row):
                    sidebar = control.controls[0]
                    sidebar.selected_index = 0
                    control.controls[2].content = CajaView(self.page_ref)
                    self.page_ref.update()
                    break
        except:
            pass
