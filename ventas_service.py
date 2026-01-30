import datetime
import database

class VentasService:
    @staticmethod
    def obtener_precio_segun_condicion(producto, condicion):
        """Retorna el precio unitario basado en la condición de venta."""
        # Soporta diccionario o tupla (tupla: 5=min, 6=may, 7=cred)
        is_dict = isinstance(producto, dict)
        
        if condicion == "Mayorista":
            return producto.get("precio_mayorista", 0) if is_dict else producto[6]
        elif condicion == "Crédito":
            return producto.get("precio_credito", 0) if is_dict else producto[7]
        else:
            return producto.get("precio_contado", 0) if is_dict else producto[5]

    @staticmethod
    def obtener_precio_final_con_promocion(producto, condicion):
        """Calcula el precio unitario aplicando promociones si existen."""
        # Soporta diccionario o tupla
        if isinstance(producto, dict):
            p_id = producto.get("id")
            p_cat = producto.get("categoria")
        else:
            p_id = producto[0]
            p_cat = producto[3] if len(producto) > 3 else None
        
        precio_base = VentasService.obtener_precio_segun_condicion(producto, condicion)
        
        # Buscar promo
        promo = database.obtener_promocion_activa_producto(p_id, p_cat)
        if not promo:
            return precio_base, None
            
        precio_final = precio_base
        if promo["tipo"] == "Porcentaje":
            precio_final = precio_base * (1 - (promo["valor"] / 100))
        elif promo["tipo"] == "Monto Fijo":
            precio_final = max(0, precio_base - promo["valor"])
        elif promo["tipo"] == "2x1":
            # 2x1 es manejado externamente o como 50% de descuento si lleva 2? 
            # Aquí lo marcamos como 2x1 para que la UI sepa
            pass
            
        return precio_final, promo

    @staticmethod
    def calcular_total_carrito(carrito, condicion):
        """Calcula el total general del carrito basado en la condición y aplica promociones."""
        total = 0
        for item in carrito:
            precio_final, promo = VentasService.obtener_precio_final_con_promocion(item["producto"], condicion)
            
            # Caso especial 2x1
            if promo and promo["tipo"] == "2x1":
                cant = item["cantidad"]
                # Pagas 1 por cada 2
                pagables = (cant // 2) + (cant % 2)
                total += pagables * VentasService.obtener_precio_segun_condicion(item["producto"], condicion)
            else:
                total += precio_final * item["cantidad"]
        return total

    @staticmethod
    def calcular_plan_cuotas(total_venta, entrega, cant_cuotas, con_entrega=True):
        """
        Calcula el plan de cuotas.
        Retorna: (saldo_a_financiar, monto_cuota, lista_vencimientos)
        """
        saldo = total_venta - entrega
        if saldo <= 0:
            return 0, 0, []
        
        # Si hay entrega, se descuenta una cuota de la cantidad total seleccionada
        cant_restante = cant_cuotas - 1 if con_entrega else cant_cuotas
        
        if cant_restante <= 0:
            return saldo, 0, []
        
        monto_cuota = saldo / cant_restante
        vencimientos = []
        hoy = datetime.datetime.now()
        
        for i in range(1, cant_restante + 1):
            venc = hoy + datetime.timedelta(days=30 * i)
            vencimientos.append({
                "monto": monto_cuota,
                "vencimiento": venc.strftime("%Y-%m-%d")
            })
            
        return saldo, monto_cuota, vencimientos

    @staticmethod
    def validar_limite_credito(cliente_id, monto_nuevo_saldo):
        """
        Verifica si el cliente excede su límite de crédito.
        Retorna: (excede, datos_limite)
        """
        if not cliente_id:
            return False, None
            
        cliente = database.obtener_cliente_por_id(cliente_id)
        if not cliente:
            return False, None
            
        deuda_actual = cliente.get('deuda_actual', 0)
        limite = cliente.get('limite_credito', 0)
        
        excede = (deuda_actual + monto_nuevo_saldo) > limite
        
        return excede, {
            "limite": limite,
            "deuda_actual": deuda_actual,
            "nuevo_saldo": monto_nuevo_saldo,
            "total_proyectado": deuda_actual + monto_nuevo_saldo
        }

    @staticmethod
    def procesar_venta(venta_data, carrito, condicion, plan_cuotas=None, entrega=0):
        """
        Prepara los detalles y guarda la venta en la DB.
        """
        detalle_data = []
        for item in carrito:
            p = item["producto"]
            cant = item["cantidad"]
            precio = VentasService.obtener_precio_segun_condicion(p, condicion)
            subtotal = precio * cant
            
            # (producto_id, cantidad, precio, subtotal, variante_id)
            detalle_data.append((p["id"], cant, precio, subtotal, p.get("variante_id")))
        
        venta_id = database.guardar_venta(venta_data, detalle_data, plan_cuotas=plan_cuotas, entrega_inicial=entrega)
        return venta_id
