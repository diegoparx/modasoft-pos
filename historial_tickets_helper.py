import flet as ft
import database
import datetime
from ticket_service import TicketDialog

def abrir_historial_tickets(self, e):
    """Abre el diálogo de historial de tickets con filtros"""
    
    # Estado para los filtros
    filtro_fecha_activo = "hoy"
    filtro_cliente = ""
    fecha_desde = None
    fecha_hasta = None
    
    # TextField para buscar cliente
    txt_buscar_cliente = ft.TextField(
        hint_text="Buscar por nombre de cliente...",
        prefix_icon=ft.Icons.SEARCH,
        height=45,
        expand=True,
        on_change=lambda _: actualizar_tabla()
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
        nonlocal filtro_fecha_activo, fecha_desde, fecha_hasta
        filtro_fecha_activo = filtro
        
        hoy = datetime.date.today()
        
        if filtro == "hoy":
            fecha_desde = hoy.strftime("%Y-%m-%d")
            fecha_hasta = hoy.strftime("%Y-%m-%d")
            dp_desde.visible = False
            dp_hasta.visible = False
        elif filtro == "semana":
            inicio_semana = hoy - datetime.timedelta(days=hoy.weekday())
            fecha_desde = inicio_semana.strftime("%Y-%m-%d")
            fecha_hasta = hoy.strftime("%Y-%m-%d")
            dp_desde.visible = False
            dp_hasta.visible = False
        elif filtro == "mes":
            fecha_desde = hoy.replace(day=1).strftime("%Y-%m-%d")
            fecha_hasta = hoy.strftime("%Y-%m-%d")
            dp_desde.visible = False
            dp_hasta.visible = False
        elif filtro == "personalizado":
            dp_desde.visible = True
            dp_hasta.visible = True
            fecha_desde = None
            fecha_hasta = None
        
        actualizar_chips()
        actualizar_tabla()
        self.page_ref.update()
    
    def actualizar_chips():
        chip_hoy.bgcolor = ft.Colors.CYAN_100 if filtro_fecha_activo == "hoy" else None
        chip_semana.bgcolor = ft.Colors.CYAN_100 if filtro_fecha_activo == "semana" else None
        chip_mes.bgcolor = ft.Colors.CYAN_100 if filtro_fecha_activo == "mes" else None
        chip_personalizado.bgcolor = ft.Colors.CYAN_100 if filtro_fecha_activo == "personalizado" else None
    
    def actualizar_tabla():
        nonlocal fecha_desde, fecha_hasta
        
        # Si es personalizado, parsear las fechas ingresadas
        if filtro_fecha_activo == "personalizado":
            try:
                if dp_desde.value:
                    d, m, y = dp_desde.value.split("/")
                    fecha_desde = f"{y}-{m.zfill(2)}-{d.zfill(2)}"
                if dp_hasta.value:
                    d, m, y = dp_hasta.value.split("/")
                    fecha_hasta = f"{y}-{m.zfill(2)}-{d.zfill(2)}"
            except:
                pass
        
        ventas = database.obtener_ventas_con_filtros(
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            cliente_filtro=txt_buscar_cliente.value
        )
        
        tabla_ventas.rows.clear()
        for v in ventas:
            venta_id = v[0]
            fecha = v[1][:10] if len(v[1]) > 10 else v[1]  # Solo fecha, sin hora
            total = v[2]
            metodo = v[3]
            cliente = v[6]
            
            tabla_ventas.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(str(venta_id))),
                    ft.DataCell(ft.Text(fecha)),
                    ft.DataCell(ft.Text(cliente[:20])),  # Truncar si es muy largo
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
        # Obtener detalles completos de la venta
        venta_info, items, cuotas = database.obtener_detalle_venta(venta_id)
        
        if not venta_info:
            return
        
        # Preparar datos para el ticket
        datos_ticket = {
            'id': venta_info[0],
            'fecha': venta_info[1],
            'cliente': venta_info[6

],
            'total': venta_info[2],
            'metodo_pago': venta_info[3],
            'monto_recibido': venta_info[4],
            'vuelto': venta_info[5],
            'vendedor': 'Sistema',
            'entrega': 0,
            'saldo_pendiente': 0,
            'cuotas': []
        }
        
        # Preparar items
        items_ticket = []
        for item in items:
            items_ticket.append({
                'nombre': item[0],
                'cantidad': item[1],
                'subtotal': item[2]
            })
        
        # Preparar cuotas si existen
        if cuotas:
            cuotas_list = []
            for c in cuotas:
                cuotas_list.append({
                    'monto': c[0],
                    'vencimiento': c[1]
                })
            datos_ticket['cuotas'] = cuotas_list
            if len(cuotas) > 0:
                datos_ticket['saldo_pendiente'] = sum(c[0] for c in cuotas)
        
        # Abrir diálogo de ticket
        dlg_ticket = TicketDialog(self.page_ref, datos_ticket, items_ticket)
        self.page_ref.open(dlg_ticket)
    
    # Chips de filtro de fecha
    chip_hoy = ft.Chip(
        label=ft.Text("Hoy"),
        on_click=lambda _: cambiar_filtro_fecha("hoy"),
        bgcolor=ft.Colors.CYAN_100
    )
    chip_semana = ft.Chip(
        label=ft.Text("Semana"),
        on_click=lambda _: cambiar_filtro_fecha("semana")
    )
    chip_mes = ft.Chip(
        label=ft.Text("Mes"),
        on_click=lambda _: cambiar_filtro_fecha("mes")
    )
    chip_personalizado = ft.Chip(
        label=ft.Text("Personalizado"),
        on_click=lambda _: cambiar_filtro_fecha("personalizado")
    )
    
    # Crear diálogo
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
    
    # Abrir el diálogo y cargar datos iniciales
    cambiar_filtro_fecha("hoy")  # Filtro por defecto
    self.page_ref.open(dialogo)
