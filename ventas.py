import flet as ft
import datetime
import database
from ticket_service import TicketDialog
from style_system import StyleSystem
from ventas_service import VentasService

class VentasView(ft.Row):
    def __init__(self, page: ft.Page, brand_color=ft.Colors.CYAN_800):
        super().__init__(expand=True, spacing=0)
        self.page_ref = page
        self.brand_color = brand_color
        self.carrito = []
        
        # Cargar preferencia de vista de la base de datos
        config = database.obtener_config_general()
        pref_vista = config.get('preferencia_vista_ventas', 'grid')
        self.logo_patron = config.get('negocio_logo', '')
        self.estado_vista = {"grid": True if pref_vista == "grid" else False}
        
        # Paginación para Lazy Loading
        self.catalogo_offset = 0
        self.catalogo_limit = 20
        self.cargando_mas = False
        self.prods_cache = [] # Cache para no recargar todo el tiempo
        
        self.cliente_id = None # None significa Cliente Ocasional
        
        # Verificar si hay una caja abierta
        if not database.obtener_caja_abierta():
            self.controls = [
                ft.Container(
                    content=ft.Column([
                        ft.Icon(ft.Icons.LOCK_ROUNDED, size=100, color=ft.Colors.RED_400),
                        ft.Text("Módulo de Ventas Bloqueado", size=30, weight="bold"),
                        ft.Text("Debes realizar la APERTURA DE CAJA para poder vender.", size=16, color=ft.Colors.GREY_600),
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

        # Componentes UI Refactorizados
        self.contenedor_catalogo = ft.Container(expand=True)
        self.lista_carrito = ft.ListView(expand=True, spacing=5)
        self.texto_total = ft.Text("Total: ₲0", size=24, weight="bold", color=StyleSystem.PRIMARY)
        
        self.campo_cliente = ft.TextField(
            label="Cliente", 
            value="Cliente Ocasional",
            read_only=True,
            prefix_icon=ft.Icons.PERSON, 
            height=45, 
            text_size=14, 
            content_padding=10, 
            border_radius=8,
            expand=True,
            bgcolor=ft.Colors.WHITE
        )
        
        self.btn_buscar_cliente = ft.IconButton(
            icon=ft.Icons.SEARCH, 
            tooltip="Buscar Cliente",
            on_click=self.abrir_selector_clientes,
            style=ft.ButtonStyle(
                bgcolor=StyleSystem.PRIMARY_LIGHT,
                shape=ft.RoundedRectangleBorder(radius=8)
            )
        )
        self.campo_fecha = ft.TextField(
            label="Fecha", 
            value=datetime.datetime.now().strftime("%d/%m/%Y"), 
            read_only=True, height=45, text_size=14, expand=True, border_radius=8, 
            prefix_icon=ft.Icons.CALENDAR_MONTH,
            bgcolor=ft.Colors.WHITE
        )
        self.combo_condicion = ft.Dropdown(
            label="Condición", value="Contado", expand=True, text_size=14, content_padding=10, border_radius=8,
            bgcolor=ft.Colors.WHITE,
            options=[
                ft.dropdown.Option("Contado"), 
                ft.dropdown.Option("Crédito"),
                ft.dropdown.Option("Mayorista")
            ],
            on_change=self.cambiar_condicion
        )
        self.search_field = ft.TextField(
            hint_text="Buscar producto...", 
            prefix_icon=ft.Icons.SEARCH, expand=True, height=45, 
            on_change=self.filtrar_ventas, 
            on_submit=self.procesar_barcode, # Enter para agregar directo
            border_radius=25, bgcolor=ft.Colors.WHITE,
            autofocus=True
        )
        self.btn_vista = ft.IconButton(
            icon=ft.Icons.VIEW_LIST if self.estado_vista["grid"] else ft.Icons.GRID_VIEW, 
            on_click=self.toggle_vista, tooltip="Cambiar Vista"
        )
        self.switch_devolucion = ft.Switch(
            label="Modo Devolución", label_position=ft.LabelPosition.LEFT, 
            active_color=StyleSystem.ERROR, on_change=self.cambiar_modo_devolucion
        )
        self.btn_ver_tickets = ft.ElevatedButton(
            "📋 Ver Tickets",
            icon=ft.Icons.RECEIPT_LONG,
            on_click=self.abrir_historial_tickets,
            bgcolor=StyleSystem.SECONDARY,
            color=ft.Colors.WHITE,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10))
        )

        self.renderizar_catalogo()

        tools_row = ft.Container(
            content=ft.Row([
                self.search_field,
                ft.Container(expand=True),
                self.switch_devolucion,
                self.btn_ver_tickets,
                self.btn_vista
            ], alignment="start", vertical_alignment="center", spacing=20),
            padding=ft.padding.only(bottom=15)
        )

        self.controls = [
            ft.Container(
                expand=True, padding=25,
                content=ft.Column([
                    tools_row,
                    self.contenedor_catalogo
                ])
            ),
            ft.VerticalDivider(width=1),
            ft.Container(
                width=420, bgcolor=StyleSystem.BG_LIGHT, padding=25,
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.Icons.RECEIPT_LONG, color=StyleSystem.PRIMARY), 
                        ft.Text("Ticket de Venta", size=22, weight="bold", color=StyleSystem.PRIMARY)
                    ], alignment="center"),
                    ft.Divider(),
                    ft.Row([self.campo_cliente, self.btn_buscar_cliente], spacing=5),
                    ft.Row([self.campo_fecha, self.combo_condicion], spacing=10),
                    ft.Divider(),
                    self.lista_carrito,
                    ft.Divider(),
                    ft.Container(content=self.texto_total, alignment=ft.alignment.center_right),
                    ft.Container(height=15),
                    ft.Row([
                        StyleSystem.get_main_button("CANCELAR", color=StyleSystem.ERROR, on_click=self.limpiar_carrito, expand=True, height=55),
                        StyleSystem.get_main_button("COBRAR", color=StyleSystem.SUCCESS, on_click=self.abrir_cobrar_dialogo, expand=True, height=55)
                    ], spacing=15)
                ])
            )
        ]

    def agregar_al_carrito(self, e, producto):
        # producto: (id, nombre, talla, tipo, costo, p_min, p_may, p_cred, stock, imagen, iva, temporada)
        prod_id = producto[0]
        nombre_prod = producto[1]
        
        es_devolucion = self.switch_devolucion.value
        
        # Datos simplificados para el carrito
        prod_data = {
            "id": prod_id,
            "nombre": nombre_prod,
            "categoria": producto[3],
            "precio_contado": producto[5],
            "precio_mayorista": producto[6],
            "precio_credito": producto[7],
            "stock_real": producto[8]
        }
        
        # Buscar item en el carrito
        item_existente = next((item for item in self.carrito if item["producto"]["id"] == prod_id), None)
        
        cantidad = -1 if es_devolucion else 1
        
        if not es_devolucion:
            # Validar Stock
            cant_en_carrito = item_existente["cantidad"] if item_existente else 0
            if cant_en_carrito + 1 > producto[8]:
                self.mostrar_alerta_stock(producto[8])
                return

        if item_existente:
            item_existente["cantidad"] += cantidad
            if item_existente["cantidad"] == 0:
                self.carrito.remove(item_existente)
        else:
            self.carrito.append({"producto": prod_data, "cantidad": cantidad})
            
        self.actualizar_carrito_view()

        accion = "devuelto" if cantidad < 0 else "agregado"
        color_snack = ft.Colors.RED_600 if cantidad < 0 else ft.Colors.CYAN_700
        
        self.page_ref.snack_bar = ft.SnackBar(
            content=ft.Text(f"{nombre_prod} {accion}"), 
            duration=1000,
            bgcolor=color_snack
        )
        self.page_ref.snack_bar.open = True
        self.page_ref.update()

    def mostrar_alerta_stock(self, disponible):
        def cerrar(e):
            self.alerta_stock.open = False
            self.page_ref.update()

        self.alerta_stock = ft.AlertDialog(
            title=ft.Text("⚠️ Stock Insuficiente"),
            content=ft.Text(f"No hay suficiente stock para realizar esta venta.\nStock disponible: {disponible} unidades."),
            actions=[ft.TextButton("Entendido", on_click=cerrar)]
        )
        self.page_ref.overlay.append(self.alerta_stock)
        self.alerta_stock.open = True
        self.page_ref.update()

    def limpiar_carrito(self, e):
        self.carrito.clear()
        self.campo_cliente.value = "Cliente Ocasional"
        self.cliente_id = None
        self.combo_condicion.value = "Contado"
        self.actualizar_carrito_view()
        
        # Refrescar catálogo para mostrar stock actualizado
        self.renderizar_catalogo(self.search_field.value)
        
        # Solo mostrar snack si fue manual (e no es None)
        if e:
            self.page_ref.snack_bar = ft.SnackBar(content=ft.Text("Venta cancelada (Carrito limpio)"), bgcolor=ft.Colors.RED_600)
            self.page_ref.snack_bar.open = True
            self.page_ref.update()
        else:
            self.page_ref.update()

    def cambiar_modo_devolucion(self, e):
        # Preguntar si desea aplicar el cambio a los items existentes
        if not self.carrito:
            return

        es_devolucion = self.switch_devolucion.value
        texto_accion = "Convertir a Devolución" if es_devolucion else "Convertir a Venta Normal"
        
        def ejecutar_conversion(e):
            for item in self.carrito:
                # Si activó devolución y el item es positivo, lo vuelve negativo
                if es_devolucion and item["cantidad"] > 0:
                    item["cantidad"] = -item["cantidad"]
                # Si desactivó devolución y el item es negativo, lo vuelve positivo
                elif not es_devolucion and item["cantidad"] < 0:
                    item["cantidad"] = abs(item["cantidad"])
            
            self.actualizar_carrito_view()
            self.page_ref.update()

        self.page_ref.snack_bar = ft.SnackBar(
            content=ft.Text("Modo cambiado. ¿Aplicar a items actuales?"),
            action=texto_accion,
            action_color=ft.Colors.YELLOW_400,
            on_action=ejecutar_conversion,
            duration=4000
        )
        self.page_ref.snack_bar.open = True
        self.page_ref.update()

    def cambiar_condicion(self, e):
        condicion = self.combo_condicion.value
        total_items = sum(item["cantidad"] for item in self.carrito)
        
        if condicion == "Mayorista":
            if total_items < 5:
                # Regla de 5 prendas no cumplida
                def cerrar_alerta(e):
                    self.alerta_mayorista.open = False
                    self.combo_condicion.value = "Contado"
                    self.actualizar_carrito_view()
                    self.page_ref.update()
                
                self.alerta_mayorista = ft.AlertDialog(
                    title=ft.Text("⚠️ Requisito Mayorista"),
                    content=ft.Text("Para acceder al precio Mayorista, debes agregar al menos 5 prendas al carrito."),
                    actions=[ft.TextButton("Entendido", on_click=cerrar_alerta)],
                    actions_alignment=ft.MainAxisAlignment.END
                )
                self.page_ref.overlay.append(self.alerta_mayorista)
                self.alerta_mayorista.open = True
                self.page_ref.update()
                return
            
        elif condicion == "Crédito":
            if self.cliente_id is None:
                # Cliente Ocasional no puede tener crédito
                def cerrar_alerta_cred(e):
                    self.alerta_credito_ocasional.open = False
                    self.combo_condicion.value = "Contado"
                    self.actualizar_carrito_view()
                    self.page_ref.update()
                
                self.alerta_credito_ocasional = ft.AlertDialog(
                    title=ft.Text("⚠️ Crédito No Permitido"),
                    content=ft.Text("Las ventas a Crédito solo están habilitadas para CLIENTES REGISTRADOS.\nPor favor, seleccione un cliente de la lista."),
                    actions=[ft.TextButton("Entendido", on_click=cerrar_alerta_cred)],
                    actions_alignment=ft.MainAxisAlignment.END
                )
                self.page_ref.overlay.append(self.alerta_credito_ocasional)
                self.alerta_credito_ocasional.open = True
                self.page_ref.update()
                return

        self.actualizar_carrito_view()

    def actualizar_carrito_view(self):
        self.lista_carrito.controls.clear()
        condicion = self.combo_condicion.value
        grand_total = VentasService.calcular_total_carrito(self.carrito, condicion)
        
        self.lista_carrito.controls.append(
            ft.Row([
                ft.Text("Cant.", size=11, weight="bold", width=35, text_align="center"),
                ft.Text("Descripción", size=11, weight="bold", expand=True),
                ft.Text("P.Unit", size=11, weight="bold", width=50, text_align="right"),
                ft.Text("Total", size=11, weight="bold", width=60, text_align="right"),
            ])
        )
        self.lista_carrito.controls.append(ft.Divider(height=1, thickness=2, color=ft.Colors.BLACK))

        for item in self.carrito:
            p = item["producto"]
            cant = item["cantidad"]
            
            # Obtener precio final con promo
            precio_unitario, promo = VentasService.obtener_precio_final_con_promocion(p, condicion)
            
            # Cálculo de subtotal especial para 2x1
            if promo and promo["tipo"] == "2x1":
                pagables = (cant // 2) + (cant % 2)
                subtotal = pagables * VentasService.obtener_precio_segun_condicion(p, condicion)
            else:
                subtotal = precio_unitario * cant
            
            # Estilo visual para devoluciones y promos
            es_devolucion = cant < 0
            color_texto = ft.Colors.RED_900 if es_devolucion else ft.Colors.BLACK
            bg_color = ft.Colors.RED_50 if es_devolucion else ft.Colors.TRANSPARENT
            
            # Label de promo si existe
            promo_label = []
            if promo:
                promo_label = [ft.Container(
                    content=ft.Text(f"{promo['nombre']}", size=9, weight="bold", color="white"),
                    bgcolor=ft.Colors.AMBER_700,
                    padding=2, border_radius=4
                )]

            self.lista_carrito.controls.append(
                ft.Container(
                    content=ft.Row([
                        # Cantidad Clickable
                        ft.Container(
                            content=ft.Text(str(cant), size=12, width=35, text_align="center", color=color_texto, weight="bold"),
                            on_click=lambda e, it=item: self.abrir_editar_cantidad(it),
                            tooltip="Editar Cantidad",
                            border_radius=5,
                            ink=True
                        ),
                        # Descripción
                        ft.Column([
                            ft.Text(p.get("nombre", "Sin Nombre"), size=12, expand=True, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS, color=color_texto),
                            ft.Row(promo_label) if promo else ft.Container()
                        ], spacing=2, expand=True),
                        # Precio Unitario
                        ft.Text(f"{int(precio_unitario):,}".replace(',', '.'), size=11, width=60, text_align="right", color=ft.Colors.GREEN_700 if promo else color_texto),
                        # Subtotal
                        ft.Text(f"{int(subtotal):,}".replace(',', '.'), size=12, width=70, text_align="right", weight="bold", color=color_texto),
                        # Botón Eliminar
                        ft.IconButton(
                            icon=ft.Icons.DELETE_OUTLINE, 
                            icon_color=ft.Colors.RED_400, 
                            icon_size=20,
                            tooltip="Eliminar",
                            on_click=lambda e, it=item: self.confirmar_eliminar_item(it)
                        )
                    ]),
                    bgcolor=bg_color,
                    border_radius=5,
                    padding=2
                )
            )
        
        self.texto_total.value = f"Total: ₲{int(grand_total):,}".replace(',', '.')
        self.update()

    def confirmar_eliminar_item(self, item):
        def borrar(e):
            if item in self.carrito:
                self.carrito.remove(item)
            self.dialogo_confirmar_borrar.open = False
            self.actualizar_carrito_view()
            self.page_ref.update()

        self.dialogo_confirmar_borrar = ft.AlertDialog(
            title=ft.Text("🗑️ Eliminar Producto"),
            content=ft.Text(f"¿Estás seguro de quitar '{item['producto']['nombre']}' del carrito?"),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda _: setattr(self.dialogo_confirmar_borrar, 'open', False) or self.page_ref.update()),
                ft.ElevatedButton("Eliminar", bgcolor=ft.Colors.RED_600, color="white", on_click=borrar)
            ],
            actions_alignment=ft.MainAxisAlignment.END
        )
        self.page_ref.overlay.append(self.dialogo_confirmar_borrar)
        self.dialogo_confirmar_borrar.open = True
        self.page_ref.update()

    def abrir_editar_cantidad(self, item):
        self.txt_cantidad_edit = ft.TextField(value=str(abs(item["cantidad"])), text_align="center", width=80, read_only=True)
        
        def cambiar(delta):
            actual = int(self.txt_cantidad_edit.value)
            nuevo = actual + delta
            if nuevo < 1: nuevo = 1
            self.txt_cantidad_edit.value = str(nuevo)
            self.dialogo_editar_cantidad.update()

        def guardar(e):
            nuevo_valor = int(self.txt_cantidad_edit.value)
            stock_disponible = item["producto"].get("stock_real", 999)

            # Validar Stock si no es devolución (cantidad positiva)
            if item["cantidad"] > 0 and nuevo_valor > stock_disponible:
                self.mostrar_alerta_stock(stock_disponible)
                return

            # Mantener el signo original (si era devolución, sigue siendo negativo)
            if item["cantidad"] < 0:
                item["cantidad"] = -nuevo_valor
            else:
                item["cantidad"] = nuevo_valor
            
            self.dialogo_editar_cantidad.open = False
            self.actualizar_carrito_view()
            self.page_ref.update()

        self.dialogo_editar_cantidad = ft.AlertDialog(
            title=ft.Text("Editar Cantidad", text_align="center"),
            content=ft.Column([
                ft.Text(item['producto']['nombre'], weight="bold", size=16),
                ft.Row([
                    ft.IconButton(ft.Icons.REMOVE_CIRCLE_OUTLINE, icon_size=40, icon_color=ft.Colors.RED_400, on_click=lambda _: cambiar(-1)),
                    self.txt_cantidad_edit,
                    ft.IconButton(ft.Icons.ADD_CIRCLE_OUTLINE, icon_size=40, icon_color=ft.Colors.GREEN_400, on_click=lambda _: cambiar(1)),
                ], alignment="center", spacing=20)
            ], height=120, alignment="center", tight=True),
            actions=[
                ft.ElevatedButton("GUARDAR", on_click=guardar, bgcolor=ft.Colors.CYAN_700, color="white")
            ],
            actions_alignment=ft.MainAxisAlignment.CENTER
        )
        self.page_ref.overlay.append(self.dialogo_editar_cantidad)
        self.dialogo_editar_cantidad.open = True
        self.page_ref.update()

    def filtrar_ventas(self, e):
        self.catalogo_offset = 0
        self.prods_cache = []
        self.renderizar_catalogo(e.control.value.lower())
        self.update()

    def procesar_barcode(self, e):
        codigo = e.control.value.strip()
        if not codigo: return

        # 1. Buscar coincidencia exacta por ID (ahora es TEXTO)
        # Optimizacion: Buscar solo el producto exacto en DB en lugar de filtrar cache
        prod_exacto = None
        
        # Intentar buscar en DB directo
        # Nota: obtener_productos tiene filtrado LIKE, necesitamos exacto.
        # Podemos usar la cache si ya tiene datos, o hacer query especifica?
        # Por ahora recorremos lo que devuelve obtener_productos con ese filtro estricto
        
        # Hacemos una búsqueda especifica de 1 item
        conn = database.conectar()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM productos WHERE CAST(id AS TEXT) = ?", (codigo,)) # CAST por si acaso quedó algun int
        res = cursor.fetchone()
        conn.close()
        
        if res:
            # Convertir a formato de lista que espera agregar_al_carrito
            # res es una tupla completa de la tabla productos.
            # agregar_al_carrito espera: (id, nombre, talla, categoria, costo, p_min, p_may, p_cred, stock, imagen, iva, temporada, proveedor_id)
            # Asegurar que el orden coincida con lo que espera.
            
            # Re-mapeo para seguridad, usando database.obtener_productos como referencia de orden
            # Query base usa: id, nombre, talla, categoria, costo, p_min, p_may, p_cred, stock, imagen, iva, temporada, proveedor_id
            
            # La tupla res tiene:
            # 0:id, 1:nombre, 2:talla, 3:categoria, 4:costo, 5:p_min, 6:p_may, 7:p_cred, 8:stock, 9:imagen, 10:iva, 11:temporada, 12:proveedor_id
            
            # agregar_al_carrito usa indices:
            # 0:id, 1:nombre, 3:categoria, 5:p_min, 6:p_may, 7:p_cred, 8:stock, 9:imagen
            
            self.agregar_al_carrito(None, res)
            
            # Feedback y limpieza
            self.search_field.value = ""
            self.search_field.focus() # Mantener foco
            self.search_field.focus() # Mantener foco
            
            # Resetear filtro visual manualmente (sin usar ControlEvent fallido)
            self.catalogo_offset = 0
            self.prods_cache = []
            self.renderizar_catalogo("")
            self.update()
            
            self.texto_total.size = 28 # Efecto visual pequeño
            self.texto_total.update()
            import time
            def restore_size():
                time.sleep(0.1)
                self.texto_total.size = 24
                self.texto_total.update()
            import threading
            threading.Thread(target=restore_size, daemon=True).start()
            
        else:
            # Si no encuentra exacto, quizás es búsqueda parcial, ya se filtró por on_change
            self.page_ref.snack_bar = ft.SnackBar(ft.Text(f"Producto no encontrado: {codigo}"), bgcolor=ft.Colors.ORANGE_800)
            self.page_ref.snack_bar.open = True
            self.page_ref.update()

    def toggle_vista(self, e):
        self.estado_vista["grid"] = not self.estado_vista["grid"]
        # Guardar preferencia
        nueva_pref = "grid" if self.estado_vista["grid"] else "list"
        database.guardar_config_texto('preferencia_vista_ventas', nueva_pref)
        
        self.btn_vista.icon = ft.Icons.VIEW_LIST if self.estado_vista["grid"] else ft.Icons.GRID_VIEW
        
        self.catalogo_offset = 0 # Reset pagination
        self.prods_cache = []
        self.renderizar_catalogo(self.search_field.value)
        self.update()

    def renderizar_catalogo(self, filtro="", acumulativo=False):
        if not acumulativo:
            self.catalogo_offset = 0
            self.prods_cache = []

        prods_nuevos = database.obtener_productos(filtro, limit=self.catalogo_limit, offset=self.catalogo_offset)
        
        if not prods_nuevos and acumulativo:
            return # No hay más que cargar

        self.prods_cache.extend(prods_nuevos)
        items = []
        
        for p in self.prods_cache:
            # p[9] is the image path
            imagen_widget = None
            if len(p) > 9 and p[9]: 
                imagen_widget = ft.Image(src=p[9], width=100, height=100, fit=ft.ImageFit.CONTAIN, border_radius=8)
            else:
                imagen_widget = ft.Container(
                    bgcolor=StyleSystem.PRIMARY_LIGHT, height=100, width=100, border_radius=8, 
                    content=ft.Icon(ft.Icons.IMAGE, color=StyleSystem.PRIMARY, size=40), 
                    alignment=ft.alignment.center
                )

            if self.estado_vista["grid"]:
                items.append(
                    ft.Container(
                        content=ft.Column([
                            imagen_widget,
                            ft.Column([
                                ft.Row([
                                    ft.Text(p[1], weight="bold", size=13, no_wrap=True, expand=True),
                                    # Badge de Promo
                                    ft.Container(
                                        content=ft.Text("PROMO", size=9, weight="bold", color="white"),
                                        bgcolor=ft.Colors.AMBER_600,
                                        padding=ft.padding.symmetric(horizontal=5, vertical=2),
                                        border_radius=5,
                                        visible=database.obtener_promocion_activa_producto(p[0], p[3]) is not None if len(p) > 3 else False
                                    )
                                ], alignment="spaceBetween"),
                                ft.Text(f"₲{int(p[5]):,}".replace(',', '.'), color=StyleSystem.SUCCESS, size=14, weight="bold"),
                                ft.Text(f"Cod: {p[0]}", size=10, color=StyleSystem.TEXT_DIM_LIGHT),
                            ], spacing=2),
                            ft.ElevatedButton(
                                "Añadir", icon=ft.Icons.ADD_SHOPPING_CART, 
                                on_click=lambda e, prod=p: self.agregar_al_carrito(e, prod), height=35,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8))
                            )
                        ], spacing=8, alignment="center"),
                        bgcolor=ft.Colors.WHITE, border_radius=12, padding=12, 
                        border=ft.border.all(1, StyleSystem.PRIMARY_LIGHT),
                        shadow=StyleSystem.SHADOW_BASIC
                    )
                )
            else:
                 imagen_list_widget = None
                 if len(p) > 9 and p[9]:
                     imagen_list_widget = ft.Image(src=p[9], width=50, height=50, fit=ft.ImageFit.CONTAIN, border_radius=5)
                 else:
                     imagen_list_widget = ft.Container(
                         bgcolor=StyleSystem.PRIMARY_LIGHT, width=50, height=50, border_radius=5, 
                         content=ft.Icon(ft.Icons.IMAGE, size=20, color=StyleSystem.PRIMARY), 
                         alignment=ft.alignment.center
                     )

                 items.append(
                    ft.Container(
                        content=ft.Row([
                            ft.Row([
                                imagen_list_widget,
                                ft.Column([
                                    ft.Row([
                                        ft.Text(p[1], weight="bold"),
                                        ft.Container(
                                            content=ft.Text("OFERTA", size=8, weight="bold", color="white"),
                                            bgcolor=ft.Colors.AMBER_600,
                                            padding=ft.padding.symmetric(horizontal=4, vertical=1),
                                            border_radius=4,
                                            visible=database.obtener_promocion_activa_producto(p[0], p[3]) is not None if len(p) > 3 else False
                                        )
                                    ], spacing=5),
                                    ft.Text(f"Ref: {p[0]}", size=11)
                                ], spacing=2)
                            ], spacing=15),
                            ft.Row([
                                ft.Text(f"₲{int(p[5]):,}".replace(',', '.'), weight="bold", size=16, color=StyleSystem.SUCCESS),
                                ft.IconButton(ft.Icons.ADD_CIRCLE, icon_color=StyleSystem.PRIMARY, on_click=lambda e, prod=p: self.agregar_al_carrito(e, prod))
                            ], spacing=20)
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        padding=10, border_radius=10, border=ft.border.all(1, ft.Colors.GREY_100), bgcolor=ft.Colors.WHITE
                    )
                )

        if self.estado_vista["grid"]:
            v_content = ft.GridView(
                controls=items, expand=True, max_extent=180, child_aspect_ratio=0.65, 
                spacing=15, run_spacing=15, on_scroll=self.on_scroll_catalogo
            )
        else:
            v_content = ft.ListView(
                controls=items, expand=True, spacing=10, on_scroll=self.on_scroll_catalogo
            )

        # Implementar Marca de Agua
        background = ft.Container()
        if self.logo_patron:
             background = ft.Container(
                 content=ft.Image(src=self.logo_patron, opacity=0.15, width=500, height=500, fit=ft.ImageFit.CONTAIN),
                 alignment=ft.alignment.center,
                 expand=True
             )
        
        self.contenedor_catalogo.content = ft.Stack([
            background,
            v_content
        ], expand=True)

    def on_scroll_catalogo(self, e):
        # e.pixels: distancia recorrida
        # e.max_scroll_extent: total de scroll posible
        if e.pixels >= e.max_scroll_extent - 100: # Cerca del final
            if not self.cargando_mas:
                self.cargando_mas = True
                self.catalogo_offset += self.catalogo_limit
                self.renderizar_catalogo(self.search_field.value, acumulativo=True)
                self.contenedor_catalogo.update()
                self.cargando_mas = False

    def abrir_selector_clientes(self, e):
        self.lista_clientes_dialogo = ft.ListView(expand=True, spacing=5, height=300)
        self.input_busqueda_cliente = ft.TextField(
            hint_text="Buscar por nombre...", 
            autofocus=True, 
            on_change=self.filtrar_clientes_dialogo,
            prefix_icon=ft.Icons.SEARCH
        )
        
        self.dialogo_clientes = ft.AlertDialog(
            title=ft.Text("Seleccionar Cliente"),
            content=ft.Container(
                content=ft.Column([
                    self.input_busqueda_cliente,
                    ft.Divider(),
                    self.lista_clientes_dialogo
                ], spacing=10),
                width=400,
                height=400
            ),
            actions=[
                ft.TextButton("Cliente Ocasional", on_click=self.seleccionar_ocasional),
                ft.TextButton("Cancelar", on_click=lambda _: setattr(self.dialogo_clientes, 'open', False) or self.page_ref.update())
            ]
        )
        
        self.page_ref.overlay.append(self.dialogo_clientes)
        self.dialogo_clientes.open = True
        self.filtrar_clientes_dialogo(None) # Cargar todos inicialmente
        self.page_ref.update()

    def filtrar_clientes_dialogo(self, e):
        filtro = self.input_busqueda_cliente.value if self.input_busqueda_cliente.value else ""
        clientes = database.obtener_clientes(filtro)
        
        self.lista_clientes_dialogo.controls.clear()
        
        for c in clientes:
            # c: (id, nombre, apellido, ...)
            self.lista_clientes_dialogo.controls.append(
                ft.ListTile(
                    leading=ft.Icon(ft.Icons.PERSON),
                    title=ft.Text(f"{c[1]} {c[2]}"),
                    subtitle=ft.Text(f"CI/RUC: {c[0]} - {c[4] or 'Sin ciudad'}"),
                    on_click=lambda e, cli=c: self.seleccionar_cliente(cli)
                )
            )
        
        if e is not None:
            self.dialogo_clientes.update()

    def seleccionar_cliente(self, cliente):
        self.cliente_id = cliente[0]
        self.campo_cliente.value = f"{cliente[1]} {cliente[2]}"
        self.dialogo_clientes.open = False
        self.page_ref.update()

    def seleccionar_ocasional(self, e):
        self.cliente_id = None
        self.campo_cliente.value = "Cliente Ocasional"
        self.dialogo_clientes.open = False
        self.page_ref.update()

    # --- LÓGICA DE COBRO ---

    def abrir_cobrar_dialogo(self, e):
        if not self.carrito:
            self.page_ref.snack_bar = ft.SnackBar(ft.Text("El carrito está vacío"), bgcolor=ft.Colors.RED_600)
            self.page_ref.snack_bar.open = True
            self.page_ref.update()
            return

        # Recalcular total usando la función de vista que ya maneja la lógica de precios
        # Ojo: sum(item["producto"]["precio"] * ...) ya no sirve directo porque el precio varía.
        # Mejor simulamos el calculo basado en la condición actual.
        
        condicion = self.combo_condicion.value
        total = VentasService.calcular_total_carrito(self.carrito, condicion)
        
        # Componentes del Dialogo
        self.txt_total_pagar = ft.Text(f"Total a Pagar:\n₲{int(total):,}".replace(',', '.'), size=25, weight="bold", color=ft.Colors.CYAN_800, text_align="center")
        
        # Campo de Monto Recibido (Solo para Contado)
        self.txt_monto_recibido = ft.TextField(
            label="Monto Recibido", 
            value=str(int(total)),
            prefix_text="₲ ",
            text_size=16,
            keyboard_type=ft.KeyboardType.NUMBER,
            on_change=lambda e: self.calcular_vuelto(total),
            input_filter=ft.InputFilter(allow=True, regex_string=r"[0-9]"),
        )
        
        self.txt_vuelto = ft.Text("Vuelto: ₲0", size=18, weight="bold", color=ft.Colors.GREEN_700)
        
        # Selector de Método de Pago
        condicion_venta = self.combo_condicion.value
        
        # Lógica de selección inicial y disponibilidad
        if condicion_venta == "Crédito":
            self.metodo_pago_seleccionado = "Crédito"
        else:
            self.metodo_pago_seleccionado = "Contado"
        
        # --- PANEL DE CRÉDITO (NUEVO) ---
        self.txt_entrega = ft.TextField(
            label="Monto Entrega", 
            value=str(int(total * 0.5)), # 50% por defecto
            prefix_text="₲ ", 
            expand=True, 
            read_only=False, # Habilitado por defecto
            keyboard_type=ft.KeyboardType.NUMBER,
            on_change=lambda _: actualizar_resumen_cuotas()
        )
        
        def toggle_entrega(e):
            activado = e.control.value
            self.txt_entrega.read_only = not activado
            if activado:
                # Si se activa, podemos dejar el valor que estaba o sugerir el 50%
                try:
                    if float(self.txt_entrega.value or 0) == 0:
                        self.txt_entrega.value = str(int(total * 0.5))
                except:
                    self.txt_entrega.value = str(int(total * 0.5))
            else:
                self.txt_entrega.value = "0"
            
            actualizar_resumen_cuotas()
            self.dialogo_cobrar.update()

        self.sw_entrega = ft.Switch(
            label="¿Entrega Inicial?", 
            value=True, # Activado por defecto
            on_change=toggle_entrega
        )
        
        self.dd_cuotas = ft.Dropdown(
            label="Cantidad de Cuotas",
            value="2",
            options=[ft.dropdown.Option(str(i)) for i in range(1, 13)],
            expand=True,
            on_change=lambda _: actualizar_resumen_cuotas()
        )
        
        self.col_resumen_cuotas = ft.Column(spacing=2)
        
        def actualizar_resumen_cuotas():
            self.col_resumen_cuotas.controls.clear()
            try:
                entrega = float(self.txt_entrega.value or 0) if self.sw_entrega.value else 0
                cant_total = int(self.dd_cuotas.value)
                
                saldo, monto_cuota, venc_list = VentasService.calcular_plan_cuotas(
                    total, entrega, cant_total, con_entrega=self.sw_entrega.value
                )
                
                if total - entrega < 0:
                    self.col_resumen_cuotas.controls.append(ft.Text("La entrega supera el total!", color=StyleSystem.ERROR))
                else:
                    self.col_resumen_cuotas.controls.append(ft.Text(f"Saldo a financiar: ₲{int(saldo):,}".replace(',', '.'), weight="bold"))
                    
                    if venc_list:
                        cant_restante = len(venc_list)
                        self.col_resumen_cuotas.controls.append(ft.Text(f"{cant_restante} cuotas de ₲{int(monto_cuota):,}".replace(',', '.'), color=StyleSystem.PRIMARY))
                        
                        venc_str = ", ".join([v['vencimiento'] for v in venc_list[:2]])
                        self.col_resumen_cuotas.controls.append(ft.Text(f"Vencimientos: {venc_str}{'...' if cant_restante > 2 else ''}", size=11, italic=True))
                    else:
                        self.col_resumen_cuotas.controls.append(ft.Text("Pago total con la entrega.", color=StyleSystem.SUCCESS, weight="bold"))
            except Exception as ex:
                self.col_resumen_cuotas.controls.append(ft.Text(f"Error cálculo: {ex}", size=10, color="red"))
            if self.col_resumen_cuotas.page:
                self.col_resumen_cuotas.update()

        self.contenedor_credito = ft.Column([
            ft.Divider(),
            ft.Text("Configuración de Crédito", weight="bold", color=ft.Colors.CYAN_900),
            ft.Row([self.sw_entrega, self.txt_entrega], alignment="spaceBetween"),
            self.dd_cuotas,
            ft.Container(content=self.col_resumen_cuotas, padding=10, bgcolor=ft.Colors.GREY_50, border_radius=10)
        ], visible=(self.metodo_pago_seleccionado == "Crédito"))

        actualizar_resumen_cuotas()

        self.contenedor_efectivo = ft.Column([
            ft.Divider(),
            self.txt_monto_recibido,
            self.txt_vuelto
        ], visible=(self.metodo_pago_seleccionado == "Contado"))

        def cambiar_metodo(metodo):
            self.metodo_pago_seleccionado = metodo
            for btn in self.botones_pago:
                estilo_activo = (btn.data == metodo)
                btn.bgcolor = ft.Colors.CYAN_100 if estilo_activo else None
                btn.border = ft.border.all(2, ft.Colors.CYAN_700) if estilo_activo else ft.border.all(1, ft.Colors.GREY_300)
                btn.update() 
            
            self.contenedor_efectivo.visible = (metodo == "Contado")
            self.contenedor_credito.visible = (metodo == "Crédito")
            self.dialogo_cobrar.update()

        def crear_boton_pago(texto, icono, color_icono, data):
            # Determinar si el botón debe estar habilitado
            habilitado = True
            if condicion_venta == "Crédito" and data != "Crédito":
                habilitado = False
            elif condicion_venta == "Contado" and data == "Crédito":
                habilitado = False
            
            es_seleccionado = (data == self.metodo_pago_seleccionado)
            
            return ft.Container(
                content=ft.Column([ft.Icon(icono, size=24, color=color_icono), ft.Text(texto, size=11)], alignment="center", spacing=2),
                padding=5, 
                border_radius=10, 
                bgcolor=ft.Colors.CYAN_100 if es_seleccionado else ft.Colors.WHITE, 
                width=80, 
                height=70,
                on_click=lambda e: cambiar_metodo(data) if habilitado else None, 
                data=data,
                border=ft.border.all(2, ft.Colors.CYAN_700) if es_seleccionado else ft.border.all(1, ft.Colors.GREY_300), 
                ink=habilitado, 
                alignment=ft.alignment.center,
                opacity=1.0 if habilitado else 0.4,
                tooltip=None if habilitado else "No disponible para esta condición"
            )

        self.botones_pago = [
            crear_boton_pago("Contado", ft.Icons.MONEY, ft.Colors.GREEN_700, "Contado"),
            crear_boton_pago("QR", ft.Icons.QR_CODE, ft.Colors.BLACK, "QR"),
            crear_boton_pago("Tarjeta", ft.Icons.CREDIT_CARD, ft.Colors.BLUE_700, "Tarjeta"),
            crear_boton_pago("Crédito", ft.Icons.EDIT_NOTE, ft.Colors.PURPLE_700, "Crédito"),
            crear_boton_pago("Transf.", ft.Icons.ACCOUNT_BALANCE, ft.Colors.ORANGE_700, "Transferencia"),
        ]

        self.contenedor_efectivo = ft.Column([
            ft.Divider(),
            self.txt_monto_recibido,
            self.txt_vuelto
        ], visible=(self.metodo_pago_seleccionado == "Contado"))

        self.dialogo_cobrar = ft.AlertDialog(
            title=ft.Text("Finalizar Venta", text_align="center"),
            content=ft.Container(
                width=550,
                content=ft.Column([
                    self.txt_total_pagar,
                    ft.Divider(),
                    ft.Text("Método de Pago:", weight="bold"),
                    ft.Row(self.botones_pago, alignment="center", spacing=10),
                    self.contenedor_efectivo,
                    self.contenedor_credito
                ], spacing=10, scroll=ft.ScrollMode.AUTO)
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda _: setattr(self.dialogo_cobrar, 'open', False) or self.page_ref.update(), style=ft.ButtonStyle(color=ft.Colors.RED_600)),
                ft.ElevatedButton("CONFIRMAR COBRO", on_click=lambda e: self.confirmar_cobro(total), style=ft.ButtonStyle(bgcolor=ft.Colors.GREEN_700, color="white", padding=15))
            ],
            actions_alignment=ft.MainAxisAlignment.CENTER,
            modal=True
        )

        self.page_ref.overlay.append(self.dialogo_cobrar)
        self.dialogo_cobrar.open = True
        self.page_ref.update()

    def calcular_vuelto(self, total):
        try:
            recibido = float(self.txt_monto_recibido.value)
            vuelto = recibido - total
            if vuelto < 0:
                self.txt_vuelto.value = "Falta dinero!"
                self.txt_vuelto.color = ft.Colors.RED_600
            else:
                self.txt_vuelto.value = f"Vuelto: ₲{int(vuelto):,}".replace(',', '.')
                self.txt_vuelto.color = ft.Colors.GREEN_700
        except:
            self.txt_vuelto.value = "..."
        self.dialogo_cobrar.update()

    def confirmar_cobro(self, total):
        # Validar Crédito para Cliente Ocasional
        if self.metodo_pago_seleccionado == "Crédito" and self.cliente_id is None:
            self.page_ref.snack_bar = ft.SnackBar(ft.Text("⚠️ No se puede vender a Crédito a un Cliente Ocasional. Seleccione un cliente."), bgcolor=ft.Colors.ORANGE_700)
            self.page_ref.snack_bar.open = True
            self.page_ref.update()
            return

        monto_recibido = 0
        vuelto = 0
        
        if self.metodo_pago_seleccionado == "Contado":
            try:
                monto_recibido = float(self.txt_monto_recibido.value)
                if monto_recibido < total:
                    self.page_ref.snack_bar = ft.SnackBar(ft.Text("El monto recibido es insuficiente"), bgcolor=ft.Colors.RED_600)
                    self.page_ref.snack_bar.open = True
                    self.page_ref.update()
                    return
                vuelto = monto_recibido - total
            except:
                self.page_ref.snack_bar = ft.SnackBar(ft.Text("Ingrese un monto válido"), bgcolor=ft.Colors.RED_600)
                self.page_ref.snack_bar.open = True
                self.page_ref.update()
                return
        else:
            monto_recibido = total
            vuelto = 0

        # Preparar Datos
        fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cliente_id = self.cliente_id
        
        # VALIDACIÓN DE LÍMITE DE CRÉDITO USANDO SERVICIO
        if self.metodo_pago_seleccionado == "Crédito":
            entrega_val = 0
            try:
                entrega_val = float(self.txt_entrega.value or 0) if self.sw_entrega.value else 0
            except: pass
            
            excede, info = VentasService.validar_limite_credito(cliente_id, total - entrega_val)
            
            if excede:
                def cerrar_alerta_limite(e):
                    self.alerta_limite_credito.open = False
                    self.page_ref.update()
                
                self.alerta_limite_credito = ft.AlertDialog(
                    title=ft.Text("🚫 LÍMITE DE CRÉDITO EXCEDIDO", color=StyleSystem.ERROR),
                    content=ft.Text(
                        f"El cliente ha alcanzado su límite de crédito.\n\n"
                        f"📊 Límite Autorizado: ₲{int(info['limite']):,}\n"
                        f"💰 Deuda Actual: ₲{int(info['deuda_actual']):,}\n"
                        f"🛒 Nueva Venta: ₲{int(info['nuevo_saldo']):,}\n"
                        f"❌ Total Proyectado: ₲{int(info['total_proyectado']):,}\n\n"
                        f"Por favor, solicite un pago o aumente el límite del cliente."
                    ),
                    actions=[ft.TextButton("Entendido", on_click=cerrar_alerta_limite)],
                )
                self.page_ref.overlay.append(self.alerta_limite_credito)
                self.alerta_limite_credito.open = True
                self.page_ref.update()
                return
        
        venta_data = (fecha, cliente_id, total, self.metodo_pago_seleccionado, monto_recibido, vuelto)
        
        # Preparar Plan de Cuotas si es Crédito
        plan_cuotas = []
        entrega = 0
        if self.metodo_pago_seleccionado == "Crédito":
            try:
                entrega = float(self.txt_entrega.value or 0) if self.sw_entrega.value else 0
                cant_total = int(self.dd_cuotas.value)
                saldo = total - entrega
                
                cant_restante = cant_total - 1 if self.sw_entrega.value else cant_total
                
                if cant_restante > 0:
                    monto_cuota = saldo / cant_restante
                    hoy = datetime.datetime.now()
                    for i in range(1, cant_restante + 1):
                        venc = hoy + datetime.timedelta(days=30 * i)
                        plan_cuotas.append({
                            "monto": monto_cuota,
                            "vencimiento": venc.strftime("%Y-%m-%d")
                        })
            except:
                pass

        try:
            # Procesar venta vía Servicio
            venta_id = VentasService.procesar_venta(
                venta_data, self.carrito, self.combo_condicion.value, 
                plan_cuotas=plan_cuotas, entrega=entrega
            )
            
            # Auditoría
            u_id = self.page_ref.session.get("usuario_id")
            u_nom = self.page_ref.session.get("usuario_nombre")
            database.registrar_auditoria(u_id, u_nom, "Venta Realizada", "Ventas", f"Venta #{venta_id} por ₲{int(total):,} ({self.metodo_pago_seleccionado})")
            
            # --- PREPARAR DATOS PARA TICKET ---
            datos_ticket = {
                'id': venta_id,
                'fecha': fecha,
                'cliente': self.campo_cliente.value,
                'total': total,
                'metodo_pago': self.metodo_pago_seleccionado,
                'monto_recibido': monto_recibido,
                'vuelto': vuelto,
                'vendedor': self.page_ref.session.get("usuario_nombre") if self.page_ref.session.get("usuario_nombre") else "Vendedor",
                'entrega': entrega,
                'saldo_pendiente': total - entrega if self.metodo_pago_seleccionado == "Crédito" else 0,
                'cuotas': plan_cuotas
            }
            
            items_ticket = []
            for item in self.carrito:
                p = item['producto']
                cant = item['cantidad']
                
                # Obtener precio según condición de venta actual
                cond = self.combo_condicion.value
                if cond == "Mayorista": precio = p["precio_mayorista"]
                elif cond == "Crédito": precio = p["precio_credito"]
                else: precio = p["precio_contado"]
                
                items_ticket.append({
                    'nombre': p['nombre'],
                    'cantidad': cant,
                    'subtotal': precio * cant
                })

            self.dialogo_cobrar.open = False
            self.page_ref.update()

            # Mostrar Diálogo de Ticket
            dlg_ticket = TicketDialog(self.page_ref, datos_ticket, items_ticket, on_close=lambda: self.limpiar_carrito(None))
            self.page_ref.open(dlg_ticket)
            
        except Exception as ex:
            self.page_ref.snack_bar = ft.SnackBar(ft.Text(f"Error al guardar venta: {str(ex)}"), bgcolor=ft.Colors.RED_600)
            self.page_ref.snack_bar.open = True
            self.page_ref.update()

    def abrir_historial_tickets(self, e):
        """Abre el diálogo de historial de tickets con filtros"""
        
        # Estado para los filtros
        filtro_fecha_activo = {"valor": "hoy"}
        fecha_desde = {"valor": None}
        fecha_hasta = {"valor": None}
        
        # TextField para buscar cliente
        txt_buscar_cliente = ft.TextField(
            hint_text="Buscar por nombre de cliente...",
            prefix_icon=ft.Icons.SEARCH,
            height=45,
            expand=True
        )
        
        # DatePickers para fecha personalizada
        dp_desde = ft.TextField(
            label="Desde",
            hint_text="DD/MM/YYYY",
            prefix_icon=ft.Icons.CALENDAR_TODAY,
            width=150,
            height=45,
            visible=False
        )
        
        dp_hasta = ft.TextField(
            label="Hasta",
            hint_text="DD/MM/YYYY",
            prefix_icon=ft.Icons.CALENDAR_TODAY,
            width=150,
            height=45,
            visible=False
        )
        
        # Tabla de resultados
        tabla_ventas = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID", weight="bold")),
                ft.DataColumn(ft.Text("Fecha", weight="bold")),
                ft.DataColumn(ft.Text("Cliente", weight="bold")),
                ft.DataColumn(ft.Text("Total", weight="bold")),
                ft.DataColumn(ft.Text("Método", weight="bold")),
                ft.DataColumn(ft.Text("Acción", weight="bold")),
            ],
            rows=[]
        )
        
        def cambiar_filtro_fecha(filtro):
            filtro_fecha_activo["valor"] = filtro
            
            hoy = datetime.date.today()
            
            if filtro == "hoy":
                fecha_desde["valor"] = hoy.strftime("%Y-%m-%d")
                fecha_hasta["valor"] = hoy.strftime("%Y-%m-%d")
                dp_desde.visible = False
                dp_hasta.visible = False
            elif filtro == "semana":
                inicio_semana = hoy - datetime.timedelta(days=hoy.weekday())
                fecha_desde["valor"] = inicio_semana.strftime("%Y-%m-%d")
                fecha_hasta["valor"] = hoy.strftime("%Y-%m-%d")
                dp_desde.visible = False
                dp_hasta.visible = False
            elif filtro == "mes":
                fecha_desde["valor"] = hoy.replace(day=1).strftime("%Y-%m-%d")
                fecha_hasta["valor"] = hoy.strftime("%Y-%m-%d")
                dp_desde.visible = False
                dp_hasta.visible = False
            elif filtro == "personalizado":
                dp_desde.visible = True
                dp_hasta.visible = True
                fecha_desde["valor"] = None
                fecha_hasta["valor"] = None
            
            actualizar_chips()
            actualizar_tabla()
            self.page_ref.update()
        
        def actualizar_chips():
            chip_hoy.bgcolor = ft.Colors.CYAN_100 if filtro_fecha_activo["valor"] == "hoy" else None
            chip_semana.bgcolor = ft.Colors.CYAN_100 if filtro_fecha_activo["valor"] == "semana" else None
            chip_mes.bgcolor = ft.Colors.CYAN_100 if filtro_fecha_activo["valor"] == "mes" else None
            chip_personalizado.bgcolor = ft.Colors.CYAN_100 if filtro_fecha_activo["valor"] == "personalizado" else None
        
        def actualizar_tabla():
            # Si es personalizado, parsear las fechas ingresadas
            if filtro_fecha_activo["valor"] == "personalizado":
                try:
                    if dp_desde.value:
                        d, m, y = dp_desde.value.split("/")
                        fecha_desde["valor"] = f"{y}-{m.zfill(2)}-{d.zfill(2)}"
                    if dp_hasta.value:
                        d, m, y = dp_hasta.value.split("/")
                        fecha_hasta["valor"] = f"{y}-{m.zfill(2)}-{d.zfill(2)}"
                except:
                    pass
            
            ventas = database.obtener_ventas_con_filtros(
                fecha_desde=fecha_desde["valor"],
                fecha_hasta=fecha_hasta["valor"],
                cliente_filtro=txt_buscar_cliente.value
            )
            
            tabla_ventas.rows.clear()
            for v in ventas:
                venta_id = v[0]
                fecha = v[1][:10] if len(v[1]) > 10 else v[1]
                total = v[2]
                metodo = v[3]
                cliente = v[6]
                
                tabla_ventas.rows.append(
                    ft.DataRow(cells=[
                        ft.DataCell(ft.Text(str(venta_id))),
                        ft.DataCell(ft.Text(fecha)),
                        ft.DataCell(ft.Text(cliente[:20])),
                        ft.DataCell(ft.Text(f"₲{int(total):,}".replace(',', '.'))),
                        ft.DataCell(ft.Text(metodo)),
                        ft.DataCell(
                            ft.IconButton(
                                icon=ft.Icons.PRINT,
                                tooltip="Reimprimir",
                                on_click=lambda _, vid=venta_id: reimprimir_ticket(vid)
                            )
                        ),
                    ])
                )
            
            self.page_ref.update()
        
        def reimprimir_ticket(venta_id):
            venta_info, items, cuotas = database.obtener_detalle_venta(venta_id)
            
            if not venta_info:
                return
            
            datos_ticket = {
                'id': venta_info[0],
                'fecha': venta_info[1],
                'cliente': venta_info[6],
                'total': venta_info[2],
                'metodo_pago': venta_info[3],
                'monto_recibido': venta_info[4],
                'vuelto': venta_info[5],
                'vendedor': 'Sistema',
                'entrega': 0,
                'saldo_pendiente': 0,
                'cuotas': []
            }
            
            items_ticket = []
            for item in items:
                items_ticket.append({
                    'nombre': item[0],
                    'cantidad': item[1],
                    'subtotal': item[2]
                })
            
            if cuotas:
                cuotas_list = []
                for c in cuotas:
                    cuotas_list.append({'monto': c[0], 'vencimiento': c[1]})
                datos_ticket['cuotas'] = cuotas_list
                if len(cuotas) > 0:
                    datos_ticket['saldo_pendiente'] = sum(c[0] for c in cuotas)
            
            dlg_ticket = TicketDialog(self.page_ref, datos_ticket, items_ticket)
            self.page_ref.open(dlg_ticket)
        
        chip_hoy = ft.Chip(label=ft.Text("Hoy"), on_click=lambda _: cambiar_filtro_fecha("hoy"), bgcolor=ft.Colors.CYAN_100)
        chip_semana = ft.Chip(label=ft.Text("Semana"), on_click=lambda _: cambiar_filtro_fecha("semana"))
        chip_mes = ft.Chip(label=ft.Text("Mes"), on_click=lambda _: cambiar_filtro_fecha("mes"))
        chip_personalizado = ft.Chip(label=ft.Text("Personalizado"), on_click=lambda _: cambiar_filtro_fecha("personalizado"))
        
        txt_buscar_cliente.on_change = lambda _: actualizar_tabla()
        
        def cerrar_dialogo(e):
            dialogo.open = False
            self.page_ref.update()
        
        dialogo = ft.AlertDialog(
            title=ft.Text("📋 Historial de Tickets de Venta"),
            content=ft.Container(
                content=ft.Column([
                    ft.Text("Buscar:", weight="bold", size=12),
                    txt_buscar_cliente,
                    ft.Divider(height=10),
                    ft.Text("Filtrar por fecha:", weight="bold", size=12),
                    ft.Row([chip_hoy, chip_semana, chip_mes, chip_personalizado], wrap=True, spacing=5),
                    ft.Row([dp_desde, dp_hasta], spacing=10),
                    ft.Divider(height=10),
                    ft.Container(
                        content=ft.Column([tabla_ventas], scroll=ft.ScrollMode.ALWAYS),
                        height=400
                    )
                ], tight=True, spacing=10),
                width=700
            ),
            actions=[ft.TextButton("Cerrar", on_click=cerrar_dialogo)],
            actions_alignment=ft.MainAxisAlignment.END
        )
        
        cambiar_filtro_fecha("hoy")
        self.page_ref.open(dialogo)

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
