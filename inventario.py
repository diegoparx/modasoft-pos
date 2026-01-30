import flet as ft
import database
import decimal
import os
import shutil

class InventarioView(ft.Column):
    def __init__(self, page: ft.Page, brand_color=ft.Colors.CYAN_800):
        super().__init__(expand=True)
        self.page = page
        self.brand_color = brand_color
        self.config = database.obtener_config()
        self.producto_editando = None
        self.imagen_seleccionada = ""
        self.dialogo_producto = None
        
        # --- Estilo común para TODOS los campos (COMPACTO) ---
        self.field_style = {
            "border_radius": 8,
            "height": 45,
            "text_size": 13,
            "content_padding": 8,
            "border_color": ft.Colors.CYAN_700,
        }

        # --- CAMPOS DE INFORMACIÓN BÁSICA ---
        self.txt_id = ft.TextField(
            label="Código/ID", 
            expand=True,
            **self.field_style
        )
        
        self.txt_stock = ft.TextField(
            label="Stock Inicial", 
            value="0", 
            keyboard_type=ft.KeyboardType.NUMBER,
            expand=True,
            **self.field_style
        )
        
        # Botón de imagen
        self.btn_imagen = ft.ElevatedButton(
            "Imagen",
            icon=ft.Icons.ADD_PHOTO_ALTERNATE,
            height=45,
            expand=True,
            style=ft.ButtonStyle(
                bgcolor=ft.Colors.CYAN_700,
                color=ft.Colors.WHITE,
                shape=ft.RoundedRectangleBorder(radius=8)
            ),
            on_click=self.seleccionar_imagen
        )
        
        self.txt_imagen_info = ft.Text(
            "", 
            size=10, 
            color=ft.Colors.GREEN_700, 
            weight="bold",
            text_align="center"
        )
        
        self.txt_nombre = ft.TextField(
            label="Nombre del Producto", 
            **self.field_style
        )
        
        # Estilo para Dropdown
        self.dropdown_style = self.field_style.copy()
        self.dropdown_style.pop("height", None)

        # DROPDOWN FIJO DE TALLAS (Simple y estable)
        self.dd_talla = ft.Dropdown(
            label="Talla",
            options=[
                ft.dropdown.Option("XS(Extra Pequeño)"),
                ft.dropdown.Option("S(Pequeño)"),
                ft.dropdown.Option("M(Mediano)"),
                ft.dropdown.Option("L(Grande)"),
                ft.dropdown.Option("XL(Extra Grande)"),
                ft.dropdown.Option("XXL(Doble Extra Grande)"),
                ft.dropdown.Option("Único"),
                ft.dropdown.Option("N/A"),
            ],
            value="M(Mediano)",
            expand=True,
            **self.dropdown_style
        )
        self.dd_talla.height = 45

        self.dd_categoria = ft.Dropdown(
            label="Categoría",
            expand=True,
            **self.dropdown_style
        )
        self.dd_categoria.height = 45
        
        self.btn_gestionar_categorias = ft.IconButton(
            icon=ft.Icons.ADD_CIRCLE,
            icon_color=ft.Colors.CYAN_700,
            tooltip="Gestionar Categorías",
            on_click=self.abrir_gestor_categorias
        )

        # DROPDOWN DE PROVEEDORES
        self.dd_proveedor = ft.Dropdown(
            label="Proveedor",
            expand=True,
            **self.dropdown_style
        )
        self.dd_proveedor.height = 45
        
        self.dd_iva = ft.Dropdown(
            label="IVA",
            value="10",
            options=[
                ft.dropdown.Option("10", "10%"),
                ft.dropdown.Option("5", "5%"),
                ft.dropdown.Option("0", "Exento"),
            ],
            expand=True,
            **self.dropdown_style
        )
        self.dd_iva.height = 45
        
        self.dd_temporada = ft.Dropdown(
            label="Temporada",
            value="Permanente",
            options=[
                ft.dropdown.Option("Permanente"),
                ft.dropdown.Option("Primavera-Verano"),
                ft.dropdown.Option("Otoño-Invierno"),
                ft.dropdown.Option("Liquidación / Promo"),
            ],
            expand=True,
            **self.dropdown_style
        )
        self.dd_temporada.height = 45
        
        # --- CAMPOS DE PRECIOS ---
        self.txt_costo = ft.TextField(
            label="Precio de Costo (₲)", 
            value="0", 
            on_change=self.calcular_precios_sugeridos,
            prefix_icon=ft.Icons.MONETIZATION_ON_OUTLINED,
            **self.field_style
        )
        
        # Porcentajes
        self.conf_min = ft.TextField(
            label="% Min", 
            value=str(self.config['porc_min']), 
            on_change=lambda e: self.actualizar_porcentaje('porc_min', e.control.value), 
            expand=True,
            **self.field_style
        )
        
        self.conf_may = ft.TextField(
            label="% May", 
            value=str(self.config['porc_may']), 
            on_change=lambda e: self.actualizar_porcentaje('porc_may', e.control.value), 
            expand=True,
            **self.field_style
        )
        
        self.conf_cred = ft.TextField(
            label="% Cred", 
            value=str(self.config['porc_cred']), 
            on_change=lambda e: self.actualizar_porcentaje('porc_cred', e.control.value), 
            expand=True,
            **self.field_style
        )
        
        # Precios Finales
        self.txt_min = ft.TextField(
            label="Venta Minorista", 
            read_only=True, 
            bgcolor=ft.Colors.CYAN_50, 
            expand=True, 
            **self.field_style
        )
        
        self.txt_may = ft.TextField(
            label="Venta Mayorista", 
            read_only=True, 
            bgcolor=ft.Colors.CYAN_50, 
            expand=True, 
            **self.field_style
        )
        
        self.txt_cred = ft.TextField(
            label="Venta Crédito", 
            read_only=True, 
            bgcolor=ft.Colors.CYAN_50, 
            expand=True, 
            **self.field_style
        )

        # --- BOTONES ---
        # --- BOTONES DE ACCIÓN ---
        self.btn_nuevo_producto = ft.ElevatedButton(
            "NUEVO PRODUCTO",
            icon=ft.Icons.ADD_CIRCLE_OUTLINE,
            on_click=lambda _: self.abrir_dialogo_producto(),
            bgcolor=ft.Colors.GREEN_700,
            color=ft.Colors.WHITE,
            height=45,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10))
        )

        # --- TABLA ---
        self.tabla = ft.DataTable(
            heading_row_color=ft.Colors.CYAN_100,
            column_spacing=15,
            columns=[
                ft.DataColumn(ft.Text("ID", weight="bold")),
                ft.DataColumn(ft.Text("Producto", weight="bold")),
                ft.DataColumn(ft.Text("Tipo", weight="bold")),
                ft.DataColumn(ft.Text("Proveedor", weight="bold")),
                ft.DataColumn(ft.Text("Stock", weight="bold")),
                ft.DataColumn(ft.Text("Precio", weight="bold")),
                ft.DataColumn(ft.Text("Acciones", weight="bold")),
            ],
            rows=[]
        )
        
        # --- DASHBOARD DE ESTADÍSTICAS ---
        self.dash_total_items = self.crear_card_dash("Productos", "0", ft.Icons.INVENTORY_2, ft.Colors.BLUE_700, ft.Colors.BLUE_50)
        self.dash_stock_total = self.crear_card_dash("Prendas Totales", "0", ft.Icons.CONSTRUCTION, ft.Colors.TEAL_700, ft.Colors.TEAL_50)
        self.dash_valor_total = self.crear_card_dash("Inversión", "₲0", ft.Icons.MONETIZATION_ON, ft.Colors.GREEN_700, ft.Colors.GREEN_50)
        self.dash_ganancia = self.crear_card_dash("Ganancia Est.", "₲0", ft.Icons.TRENDING_UP, ft.Colors.ORANGE_700, ft.Colors.ORANGE_50)
        self.dash_bajo_stock = self.crear_card_dash("Stock Crítico", "0", ft.Icons.WARNING_ROUNDED, ft.Colors.RED_700, ft.Colors.RED_50)

        # --- CONTROLES DE BÚSQUEDA e INTELIGENCIA ---
        self.txt_buscar = ft.TextField(
            hint_text="Buscar por nombre o código...",
            prefix_icon=ft.Icons.SEARCH,
            expand=True,
            on_change=self.filtrar_inventario,
            **self.field_style
        )
        
        self.row_inteligencia = ft.Row([
            ft.Text("Inteligencia:", size=12, weight="bold", color=ft.Colors.BLUE_GREY_700),
            ft.Chip(label=ft.Text("MÁS VENDIDOS"), on_click=lambda _: self.filtrar_inteligencia('top'), leading=ft.Icon(ft.Icons.STAR), bgcolor=ft.Colors.AMBER_50),
            ft.Chip(label=ft.Text("LIQUIDACIÓN"), on_click=lambda _: self.filtrar_inteligencia('baja'), leading=ft.Icon(ft.Icons.DISCOUNT), bgcolor=ft.Colors.PINK_50),
            ft.Chip(label=ft.Text("STOCK CRÍTICO"), on_click=lambda _: self.filtrar_inteligencia('critico'), leading=ft.Icon(ft.Icons.REPORT_PROBLEM), bgcolor=ft.Colors.RED_50),
            ft.Chip(label=ft.Text("TODO"), on_click=lambda _: self.actualizar_tabla(), leading=ft.Icon(ft.Icons.ALL_INCLUSIVE), bgcolor=ft.Colors.BLUE_50),
        ], wrap=True, spacing=5)

        self.controls = [self.crear_layout()]
        self.actualizar_tabla()
        self.cargar_categorias() # Cargar categorías inicialmente
        self.cargar_proveedores() # Cargar proveedores inicialmente

    def cargar_proveedores(self):
        provs = database.obtener_proveedores()
        self.dd_proveedor.options = [ft.dropdown.Option(key=str(p[0]), text=p[1]) for p in provs]
        
        # Buscar "Proveedor General" para poner por defecto
        for op in self.dd_proveedor.options:
            if op.text == "Proveedor General":
                self.dd_proveedor.value = op.key
                break
        
        if self.page: self.page.update()

    def categoria_cambiada(self, e):
        cat_nombre = self.dd_categoria.value
        self.container_atributos.controls.clear()
        self.atributos_dinamicos = []
        
        # Buscar atributos para esta categoría
        attrs = database.obtener_atributos_por_categoria(cat_nombre)
        
        # SIMPLIFICACIÓN: Solo usamos el PRIMER atributo (atributo principal)
        if attrs and len(attrs) > 0:
            attr_id, attr_nombre = attrs[0]  # Solo el primero
            valores = database.obtener_valores_por_atributo(attr_id)
            
            if valores:
                # Dropdown para valores predefinidos
                dd = ft.Dropdown(
                    label=f"{attr_nombre} de la variante",
                    options=[ft.dropdown.Option(key=str(v[0]), text=v[1]) for v in valores],
                    expand=True,
                    **self.dropdown_style
                )
                dd.height = 45
                self.atributos_dinamicos.append({"id": attr_id, "control": dd})
                self.container_atributos.controls.append(dd)
            else:
                # TextField para valores libres (ej: Graduación)
                tf = ft.TextField(label=f"{attr_nombre} (escribe el valor)", expand=True, **self.field_style)
                self.atributos_dinamicos.append({"id": attr_id, "control": tf})
                self.container_atributos.controls.append(tf)
            
            self.container_atributos.visible = True
            self.btn_pre_agrear_variante.visible = True
        else:
            # No hay atributos para esta categoría
            self.container_atributos.visible = False
            self.btn_pre_agrear_variante.visible = False

        self.page.update()

    def pre_agregar_variante(self, e):
        # 1. Validar que se hayan seleccionado atributos
        attrs_seleccionados = []
        for item in self.atributos_dinamicos:
            if not item["control"].value and isinstance(item["control"], ft.Dropdown):
                self.mostrar_snack(f"Seleccione {item['control'].label}", ft.Colors.RED_700)
                return
            if not item["control"].value and isinstance(item["control"], ft.TextField):
                self.mostrar_snack(f"Ingrese {item['control'].label}", ft.Colors.RED_700)
                return
            
            # Buscamos el texto del valor si es dropdown
            valor_texto = ""
            if isinstance(item["control"], ft.Dropdown):
                for opt in item["control"].options:
                    if opt.key == item["control"].value:
                        valor_texto = opt.text
                        break
            else:
                valor_texto = item["control"].value

            attrs_seleccionados.append({
                "atributo_id": item["id"], 
                "valor_id": item["control"].value if isinstance(item["control"], ft.Dropdown) else None,
                "valor_texto": valor_texto,
                "nombre_atributo": item["control"].label
            })
            
        # 2. Tomar stock y precios actuales del formulario
        try:
            variante = {
                "sku": self.txt_id.value, 
                "costo": float(self.txt_costo.value.replace('.', '') if self.txt_costo.value else 0),
                "precio_min": float(self.txt_min.value.replace('.', '') if self.txt_min.value else 0),
                "precio_may": float(self.txt_may.value.replace('.', '') if self.txt_may.value else 0),
                "precio_cred": float(self.txt_cred.value.replace('.', '') if self.txt_cred.value else 0),
                "stock": int(self.txt_stock.value if self.txt_stock.value else 0),
                "atributos": attrs_seleccionados
            }
            self.variantes_agregadas.append(variante)
            
            # 3. Mostrar en el preview
            self.actualizar_preview_variantes()
            self.mostrar_snack("Variante agregada a la lista", ft.Colors.CYAN_700)
            
        except Exception as ex:
            self.mostrar_snack(f"Error en datos de variante: {ex}", ft.Colors.RED_700)

    def actualizar_preview_variantes(self):
        self.col_variantes_preview.controls.clear()
        for v in self.variantes_agregadas:
            detalle = " | ".join([f"{a['nombre_atributo']}: {a['valor_texto']}" for a in v.get('atributos', [])])
            # Nota: v['atributos'] puede ser lista vacía si viene de DB edición simple, manejar con cuidado visual
            texto_detalle = detalle if detalle else "Variante Base"
            
            self.col_variantes_preview.controls.append(
                ft.Row([
                    ft.Icon(ft.Icons.CHECK, color=ft.Colors.GREEN, size=16),
                    ft.Text(f"{texto_detalle} (S: {v['stock']})", size=11, expand=True),
                    ft.IconButton(
                        ft.Icons.DELETE_OUTLINE, 
                        icon_size=16, 
                        icon_color=ft.Colors.RED_400,
                        on_click=lambda _, var=v: self.quitar_variante(var)
                    )
                ], spacing=5)
            )
        
        self.col_variantes_preview.visible = len(self.variantes_agregadas) > 0
        self.page.update()

    def quitar_variante(self, variante):
        self.variantes_agregadas.remove(variante)
        self.actualizar_preview_variantes()

    def crear_card_dash(self, titulo, valor, icono, color_texto, color_fondo):
        return ft.Container(
            content=ft.Row([
                ft.Container(
                    content=ft.Icon(icono, color=color_texto, size=24),
                    padding=10, bgcolor=ft.Colors.WHITE, border_radius=10
                ),
                ft.Column([
                    ft.Text(titulo, size=11, color=ft.Colors.GREY_700, weight="bold"),
                    ft.Text(valor, size=16, weight="bold", color=color_texto)
                ], spacing=2)
            ], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
            bgcolor=color_fondo,
            padding=10,
            border_radius=10,
            expand=True
        )

    def seleccionar_imagen(self, e):
        """Abre el diálogo de selección de archivos"""
        def on_result(e: ft.FilePickerResultEvent):
            if e.files:
                self.imagen_seleccionada = e.files[0].path
                self.txt_imagen_info.value = f"✓ {e.files[0].name}"
                self.btn_imagen.style.bgcolor = ft.Colors.GREEN_700
            else:
                self.imagen_seleccionada = ""
                self.txt_imagen_info.value = ""
                self.btn_imagen.style.bgcolor = ft.Colors.CYAN_700
            self.page.update()

        file_picker = ft.FilePicker(on_result=on_result)
        self.page.overlay.append(file_picker)
        self.page.update()
        file_picker.pick_files(
            allowed_extensions=["jpg", "jpeg", "png", "gif"],
            dialog_title="Seleccionar imagen de la prenda"
        )

    def actualizar_porcentaje(self, clave, valor):
        try:
            val = float(valor)
            database.guardar_config(clave, val)
            self.calcular_precios_sugeridos(None)
        except: 
            pass

    def calcular_precios_sugeridos(self, e):
        try:
            costo = float(self.txt_costo.value or 0)
            p_min = float(self.conf_min.value or 0)
            p_may = float(self.conf_may.value or 0)
            p_cred = float(self.conf_cred.value or 0)
            
            self.txt_min.value = f"{int(costo * (1 + p_min/100)):,}".replace(',', '.')
            self.txt_may.value = f"{int(costo * (1 + p_may/100)):,}".replace(',', '.')
            self.txt_cred.value = f"{int(costo * (1 + p_cred/100)):,}".replace(',', '.')
            self.page.update()
        except: 
            pass

    def abrir_dialogo_producto(self, producto=None):
        self.producto_editando = producto[0] if producto else None
        
        # Inicializar campos con valores del producto si es edición
        self.txt_id.value = str(producto[0]) if producto else ""
        self.txt_nombre.value = producto[1] if producto else ""
        self.dd_talla.value = producto[2] if producto and producto[2] else "M(Mediano)"
        self.dd_categoria.value = producto[3] if producto and producto[3] else None
        self.txt_costo.value = str(int(producto[4])) if producto else "0"
        self.txt_stock.value = str(producto[8]) if producto else "0"
        self.imagen_seleccionada = producto[9] if producto and producto[9] else ""
        self.dd_iva.value = str(producto[10]) if producto and len(producto) > 10 else "10"
        self.dd_temporada.value = producto[11] if producto and len(producto) > 11 else "Permanente"
        self.dd_proveedor.value = str(producto[12]) if producto and len(producto) > 12 and producto[12] else None
        
        # Calcular precios si hay costo
        if producto:
            self.calcular_precios_sugeridos(None)
        else:
            self.txt_min.value = "0"
            self.txt_may.value = "0"
            self.txt_cred.value = "0"
            self.txt_imagen_info.value = ""
            self.btn_imagen.style.bgcolor = ft.Colors.CYAN_700

        if self.imagen_seleccionada:
            self.txt_imagen_info.value = "✓ Imagen cargada"
            self.btn_imagen.style.bgcolor = ft.Colors.GREEN_700

        # Crear el diálogo
        titulo = "Editar Producto" if producto else "Nuevo Producto"
        
        self.dialogo_producto = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.Icons.EDIT_NOTE if producto else ft.Icons.ADD_BUSINESS, color=ft.Colors.CYAN_800),
                ft.Text(titulo, weight="bold")
            ], spacing=10),
            content=ft.Container(
                width=500,
                content=ft.Column([
                    ft.Text("Información de Identidad", size=12, weight="bold", color=ft.Colors.CYAN_900),
                    ft.Row([self.txt_id, self.txt_stock, self.btn_imagen], spacing=10),
                    self.txt_imagen_info,
                    self.txt_nombre,
                    ft.Row([self.dd_talla, self.dd_categoria, self.btn_gestionar_categorias], spacing=10),
                    ft.Row([self.dd_proveedor, self.dd_iva, self.dd_temporada], spacing=10),
                    ft.Divider(),
                    ft.Text("Costos y Márgenes", size=12, weight="bold", color=ft.Colors.CYAN_900),
                    self.txt_costo,
                    ft.Row([self.conf_min, self.conf_may, self.conf_cred], spacing=10),
                    ft.Row([self.txt_min, self.txt_may, self.txt_cred], spacing=10),
                ], tight=True, spacing=15, scroll=ft.ScrollMode.AUTO),
            ),
            actions=[
                ft.TextButton("CANCELAR", on_click=lambda _: self.cerrar_dialogo()),
            ] + ([
                ft.ElevatedButton(
                    "AJUSTE RÁPIDO",
                    icon=ft.Icons.INVENTORY_2,
                    bgcolor=ft.Colors.GREEN_700,
                    color=ft.Colors.WHITE,
                    on_click=lambda _: self.abrir_ajuste_stock(producto)
                )
            ] if producto else []) + [
                ft.ElevatedButton(
                    "ACEPTAR Y GUARDAR",
                    icon=ft.Icons.CHECK_CIRCLE,
                    bgcolor=ft.Colors.CYAN_800,
                    color=ft.Colors.WHITE,
                    on_click=self.registrar_producto
                )
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        
        self.page.overlay.append(self.dialogo_producto)
        self.dialogo_producto.open = True
        self.page.update()

    def cerrar_dialogo(self):
        if self.dialogo_producto:
            self.dialogo_producto.open = False
            self.page.update()

    def registrar_producto(self, e):
        if not self.txt_nombre.value or not self.txt_id.value:
            self.mostrar_snack("Complete los campos obligatorios", ft.Colors.RED_700)
            return

        try:
            prod_id = self.txt_id.value.strip()
            datos = (
                prod_id,
                self.txt_nombre.value,
                self.dd_talla.value,
                self.dd_categoria.value,
                float(self.txt_costo.value.replace('.', '') if self.txt_costo.value else 0),
                float(self.txt_min.value.replace('.', '') if self.txt_min.value else 0),
                float(self.txt_may.value.replace('.', '') if self.txt_may.value else 0),
                float(self.txt_cred.value.replace('.', '') if self.txt_cred.value else 0),
                int(self.txt_stock.value if self.txt_stock.value else 0),
                self.imagen_seleccionada,
                int(self.dd_iva.value),
                self.dd_temporada.value,
                int(self.dd_proveedor.value) if self.dd_proveedor.value else None
            )
            
            database.guardar_producto(datos)
            
            # Auditoría
            u_id = self.page.session.get("usuario_id")
            u_nom = self.page.session.get("usuario_nombre")
            accion = "Edidión de Producto" if self.producto_editando else "Nuevo Producto"
            database.registrar_auditoria(u_id, u_nom, accion, "Inventario", f"Producto: {self.txt_nombre.value} (ID: {prod_id})")
            
            self.cerrar_dialogo()
            self.actualizar_tabla()
            
            self.mostrar_snack("Operación exitosa", ft.Colors.GREEN_700)
            
        except Exception as ex:
            self.mostrar_snack(f"Error: {str(ex)}", ft.Colors.RED_700)

    def limpiar_campos(self, e=None):
        pass # Ya se limpia al abrir el diálogo

    # --- GESTIÓN DE CATEGORÍAS ---
    def cargar_categorias(self, select_new=None):
        categorias = database.obtener_categorias()
        self.dd_categoria.options = [ft.dropdown.Option(c[1]) for c in categorias]
        if select_new:
            self.dd_categoria.value = select_new
        elif not self.dd_categoria.value and self.dd_categoria.options:
            self.dd_categoria.value = self.dd_categoria.options[0].key
        if self.page: self.page.update()

    def abrir_gestor_categorias(self, e):
        def agregar_cat(e):
            if txt_nueva.value:
                if database.guardar_categoria(txt_nueva.value):
                    txt_nueva.value = ""
                    refrescar_lista()
                    self.cargar_categorias()
                else:
                    self.page.snack_bar = ft.SnackBar(ft.Text("La categoría ya existe"))
                    self.page.snack_bar.open = True
                    self.page.update()

        def borrar_cat(cat_id, nombre):
            database.eliminar_categoria(cat_id)
            refrescar_lista()
            self.cargar_categorias()

        def refrescar_lista():
            categorias = database.obtener_categorias()
            lista_cats.controls = [
                ft.ListTile(
                    title=ft.Text(c[1]),
                    trailing=ft.IconButton(ft.Icons.DELETE_OUTLINE, on_click=lambda e, cid=c[0], n=c[1]: borrar_cat(cid, n)),
                    dense=True
                ) for c in categorias
            ]
            dlg.update()

        txt_nueva = ft.TextField(label="Nueva Categoría", expand=True)
        lista_cats = ft.Column(scroll=ft.ScrollMode.ALWAYS, height=200)
        
        dlg = ft.AlertDialog(
            title=ft.Text("Gestionar Categorías"),
            content=ft.Column([
                ft.Row([txt_nueva, ft.IconButton(ft.Icons.ADD, on_click=agregar_cat)]),
                ft.Divider(),
                lista_cats
            ], tight=True, width=300),
            actions=[ft.TextButton("Cerrar", on_click=lambda e: self.page.close(dlg))]
        )
        
        self.page.open(dlg)
        refrescar_lista()

    def filtrar_inventario(self, e):
        self.actualizar_tabla(filtro=e.control.value)

    def filtrar_inteligencia(self, modo):
        productos = database.obtener_productos_inteligencia(modo)
        self.actualizar_tabla_manual(productos)
        self.mostrar_snack(f"Filtro aplicado: {modo.upper()}", ft.Colors.BLUE_700)

    def actualizar_tabla(self, filtro=""):
        productos = database.obtener_productos(filtro)
        self.actualizar_tabla_manual(productos)

    def actualizar_tabla_manual(self, productos):
        self.tabla.rows.clear()
        for p in productos:
            btn_ajuste = ft.IconButton(
                icon=ft.Icons.INVENTORY_2,
                icon_color=ft.Colors.GREEN_700,
                tooltip="Ajustar Stock",
                on_click=lambda e, prod=p: self.abrir_ajuste_stock(prod)
            )
            btn_editar = ft.IconButton(
                icon=ft.Icons.EDIT,
                icon_color=ft.Colors.BLUE_700,
                tooltip="Editar",
                on_click=lambda e, prod=p: self.abrir_dialogo_producto(prod)
            )
            btn_eliminar = ft.IconButton(
                icon=ft.Icons.DELETE,
                icon_color=ft.Colors.RED_700,
                tooltip="Eliminar",
                on_click=lambda e, prod_id=p[0]: self.eliminar_producto(e, prod_id)
            )
            
            self.tabla.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(str(p[0]))),
                    ft.DataCell(ft.Text(p[1])),
                    ft.DataCell(ft.Text(p[3] if p[3] else "-", color=ft.Colors.GREY_700)),
                    ft.DataCell(ft.Text(p[13] if len(p) > 13 else "Gral", color=ft.Colors.GREY_600, size=12)),
                    ft.DataCell(ft.Text(str(p[8]), weight="bold")),
                    ft.DataCell(ft.Text(f"₲{int(p[5]):,}".replace(',', '.'), color="green", weight="bold")),
                    ft.DataCell(ft.Row([btn_ajuste, btn_editar, btn_eliminar], spacing=5)),
                ])
            )
        self.page.update()
        self.actualizar_dashboard()

    def eliminar_producto(self, e, prod_id):
        def confirmar_eliminacion(e):
            database.eliminar_producto(prod_id)
            self.mostrar_snack("Producto eliminado correctamente", ft.Colors.RED_700)
            self.actualizar_tabla()
            dlg_confirm.open = False
            self.page.update()

        dlg_confirm = ft.AlertDialog(
            title=ft.Text("Confirmar Eliminación"),
            content=ft.Text("¿Estás seguro de que deseas eliminar este producto? Esta acción no se puede deshacer."),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: setattr(dlg_confirm, "open", False) or self.page.update()),
                ft.ElevatedButton("ELIMINAR", on_click=confirmar_eliminacion, bgcolor=ft.Colors.RED_600, color="white")
            ],
            actions_alignment=ft.MainAxisAlignment.END
        )
        self.page.overlay.append(dlg_confirm)
        dlg_confirm.open = True
        self.page.update()

    def abrir_ajuste_stock(self, producto):
        stock_actual = producto[8]
        self.nuevo_stock_ajuste = stock_actual
        
        txt_stock_vis = ft.Text(str(stock_actual), size=30, weight="bold", color=ft.Colors.CYAN_800)
        
        def cambiar(delta):
            self.nuevo_stock_ajuste += delta
            if self.nuevo_stock_ajuste < 0: self.nuevo_stock_ajuste = 0
            txt_stock_vis.value = str(self.nuevo_stock_ajuste)
            txt_stock_vis.update()
            
        def guardar(e):
            database.actualizar_stock(producto[0], self.nuevo_stock_ajuste)
            self.actualizar_tabla()
            self.mostrar_snack(f"Stock ajustado: {producto[1]}", ft.Colors.GREEN_700)
            dialogo.open = False
            self.page.update()

        dialogo = ft.AlertDialog(
            title=ft.Text("Ajustar Stock", text_align="center"),
            content=ft.Column([
                ft.Text(producto[1], size=16, weight="bold"),
                ft.Divider(),
                ft.Row([
                    ft.IconButton(ft.Icons.REMOVE_CIRCLE, icon_color=ft.Colors.RED_400, icon_size=40, on_click=lambda _: cambiar(-1)),
                    ft.Container(content=txt_stock_vis, padding=10),
                    ft.IconButton(ft.Icons.ADD_CIRCLE, icon_color=ft.Colors.GREEN_400, icon_size=40, on_click=lambda _: cambiar(1)),
                ], alignment="center", spacing=20),
                ft.Text("Presiona +/- para cambiar el inventario", size=11, color=ft.Colors.GREY_600)
            ], horizontal_alignment="center", tight=True, height=180),
            actions=[
                ft.TextButton("CANCELAR", on_click=lambda _: setattr(dialogo, 'open', False) or self.page.update()),
                ft.ElevatedButton("GUARDAR CAMBIO", bgcolor=ft.Colors.CYAN_700, color="white", on_click=guardar)
            ],
            actions_alignment=ft.MainAxisAlignment.CENTER
        )
        
        self.page.overlay.append(dialogo)
        dialogo.open = True
        self.page.update()

    def actualizar_dashboard(self):
        stats = database.obtener_estadisticas_inventario()
        
        # Helper interno
        def set_val(card, val):
            card.content.controls[1].controls[1].value = val

        set_val(self.dash_total_items, str(stats['items']))
        set_val(self.dash_stock_total, str(stats['stock_total']))
        set_val(self.dash_valor_total, f"₲{int(stats['valor']):,}".replace(',', '.'))
        set_val(self.dash_ganancia, f"₲{int(stats['ganancia']):,}".replace(',', '.'))
        set_val(self.dash_bajo_stock, str(stats['bajo_stock']))
        
        if stats['bajo_stock'] > 0:
            self.dash_bajo_stock.border = ft.border.all(2, ft.Colors.RED_400)
        else:
             self.dash_bajo_stock.border = None
             
        if self.dash_total_items.page:
            self.dash_total_items.update()
            self.dash_stock_total.update()
            self.dash_valor_total.update()
            self.dash_ganancia.update()
            self.dash_bajo_stock.update()

    def mostrar_snack(self, texto, color):
        self.page.snack_bar = ft.SnackBar(ft.Text(texto), bgcolor=color)
        self.page.snack_bar.open = True
        self.page.update()

    def crear_layout(self):
        # PANEL DE TABLA (ÚNICO)
        panel_tabla = ft.Container(
            expand=True,
            padding=20,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            border=ft.border.all(1, ft.Colors.GREY_200),
            shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK)),
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.LIST_ALT_ROUNDED, color=ft.Colors.CYAN_800, size=22),
                    ft.Text("Inventario en Tiempo Real", size=16, weight="bold", color=ft.Colors.CYAN_900),
                    ft.Text("(Viendo últimos 100)", size=11, color=ft.Colors.GREY_600, italic=True),
                    ft.Container(expand=True),
                    self.txt_buscar,
                    ft.Container(width=10),
                    self.btn_nuevo_producto
                ], alignment=ft.MainAxisAlignment.CENTER, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                
                self.row_inteligencia,
                ft.Divider(height=5),
                
                ft.Container(
                    content=ft.Column([self.tabla], scroll=ft.ScrollMode.ALWAYS),
                    expand=True,
                ),
                ft.Divider(height=5),
                ft.Row([
                    self.dash_total_items,
                    self.dash_stock_total,
                    self.dash_valor_total,
                    self.dash_ganancia,
                    self.dash_bajo_stock
                ], spacing=10)
            ], spacing=8)
        )


        return ft.Container(
            padding=15,
            content=ft.Column([
                 panel_tabla
            ]),
            expand=True
        )