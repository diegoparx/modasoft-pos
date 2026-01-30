import sqlite3
import datetime
import shutil
import os
import bcrypt
from contextlib import contextmanager

def conectar():
    conn = sqlite3.connect("tienda_ropa.db", check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

@contextmanager
def db_session():
    """Manager de contexto para asegurar que la conexión se cierre y se manejen errores."""
    conn = conectar()
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

# --- FUNCIONES DE SEGURIDAD ---
def hash_password(password):
    """Genera un hash seguro para la contraseña."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def check_password(password, hashed_password):
    """Verifica si la contraseña coincide con el hash."""
    try:
        return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))
    except:
        return False

def inicializar_db():
    with db_session() as conn:
        cursor = conn.cursor()
        
        # Tabla de Usuarios (Aseguramos que exista)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                nombre_completo TEXT,
                rol TEXT DEFAULT 'Vendedor' -- 'Admin' o 'Vendedor'
            )
        """)
        
        # Verificar si el admin necesita ser hasheado o creado
        cursor.execute("SELECT password FROM usuarios WHERE username = ?", ("admin",))
        admin_data = cursor.fetchone()
        
        if not admin_data:
            # Crear admin por defecto con hash
            pwd_hash = hash_password("admin123")
            cursor.execute("INSERT INTO usuarios (username, password, nombre_completo, rol) VALUES (?, ?, ?, ?)", 
                           ("admin", pwd_hash, "Administrador del Sistema", "Admin"))
        else:
            # Si el password mide menos de 20 caracteres probablemente no es un hash (ej. 'admin123')
            # Los hashes de bcrypt suelen ser largos (~60 char)
            actual_pwd = admin_data[0]
            if len(actual_pwd) < 20:
                new_hash = hash_password(actual_pwd)
                cursor.execute("UPDATE usuarios SET password = ? WHERE username = ?", (new_hash, "admin"))

        # Tabla de Productos (NUEVO: id como TEXT para soportar ceros iniciales)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS productos (
                id TEXT PRIMARY KEY,
                nombre TEXT NOT NULL,
                talla TEXT,
                categoria TEXT,
                costo REAL,
                precio_min REAL,
                precio_may REAL,
                precio_cred REAL,
                stock INTEGER,
                imagen TEXT,
                iva INTEGER DEFAULT 10,
                temporada TEXT DEFAULT 'Permanente',
                proveedor_id INTEGER
            )
        """)
        
        # Tabla de Categorías
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS categorias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT UNIQUE NOT NULL
            )
        """)

        # Migración: Verificar si faltan columnas en tabla productos
        cursor.execute("PRAGMA table_info(productos)")
        columnas_info = cursor.fetchall()
        columnas = [col[1] for col in columnas_info]
        id_type = next((col[2] for col in columnas_info if col[1] == 'id'), 'INTEGER')

        # Migración Crítica: Cambiar id de INTEGER a TEXT si es necesario
        if id_type.upper() == 'INTEGER':
            cursor.execute("PRAGMA foreign_keys = OFF") # Desactivar FKs temporalmente
            cursor.execute("DROP TABLE IF EXISTS productos_new") # Limpiar intento fallido previo
            cursor.execute("CREATE TABLE productos_new (id TEXT PRIMARY KEY, nombre TEXT NOT NULL, talla TEXT, categoria TEXT, costo REAL, precio_min REAL, precio_may REAL, precio_cred REAL, stock INTEGER, imagen TEXT, iva INTEGER DEFAULT 10, temporada TEXT DEFAULT 'Permanente', proveedor_id INTEGER)")
            cursor.execute("INSERT INTO productos_new SELECT CAST(id AS TEXT), nombre, talla, categoria, costo, precio_min, precio_may, precio_cred, stock, imagen, iva, temporada, proveedor_id FROM productos")
            cursor.execute("DROP TABLE productos")
            cursor.execute("ALTER TABLE productos_new RENAME TO productos")
            cursor.execute("PRAGMA foreign_keys = ON") # Reactivar FKs
            
            # Refrescar info de columnas tras migración
            cursor.execute("PRAGMA table_info(productos)")
            columnas = [col[1] for col in cursor.fetchall()]
        
        # Renombrar tipo a categoria si existe
        if 'tipo' in columnas and 'categoria' not in columnas:
            cursor.execute("ALTER TABLE productos RENAME COLUMN tipo TO categoria")
        elif 'categoria' not in columnas:
            cursor.execute("ALTER TABLE productos ADD COLUMN categoria TEXT")
        if 'iva' not in columnas:
            cursor.execute("ALTER TABLE productos ADD COLUMN iva INTEGER DEFAULT 10")
        if 'temporada' not in columnas:
            cursor.execute("ALTER TABLE productos ADD COLUMN temporada TEXT DEFAULT 'Permanente'")
        if 'proveedor_id' not in columnas:
            cursor.execute("ALTER TABLE productos ADD COLUMN proveedor_id INTEGER")
        
        # Insertar categorías iniciales si la tabla está vacía
        cursor.execute("SELECT COUNT(*) FROM categorias")
        if cursor.fetchone()[0] == 0:
            categorias_iniciales = [
                ("Camisas",), ("Remeras",), ("Shorts",), 
                ("Vaqueros",), ("Lentes",), ("Calzados",), ("Otros",)
            ]
            cursor.executemany("INSERT INTO categorias (nombre) VALUES (?)", categorias_iniciales)

        # Insertar Proveedor General por defecto si no existe
        cursor.execute("SELECT COUNT(*) FROM proveedores")
        if cursor.fetchone()[0] == 0:
            cursor.execute("INSERT INTO proveedores (nombre, rubro) VALUES (?, ?)", ("Proveedor General", "Varios"))
        
        # Tabla de Clientes
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                apellido TEXT NOT NULL,
                fecha_nacimiento TEXT,
                ciudad TEXT,
                direccion TEXT,
                telefono TEXT,
                email TEXT,
                tipo_cliente TEXT DEFAULT 'Contado',
                limite_credito REAL DEFAULT 0,
                deuda_actual REAL DEFAULT 0
            )
        """)
        
        # Tabla de Pagos de Clientes (Cobranzas)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pagos_clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente_id INTEGER,
                fecha TEXT,
                monto REAL,
                nota TEXT,
                FOREIGN KEY(cliente_id) REFERENCES clientes(id)
            )
        """)
        
        # Tabla de Configuración (Porcentajes)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS configuracion (
                clave TEXT PRIMARY KEY,
                valor REAL
            )
        """)
        
        # Valores por defecto para porcentajes si no existen
        cursor.execute("INSERT OR IGNORE INTO configuracion VALUES ('porc_min', 50.0)")
        cursor.execute("INSERT OR IGNORE INTO configuracion VALUES ('porc_may', 30.0)")
        cursor.execute("INSERT OR IGNORE INTO configuracion VALUES ('porc_cred', 80.0)")
        
        # Configuración para última ciudad usada (como texto, no número)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS config_texto (
                clave TEXT PRIMARY KEY,
                valor TEXT
            )
        """)
        cursor.execute("INSERT OR IGNORE INTO config_texto VALUES ('ultima_ciudad', '')")
        
        # Valores de Negocio por defecto
        cursor.execute("INSERT OR IGNORE INTO config_texto VALUES ('negocio_nombre', 'ModaSoft POS')")
        cursor.execute("INSERT OR IGNORE INTO config_texto VALUES ('negocio_direccion', 'Calle Principal 123')")
        cursor.execute("INSERT OR IGNORE INTO config_texto VALUES ('negocio_telefono', '0981-000-000')")
        cursor.execute("INSERT OR IGNORE INTO config_texto VALUES ('negocio_logo', '')")
        cursor.execute("INSERT OR IGNORE INTO config_texto VALUES ('color_sidebar', '#E0F7FA')") # Cyan 100 por defecto
        cursor.execute("INSERT OR IGNORE INTO config_texto VALUES ('preferencia_vista_ventas', 'grid')")
        cursor.execute("INSERT OR IGNORE INTO config_texto VALUES ('tema_modo', 'light')")
        cursor.execute("INSERT OR IGNORE INTO config_texto VALUES ('backup_habilitado', '0')")
        cursor.execute("INSERT OR IGNORE INTO config_texto VALUES ('backup_frecuencia', 'Diario')")
        cursor.execute("INSERT OR IGNORE INTO config_texto VALUES ('backup_ruta', '')")
        
        # Configuraciones de Actualizaciones
        cursor.execute("INSERT OR IGNORE INTO config_texto VALUES ('github_repo', '')")
        cursor.execute("INSERT OR IGNORE INTO config_texto VALUES ('auto_check_updates', '0')")
        cursor.execute("INSERT OR IGNORE INTO config_texto VALUES ('last_update_check', '')")

        # Tabla de Ventas
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ventas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT,
                cliente_id INTEGER,
                total REAL,
                metodo_pago TEXT,
                monto_recibido REAL,
                vuelto REAL
            )
        """)

        # Tabla de Detalle de Ventas (producto_id como TEXT)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ventas_detalle (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                venta_id INTEGER,
                producto_id TEXT,
                cantidad INTEGER,
                precio_unitario REAL,
                subtotal REAL,
                variante_id INTEGER,
                FOREIGN KEY(venta_id) REFERENCES ventas(id),
                FOREIGN KEY(variante_id) REFERENCES producto_variantes(id)
            )
        """)
        
        # Migración: Verificar si ventas_detalle tiene variante_id
        cursor.execute("PRAGMA table_info(ventas_detalle)")
        cols_vd = [col[1] for col in cursor.fetchall()]
        if 'variante_id' not in cols_vd:
            cursor.execute("ALTER TABLE ventas_detalle ADD COLUMN variante_id INTEGER")

        # Tabla de Proveedores
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS proveedores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                contacto_vendedor TEXT,
                telefono TEXT,
                email TEXT,
                direccion TEXT,
                ciudad TEXT,
                rubro TEXT,
                observaciones TEXT
            )
        """)

        # Tabla de Gastos
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS gastos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT,
                descripcion TEXT,
                monto REAL,
                categoria TEXT
            )
        """)

        # Tabla de Sesiones de Caja
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS caja_sesiones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha_apertura TEXT,
                monto_apertura REAL,
                fecha_cierre TIMESTAMP,
                monto_esperado REAL,
                monto_real REAL,
                diferencia REAL,
                estado TEXT DEFAULT 'Abierta'
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS auditoria (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                usuario_id INTEGER,
                usuario_nombre TEXT,
                accion TEXT,
                modulo TEXT,
                detalle TEXT,
                ip TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS promociones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT,
                tipo TEXT, -- 'Porcentaje', 'Monto Fijo', '2x1'
                valor REAL,
                categoria_id INTEGER,
                producto_id TEXT,
                fecha_inicio TEXT,
                fecha_fin TEXT,
                estado TEXT DEFAULT 'Activo',
                FOREIGN KEY(categoria_id) REFERENCES categorias(id),
                FOREIGN KEY(producto_id) REFERENCES productos(id)
            )
        """)
        
        # Migración para caja_sesiones
        cursor.execute("PRAGMA table_info(caja_sesiones)")
        cols_caja = [col[1] for col in cursor.fetchall()]
        if 'monto_esperado' not in cols_caja:
            cursor.execute("ALTER TABLE caja_sesiones ADD COLUMN monto_esperado REAL")
        if 'monto_real' not in cols_caja:
            cursor.execute("ALTER TABLE caja_sesiones ADD COLUMN monto_real REAL")
        if 'diferencia' not in cols_caja:
            cursor.execute("ALTER TABLE caja_sesiones ADD COLUMN diferencia REAL")

        # --- NUEVAS TABLAS PARA ATRIBUTOS DINÁMICOS Y VARIANTES ---
        
        # 1. Atributos
        cursor.execute("CREATE TABLE IF NOT EXISTS atributos (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT UNIQUE NOT NULL)")

        # 2. Valores de Atributos
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS atributo_valores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                atributo_id INTEGER,
                valor TEXT NOT NULL,
                UNIQUE(atributo_id, valor),
                FOREIGN KEY(atributo_id) REFERENCES atributos(id)
            )
        """)

        # 3. Relación Categoría-Atributo
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS categoria_atributos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                categoria_id INTEGER,
                atributo_id INTEGER,
                UNIQUE(categoria_id, atributo_id),
                FOREIGN KEY(categoria_id) REFERENCES categorias(id),
                FOREIGN KEY(atributo_id) REFERENCES atributos(id)
            )
        """)

        # --- LIMPIEZA PROFUNDA DE DUPLICADOS (Normalización) ---
        
        # A. Normalizar ATRIBUTOS (mapear duplicados por nombre al ID más bajo)
        cursor.execute("SELECT nombre, MIN(id) FROM atributos GROUP BY nombre HAVING COUNT(*) > 1")
        duplicados_attr = cursor.fetchall()
        for nombre, min_id in duplicados_attr:
            # Actualizar todas las tablas que apuntan a este atributo
            cursor.execute("UPDATE atributo_valores SET atributo_id = ? WHERE atributo_id IN (SELECT id FROM atributos WHERE nombre = ? AND id != ?)", (min_id, nombre, min_id))
            cursor.execute("UPDATE categoria_atributos SET atributo_id = ? WHERE atributo_id IN (SELECT id FROM atributos WHERE nombre = ? AND id != ?)", (min_id, nombre, min_id))
            cursor.execute("UPDATE variante_atributos SET atributo_id = ? WHERE atributo_id IN (SELECT id FROM atributos WHERE nombre = ? AND id != ?)", (min_id, nombre, min_id))
            # Borrar duplicados
            cursor.execute("DELETE FROM atributos WHERE nombre = ? AND id != ?", (nombre, min_id))

        # B. Normalizar VALORES (mapear duplicados por atributo_id y valor al ID más bajo)
        cursor.execute("SELECT atributo_id, valor, MIN(id) FROM atributo_valores GROUP BY atributo_id, valor HAVING COUNT(*) > 1")
        duplicados_val = cursor.fetchall()
        for attr_id, valor, min_id in duplicados_val:
            cursor.execute("UPDATE variante_atributos SET valor_id = ? WHERE valor_id IN (SELECT id FROM atributo_valores WHERE atributo_id = ? AND valor = ? AND id != ?)", (min_id, attr_id, valor, min_id))
            cursor.execute("DELETE FROM atributo_valores WHERE atributo_id = ? AND valor = ? AND id != ?", (attr_id, valor, min_id))

        # C. Limpiar relaciones Categoría-Atributo duplicadas
        cursor.execute("DELETE FROM categoria_atributos WHERE id NOT IN (SELECT MIN(id) FROM categoria_atributos GROUP BY categoria_id, atributo_id)")

        # 4. Tablas de Variantes y Relaciones
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS producto_variantes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                producto_id INTEGER,
                sku TEXT,
                costo REAL,
                precio_min REAL,
                precio_may REAL,
                precio_cred REAL,
                stock INTEGER DEFAULT 0,
                FOREIGN KEY(producto_id) REFERENCES productos(id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS variante_atributos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                variante_id INTEGER,
                atributo_id INTEGER,
                valor_id INTEGER,
                FOREIGN KEY(variante_id) REFERENCES producto_variantes(id),
                FOREIGN KEY(atributo_id) REFERENCES atributos(id),
                FOREIGN KEY(valor_id) REFERENCES atributo_valores(id)
            )
        """)

        # --- SEED DATA (Datos Iniciales) ---
        
        # 1. Insertar Atributos base si no existen
        atributos_base = ["Talle", "Color", "Número", "Tipo", "Graduación"]
        for attr in atributos_base:
            cursor.execute("INSERT OR IGNORE INTO atributos (nombre) VALUES (?)", (attr,))
        
        # 2. Mapear Atributos a Categorías existentes
        # Nota: Usamos nombres de categorías del seed anterior (Camisas, Remeras, etc.)
        mapeo_cat_attr = {
            "Camisas": ["Talle", "Color"],
            "Remeras": ["Talle", "Color"],
            "Vaqueros": ["Talle", "Color"],
            "Shorts": ["Talle", "Color"],
            "Calzados": ["Número", "Color"],
            "Lentes": ["Tipo", "Color", "Graduación"]
        }
        
        for cat_nombre, attrs in mapeo_cat_attr.items():
            cursor.execute("SELECT id FROM categorias WHERE nombre = ?", (cat_nombre,))
            cat_res = cursor.fetchone()
            if cat_res:
                cat_id = cat_res[0]
                for attr_nombre in attrs:
                    cursor.execute("SELECT id FROM atributos WHERE nombre = ?", (attr_nombre,))
                    attr_res = cursor.fetchone()
                    if attr_res:
                        attr_id = attr_res[0]
                        cursor.execute("INSERT OR IGNORE INTO categoria_atributos (categoria_id, atributo_id) VALUES (?, ?)", (cat_id, attr_id))

        # 3. Insertar Valores de ejemplo para Talle (XS-XXL) y otros
        # (Opcional, se pueden cargar via UI, pero metemos los básicos)
        cursor.execute("SELECT id FROM atributos WHERE nombre = 'Talle'")
        talle_id = cursor.fetchone()
        if talle_id:
            for v in ["XS", "S", "M", "L", "XL", "XXL"]:
                cursor.execute("INSERT OR IGNORE INTO atributo_valores (atributo_id, valor) VALUES (?, ?)", (talle_id[0], v))

        cursor.execute("SELECT id FROM atributos WHERE nombre = 'Tipo'")
        tipo_id = cursor.fetchone()
        if tipo_id:
            for v in ["Sol", "Receta"]:
                cursor.execute("INSERT OR IGNORE INTO atributo_valores (atributo_id, valor) VALUES (?, ?)", (tipo_id[0], v))

        # Tabla de Cuotas de Ventas (NUEVO)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ventas_cuotas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                venta_id INTEGER,
                cliente_id INTEGER,
                nro_cuota INTEGER,
                monto REAL,
                fecha_vencimiento TEXT,
                estado TEXT DEFAULT 'PENDIENTE',
                FOREIGN KEY(venta_id) REFERENCES ventas(id)
            )
        """)

def obtener_productos(filtro="", limit=50, offset=0):
    conn = conectar()
    cursor = conn.cursor()
    # Query que une productos con proveedores
    query_base = """
        SELECT 
            p.id, p.nombre, p.talla, p.categoria, p.costo, p.precio_min, p.precio_may, p.precio_cred,
            p.stock, p.imagen, p.iva, p.temporada, p.proveedor_id,
            COALESCE(prov.nombre, 'Sin Proveedor') as proveedor_nombre
        FROM productos p
        LEFT JOIN proveedores prov ON p.proveedor_id = prov.id
    """
    
    if filtro:
        query = query_base + " WHERE CAST(p.id AS TEXT) LIKE ? OR p.nombre LIKE ? ORDER BY p.id DESC LIMIT ? OFFSET ?"
        cursor.execute(query, (f"%{filtro}%", f"%{filtro}%", limit, offset))
    else:
        query = query_base + " ORDER BY p.id DESC LIMIT ? OFFSET ?"
        cursor.execute(query, (limit, offset))
        
    res = cursor.fetchall()
    conn.close()
    return res

def guardar_producto(datos):
    conn = conectar()
    cursor = conn.cursor()
    # datos: (id, nombre, talla, categoria, costo, p_min, p_may, p_cred, stock, imagen, iva, temporada, proveedor_id)
    cursor.execute("""
        INSERT OR REPLACE INTO productos (id, nombre, talla, categoria, costo, precio_min, precio_may, precio_cred, stock, imagen, iva, temporada, proveedor_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, datos)
    conn.commit()
    conn.close()

def obtener_atributos_por_categoria(cat_nombre):
    """Retorna lista de atributos (id, nombre) asociados a una categoría por su nombre"""
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.id, a.nombre 
        FROM atributos a
        JOIN categoria_atributos ca ON a.id = ca.atributo_id
        JOIN categorias c ON ca.categoria_id = c.id
        WHERE c.nombre = ?
    """, (cat_nombre,))
    res = cursor.fetchall()
    conn.close()
    return res

def obtener_valores_por_atributo(attr_id):
    """Retorna lista de valores predefinidos (id, valor) para un atributo"""
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT id, valor FROM atributo_valores WHERE atributo_id = ? ORDER BY valor ASC", (attr_id,))
    res = cursor.fetchall()
    conn.close()
    return res

def guardar_variante(producto_id, variante_data, atributos_seleccionados, variante_id=None):
    """
    Guarda o ACTUALIZA una variante de un producto.
    variante_data: (sku, costo, precio_min, precio_may, precio_cred, stock)
    atributos_seleccionados: lista de dicts [{'atributo_id': 1, 'valor_id': 10}, ...]
    variante_id: ID opcional. Si existe, actualiza.
    """
    conn = conectar()
    cursor = conn.cursor()
    try:
        new_id = variante_id
        
        if variante_id:
            # ACTUALIZAR
            cursor.execute("""
                UPDATE producto_variantes 
                SET sku=?, costo=?, precio_min=?, precio_may=?, precio_cred=?, stock=?
                WHERE id=?
            """, (*variante_data, variante_id))
            
            # Borrar atributos viejos para re-insertarlos (Estrategia simple de sync)
            cursor.execute("DELETE FROM variante_atributos WHERE variante_id = ?", (variante_id,))
            
        else:
            # INSERTAR
            cursor.execute("""
                INSERT INTO producto_variantes (producto_id, sku, costo, precio_min, precio_may, precio_cred, stock)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (producto_id, *variante_data))
            new_id = cursor.lastrowid
        
        # 2. Relacionar con sus atributos
        if atributos_seleccionados:
            for attr in atributos_seleccionados:
                cursor.execute("""
                    INSERT INTO variante_atributos (variante_id, atributo_id, valor_id)
                    VALUES (?, ?, ?)
                """, (new_id, attr['atributo_id'], attr['valor_id']))
                
        conn.commit()
        return True
    except Exception as e:
        print(f"Error al guardar variante: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def obtener_variantes_producto(producto_id):
    """Retorna todas las variantes de un producto con sus atributos textuales"""
    conn = conectar()
    cursor = conn.cursor()
    # Esta query es un poco más compleja para traer los nombres de los atributos concatenados
    cursor.execute("""
        SELECT pv.id, pv.sku, pv.costo, pv.precio_min, pv.precio_may, pv.precio_cred, pv.stock,
               GROUP_CONCAT(a.nombre || ': ' || av.valor, ' | ') as detalle_atributos
        FROM producto_variantes pv
        LEFT JOIN variante_atributos va ON pv.id = va.variante_id
        LEFT JOIN atributos a ON va.atributo_id = a.id
        LEFT JOIN atributo_valores av ON va.valor_id = av.id
        WHERE pv.producto_id = ?
        GROUP BY pv.id
    """, (producto_id,))
    res = cursor.fetchall()
    conn.close()
    return res

# --- FUNCIONES DE CATEGORÍAS ---
def obtener_categorias():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nombre FROM categorias ORDER BY nombre ASC")
    res = cursor.fetchall()
    conn.close()
    return res

def guardar_categoria(nombre):
    try:
        conn = conectar()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO categorias (nombre) VALUES (?)", (nombre,))
        conn.commit()
        conn.close()
        return True
    except:
        return False

def eliminar_categoria(cat_id):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM categorias WHERE id = ?", (cat_id,))
    conn.commit()
    conn.close()

def actualizar_stock(producto_id, nuevo_stock):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("UPDATE productos SET stock = ? WHERE id = ?", (nuevo_stock, producto_id))
    conn.commit()
    conn.close()

def obtener_config():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT clave, valor FROM configuracion")
    res = dict(cursor.fetchall())
    conn.close()
    return res

def guardar_config(clave, valor):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("UPDATE configuracion SET valor = ? WHERE clave = ?", (valor, clave))
    conn.commit()
    conn.close()

def obtener_config_texto():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT clave, valor FROM config_texto")
    res = dict(cursor.fetchall())
    conn.close()
    return res

def guardar_config_texto(clave, valor):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO config_texto (clave, valor) VALUES (?, ?)", (clave, valor))
    conn.commit()
    conn.close()

def eliminar_producto(producto_id):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM productos WHERE id = ?", (producto_id,))
    conn.commit()
    conn.close()

def realizar_backup(ruta_destino):
    """Copia la base de datos a la ruta especificada con un sello de tiempo"""
    try:
        if not ruta_destino:
            return False, "No se ha especificado una ruta de destino"
            
        if not os.path.exists(ruta_destino):
            os.makedirs(ruta_destino, exist_ok=True)
        
        fecha = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        nombre_archivo = f"backup_tienda_{fecha}.db"
        ruta_final = os.path.join(ruta_destino, nombre_archivo)
        
        # Copiar el archivo de la base de datos
        shutil.copy2("tienda_ropa.db", ruta_final)
        return True, ruta_final
    except Exception as e:
        return False, str(e)

# --- Funciones de Clientes ---

def obtener_clientes(filtro=""):
    conn = conectar()
    cursor = conn.cursor()
    if filtro:
        cursor.execute("SELECT * FROM clientes WHERE nombre LIKE ? OR apellido LIKE ? OR telefono LIKE ?", 
                      (f"%{filtro}%", f"%{filtro}%", f"%{filtro}%"))
    else:
        cursor.execute("SELECT * FROM clientes")
    res = cursor.fetchall()
    conn.close()
    return res

def obtener_cliente_por_id(cliente_id):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM clientes WHERE id = ?", (cliente_id,))
    res = cursor.fetchone()
    conn.close()
    if res:
        # Mapear a diccionario para facilidad de uso
        return {
            "id": res[0], "nombre": res[1], "apellido": res[2],
            "fecha_nacimiento": res[3], "ciudad": res[4], "direccion": res[5],
            "telefono": res[6], "email": res[7], "tipo_cliente": res[8],
            "limite_credito": res[9], "deuda_actual": res[10]
        }
    return None

def guardar_cliente(datos):
    conn = conectar()
    cursor = conn.cursor()
    if datos[0]:  # Si tiene ID, actualizar
        cursor.execute("""
            UPDATE clientes 
            SET nombre=?, apellido=?, fecha_nacimiento=?, ciudad=?, direccion=?, telefono=?, email=?, tipo_cliente=?, limite_credito=?
            WHERE id=?
        """, (datos[1], datos[2], datos[3], datos[4], datos[5], datos[6], datos[7], datos[8], datos[9], datos[0]))
    else:  # Si no tiene ID, insertar
        cursor.execute("""
            INSERT INTO clientes (nombre, apellido, fecha_nacimiento, ciudad, direccion, telefono, email, tipo_cliente, limite_credito)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, datos[1:])
    conn.commit()
    conn.close()

def eliminar_cliente(cliente_id):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM clientes WHERE id = ?", (cliente_id,))
    conn.commit()
    conn.close()

# --- Funciones de Ventas ---

def guardar_venta(venta_data, detalle_data, plan_cuotas=None, entrega_inicial=0):
    """
    Guarda la venta, sus detalles y opcionalmente un plan de cuotas.
    venta_data: (fecha, cliente_id, total, metodo_pago, monto_recibido, vuelto)
    plan_cuotas: lista de dicts [{'monto': 100, 'vencimiento': '2024-01-01'}, ...]
    entrega_inicial: monto pagado al momento (solo si es Crédito)
    """
    conn = conectar()
    cursor = conn.cursor()
    try:
        # 1. Insertar Venta
        cursor.execute("""
            INSERT INTO ventas (fecha, cliente_id, total, metodo_pago, monto_recibido, vuelto)
            VALUES (?, ?, ?, ?, ?, ?)
        """, venta_data)
        venta_id = cursor.lastrowid
        
        # 2. Insertar Detalles y Descontar Stock
        for item in detalle_data:
            # item: (producto_id, cantidad, precio, subtotal, ...)
            prod_id = item[0]
            cant = item[1]
            precio = item[2]
            subtotal = item[3]

            cursor.execute("""
                INSERT INTO ventas_detalle (venta_id, producto_id, cantidad, precio_unitario, subtotal)
                VALUES (?, ?, ?, ?, ?)
            """, (venta_id, prod_id, cant, precio, subtotal))
            
            # Descontar stock del producto base (Simple Mode)
            cursor.execute("UPDATE productos SET stock = stock - ? WHERE id = ?", (cant, prod_id))
            
        # 3. Lógica de CRÉDITO y CUOTAS
        metodo = venta_data[3]
        cliente_id = venta_data[1]
        total_venta = venta_data[2]

        if metodo == "Crédito" and cliente_id:
            # A. Registrar Entrega Inicial si existe
            if entrega_inicial > 0:
                fecha = venta_data[0]
                cursor.execute("""
                    INSERT INTO pagos_clientes (cliente_id, fecha, monto, nota) 
                    VALUES (?, ?, ?, ?)
                """, (cliente_id, fecha, entrega_inicial, f"Entrega inicial Venta #{venta_id}"))
                
                # La deuda que se suma es el saldo pendiente
                saldo_deuda = total_venta - entrega_inicial
            else:
                saldo_deuda = total_venta

            # B. Actualizar Deuda del Cliente
            cursor.execute("UPDATE clientes SET deuda_actual = deuda_actual + ? WHERE id = ?", (saldo_deuda, cliente_id))
            
            # C. Insertar Plan de Cuotas
            if plan_cuotas:
                for i, cuota in enumerate(plan_cuotas, 1):
                    cursor.execute("""
                        INSERT INTO ventas_cuotas (venta_id, cliente_id, nro_cuota, monto, fecha_vencimiento)
                        VALUES (?, ?, ?, ?, ?)
                    """, (venta_id, cliente_id, i, cuota['monto'], cuota['vencimiento']))
            
        conn.commit()
        return venta_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def obtener_ventas_con_filtros(fecha_desde=None, fecha_hasta=None, cliente_filtro=""):
    """
    Obtiene ventas con filtros de fecha y cliente.
    Retorna lista con datos completos de cada venta.
    """
    conn = conectar()
    cursor = conn.cursor()
    
    query = """
        SELECT 
            v.id, v.fecha, v.total, v.metodo_pago, v.monto_recibido, v.vuelto,
            COALESCE(c.nombre || ' ' || c.apellido, 'Cliente Ocasional') as cliente_nombre,
            v.cliente_id
        FROM ventas v
        LEFT JOIN clientes c ON v.cliente_id = c.id
        WHERE 1=1
    """
    params = []
    
    if fecha_desde:
        query += " AND DATE(v.fecha) >= ?"
        params.append(fecha_desde)
    
    if fecha_hasta:
        query += " AND DATE(v.fecha) <= ?"
        params.append(fecha_hasta)
    
    if cliente_filtro:
        query += " AND (c.nombre LIKE ? OR c.apellido LIKE ?)"
        params.append(f"%{cliente_filtro}%")
        params.append(f"%{cliente_filtro}%")
    
    query += " ORDER BY v.fecha DESC LIMIT 100"
    
    cursor.execute(query, params)
    res = cursor.fetchall()
    conn.close()
    return res

def obtener_detalle_venta(venta_id):
    """
    Obtiene todos los items de una venta específica para reimpresión.
    Retorna: (venta_info, items_list, cuotas_list)
    """
    conn = conectar()
    cursor = conn.cursor()
    
    # Info de la venta
    cursor.execute("""
        SELECT 
            v.id, v.fecha, v.total, v.metodo_pago, v.monto_recibido, v.vuelto,
            COALESCE(c.nombre || ' ' || c.apellido, 'Cliente Ocasional') as cliente_nombre,
            v.cliente_id
        FROM ventas v
        LEFT JOIN clientes c ON v.cliente_id = c.id
        WHERE v.id = ?
    """, (venta_id,))
    venta_info = cursor.fetchone()
    
    # Items de la venta
    cursor.execute("""
        SELECT p.nombre, vd.cantidad, vd.subtotal
        FROM ventas_detalle vd
        JOIN productos p ON vd.producto_id = p.id
        WHERE vd.venta_id = ?
    """, (venta_id,))
    items = cursor.fetchall()
    
    # Cuotas si existen
    cursor.execute("""
        SELECT monto, fecha_vencimiento
        FROM ventas_cuotas
        WHERE venta_id = ?
        ORDER BY nro_cuota
    """, (venta_id,))
    cuotas = cursor.fetchall()
    
    conn.close()
    return venta_info, items, cuotas

def registrar_pago_cliente(cliente_id, monto, nota=""):
    conn = conectar()
    cursor = conn.cursor()
    try:
        # 0. Obtener nombre del cliente para el recibo
        cursor.execute("SELECT nombre, apellido, deuda_actual FROM clientes WHERE id = ?", (cliente_id,))
        cli_data = cursor.fetchone()
        nombre_completo = f"{cli_data[0]} {cli_data[1]}"
        deuda_anterior = cli_data[2]

        # 1. Registrar el pago
        fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO pagos_clientes (cliente_id, fecha, monto, nota) VALUES (?, ?, ?, ?)", 
                       (cliente_id, fecha, monto, nota))
        pago_id = cursor.lastrowid
        
        # 2. Descontar de la deuda del cliente
        cursor.execute("UPDATE clientes SET deuda_actual = deuda_actual - ? WHERE id = ?", (monto, cliente_id))
        
        # 3. Aplicar pago a las cuotas pendientes más antiguas
        monto_restante = monto
        cursor.execute("""
            SELECT vc.id, vc.monto 
            FROM ventas_cuotas vc
            JOIN ventas v ON vc.venta_id = v.id
            WHERE v.cliente_id = ? AND vc.estado = 'PENDIENTE'
            ORDER BY vc.fecha_vencimiento ASC
        """, (cliente_id,))
        cuotas_pendientes = cursor.fetchall()
        
        for c_id, c_monto in cuotas_pendientes:
            if monto_restante <= 0:
                break
            
            if monto_restante >= c_monto:
                # Paga la cuota completa
                cursor.execute("UPDATE ventas_cuotas SET estado = 'PAGADO' WHERE id = ?", (c_id,))
                monto_restante -= c_monto
            else:
                break

        conn.commit()
        
        return {
            "id": pago_id,
            "fecha": fecha,
            "cliente": nombre_completo,
            "monto_pagado": monto,
            "deuda_anterior": deuda_anterior,
            "deuda_actual": deuda_anterior - monto,
            "nota": nota
        }

    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def obtener_movimientos_cliente(cliente_id):
    conn = conectar()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Obtener Ventas a Crédito (Aumentan deuda)
    cursor.execute("SELECT id, fecha, total as monto, 'Compra' as tipo FROM ventas WHERE cliente_id = ? AND metodo_pago = 'Crédito'", (cliente_id,))
    ventas = [dict(row) for row in cursor.fetchall()]
    
    # Obtener Pagos (Disminuyen deuda)
    cursor.execute("SELECT id, fecha, monto, 'Pago' as tipo FROM pagos_clientes WHERE cliente_id = ?", (cliente_id,))
    pagos = [dict(row) for row in cursor.fetchall()]
    
    conn.close()
    
    # Unir y ordenar por fecha descendente
    movimientos = ventas + pagos
    movimientos.sort(key=lambda x: x['fecha'], reverse=True)
    
    return movimientos

def obtener_ventas_credito_detalladas(cliente_id):
    """Retorna ventas a crédito con sus detalles (productos) y cuotas"""
    conn = conectar()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # 1. Obtener las ventas a crédito
    cursor.execute("""
        SELECT id, fecha, total, metodo_pago 
        FROM ventas 
        WHERE cliente_id = ? AND metodo_pago = 'Crédito'
        ORDER BY fecha DESC
    """, (cliente_id,))
    ventas = [dict(row) for row in cursor.fetchall()]
    
    for v in ventas:
        # 2. Para cada venta, obtener sus productos
        cursor.execute("""
            SELECT vd.*, p.nombre 
            FROM ventas_detalle vd
            JOIN productos p ON vd.producto_id = p.id
            WHERE vd.venta_id = ?
        """, (v['id'],))
        v['detalles'] = [dict(row) for row in cursor.fetchall()]
        
        # 3. Para cada venta, obtener sus cuotas
        cursor.execute("""
            SELECT * FROM ventas_cuotas 
            WHERE venta_id = ?
            ORDER BY nro_cuota ASC
        """, (v['id'],))
        v['cuotas'] = [dict(row) for row in cursor.fetchall()]
        
        # 4. Entrega inicial (buscada en pagos_clientes con la nota específica)
        cursor.execute("""
            SELECT SUM(monto) FROM pagos_clientes 
            WHERE cliente_id = ? AND nota LIKE ?
        """, (cliente_id, f"%Entrega inicial Venta #{v['id']}%"))
        res = cursor.fetchone()
        v['entrega_inicial'] = res[0] or 0
        
    conn.close()
    return ventas

def actualizar_estado_cuota(cuota_id, nuevo_estado):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("UPDATE ventas_cuotas SET estado = ? WHERE id = ?", (nuevo_estado, cuota_id))
    conn.commit()
    conn.close()

def obtener_estadisticas_inventario():
    conn = conectar()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            COUNT(*) as items_count,
            SUM(costo * stock) as valor_total,
            SUM(precio_min * stock) as venta_total,
            SUM((precio_min - costo) * stock) as ganancia_est,
            (SELECT COUNT(*) FROM productos WHERE stock < 5 AND stock > 0) as bajo_stock,
            SUM(stock) as stock_total
        FROM productos
    """)
    result = cursor.fetchone()
    conn.close()
    
    # Handle NULLs if table is empty
    return {
        "items": int(result[0] or 0),
        "valor": float(result[1] or 0),
        "venta": float(result[2] or 0),
        "ganancia": float(result[3] or 0),
        "bajo_stock": int(result[4] or 0),
        "stock_total": int(result[5] or 0)
    }

def obtener_productos_inteligencia(modo):
    """
    modo: 'top' (más vendidos), 'baja' (sin ventas), 'critico' (stock < 5)
    """
    conn = conectar()
    cursor = conn.cursor()
    
    # Base query for consistent field count (14 fields)
    base_select = """
        SELECT 
            p.id, p.nombre, p.talla, p.categoria, p.costo, p.precio_min, p.precio_may, p.precio_cred,
            p.stock, p.imagen, p.iva, p.temporada, p.proveedor_id,
            COALESCE(prov.nombre, 'Sin Proveedor') as proveedor_nombre
        FROM productos p
        LEFT JOIN proveedores prov ON p.proveedor_id = prov.id
    """
    
    if modo == 'top':
        query = base_select + """
            JOIN ventas_detalle vd ON p.id = vd.producto_id
            GROUP BY p.id
            ORDER BY SUM(vd.cantidad) DESC
            LIMIT 15
        """
    elif modo == 'baja':
        query = base_select + """
            WHERE p.stock > 0 AND p.id NOT IN (SELECT DISTINCT producto_id FROM ventas_detalle)
            LIMIT 20
        """
    elif modo == 'critico':
        query = base_select + " WHERE p.stock < 5 AND p.stock > 0"
    elif modo == 'rentable':
        query = base_select + " ORDER BY (p.precio_min - p.costo) DESC LIMIT 15"
    else:
        query = base_select + " ORDER BY p.id DESC"
        
    cursor.execute(query)
    res = cursor.fetchall()
    conn.close()
    return res

def obtener_resumen_categorias_bi():
    """Retorna valor de stock y ganancia estimada por categoría."""
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            COALESCE(categoria, 'Sin Categoría') as cat,
            SUM(stock) as total_piezas,
            SUM(costo * stock) as inversion,
            SUM(precio_min * stock) as venta_est,
            SUM((precio_min - costo) * stock) as ganancia_est
        FROM productos
        GROUP BY categoria
        ORDER BY inversion DESC
    """)
    res = cursor.fetchall()
    conn.close()
    return res

def reiniciar_sistema_total():
    """Borra todos los datos operativos pero mantiene usuarios y config."""
    conn = conectar()
    cursor = conn.cursor()
    try:
        tablas_a_limpiar = [
            "ventas_cuotas", "ventas_detalle", "ventas", 
            "pagos_clientes", "clientes", "productos", 
            "gastos", "proveedores", "caja_sesiones"
        ]
        
        for tabla in tablas_a_limpiar:
            cursor.execute(f"DELETE FROM {tabla}")
            # Resetear el correlativo (AUTOINCREMENT)
            cursor.execute(f"DELETE FROM sqlite_sequence WHERE name='{tabla}'")
            
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

# --- Funciones de Reportes ---

def obtener_resumen_metodos_pago(fecha_inicio, fecha_fin):
    """Retorna total vendido por método de pago entre fechas (inclusive)"""
    conn = conectar()
    cursor = conn.cursor()
    # fecha es YYYY-MM-DD HH:MM:SS, comparamos string funciona bien para ISO
    # Agregamos horas extremas para cubrir el día completo si pasan solo fechas
    if len(fecha_inicio) == 10: fecha_inicio += " 00:00:00"
    if len(fecha_fin) == 10: fecha_fin += " 23:59:59"
    
    cursor.execute("""
        SELECT metodo_pago, SUM(total) as total, COUNT(*) as cantidad
        FROM ventas 
        WHERE fecha BETWEEN ? AND ?
        GROUP BY metodo_pago
    """, (fecha_inicio, fecha_fin))
    
    resultados = [{"metodo": row[0], "total": row[1], "cantidad": row[2]} for row in cursor.fetchall()]
    conn.close()
    return resultados

def obtener_ventas_detalle_reporte(fecha_inicio, fecha_fin):
    """Retorna lista detallada de ventas para tabla"""
    conn = conectar()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    if len(fecha_inicio) == 10: fecha_inicio += " 00:00:00"
    if len(fecha_fin) == 10: fecha_fin += " 23:59:59"
    
    cursor.execute("""
        SELECT v.id, v.fecha, c.nombre || ' ' || c.apellido as cliente, v.metodo_pago, v.total
        FROM ventas v
        LEFT JOIN clientes c ON v.cliente_id = c.id
        WHERE v.fecha BETWEEN ? AND ?
        ORDER BY v.fecha DESC
    """, (fecha_inicio, fecha_fin))
    
    ventas = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return ventas

def obtener_ventas_diarias(fecha_inicio, fecha_fin):
    """Retorna ventas agrupadas por día para gráfico de tendencia"""
    conn = conectar()
    cursor = conn.cursor()
    if len(fecha_inicio) == 10: fecha_inicio += " 00:00:00"
    if len(fecha_fin) == 10: fecha_fin += " 23:59:59"
    
    cursor.execute("""
        SELECT strftime('%Y-%m-%d', fecha) as dia, SUM(total)
        FROM ventas
        WHERE fecha BETWEEN ? AND ?
        GROUP BY dia
        ORDER BY dia ASC
    """, (fecha_inicio, fecha_fin))
    
    resultados = [{"fecha": row[0], "total": row[1]} for row in cursor.fetchall()]
    conn.close()
    return resultados

# --- Funciones de Gastos ---

def registrar_gasto(categoria, monto, descripcion):
    conn = conectar()
    cursor = conn.cursor()
    fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("INSERT INTO gastos (fecha, categoria, monto, descripcion) VALUES (?, ?, ?, ?)", 
                   (fecha, categoria, monto, descripcion))
    conn.commit()
    conn.close()

def obtener_gastos():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM gastos ORDER BY fecha DESC LIMIT 50")
    gastos = cursor.fetchall()
    conn.close()
    return gastos

def obtener_total_gastos(fecha_inicio, fecha_fin):
    conn = conectar()
    cursor = conn.cursor()
    if len(fecha_inicio) == 10: fecha_inicio += " 00:00:00"
    if len(fecha_fin) == 10: fecha_fin += " 23:59:59"
    
    cursor.execute("SELECT SUM(monto) FROM gastos WHERE fecha BETWEEN ? AND ?", (fecha_inicio, fecha_fin))
    result = cursor.fetchone()[0]
    conn.close()
    return result if result else 0

# --- Funciones de Proveedores ---

def obtener_proveedores(filtro=""):
    conn = conectar()
    cursor = conn.cursor()
    if filtro:
        cursor.execute("""
            SELECT * FROM proveedores 
            WHERE nombre LIKE ? OR contacto_vendedor LIKE ? OR rubro LIKE ?
        """, (f"%{filtro}%", f"%{filtro}%", f"%{filtro}%"))
    else:
        cursor.execute("SELECT * FROM proveedores")
    res = cursor.fetchall()
    conn.close()
    return res

def guardar_proveedor(datos):
    conn = conectar()
    cursor = conn.cursor()
    if datos[0]:  # ID
        cursor.execute("""
            UPDATE proveedores 
            SET nombre=?, contacto_vendedor=?, telefono=?, email=?, direccion=?, ciudad=?, rubro=?, observaciones=?
            WHERE id=?
        """, (datos[1], datos[2], datos[3], datos[4], datos[5], datos[6], datos[7], datos[8], datos[0]))
    else:
        cursor.execute("""
            INSERT INTO proveedores (nombre, contacto_vendedor, telefono, email, direccion, ciudad, rubro, observaciones)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, datos[1:])
    conn.commit()
    conn.close()

def eliminar_proveedor(id_prov):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM proveedores WHERE id = ?", (id_prov,))
    conn.commit()
    conn.close()

# --- Funciones de Gestión de Caja ---

def obtener_caja_abierta():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM caja_sesiones WHERE estado = 'ABIERTA' ORDER BY id DESC LIMIT 1")
    res = cursor.fetchone()
    conn.close()
    return res

def abrir_caja(monto_inicial):
    conn = conectar()
    cursor = conn.cursor()
    fecha_local = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("INSERT INTO caja_sesiones (monto_apertura, fecha_apertura, estado) VALUES (?, ?, 'ABIERTA')", (monto_inicial, fecha_local))
    conn.commit()
    conn.close()

def obtener_resumen_caja_actual(fecha_apertura):
    """Calcula totales de Ventas (Efectivo), Cobros (Efectivo) y Gastos desde la apertura"""
    conn = conectar()
    cursor = conn.cursor()
    
    # Ventas en efectivo (Contado + Pagos parciales si los hubiera, pero aquí simplificamos a Método='Contado')
    cursor.execute("SELECT SUM(total) FROM ventas WHERE fecha >= ? AND metodo_pago = 'Contado'", (fecha_apertura,))
    ventas_efectivo = cursor.fetchone()[0] or 0
    
    # Cobros de clientes en efectivo
    cursor.execute("SELECT SUM(monto) FROM pagos_clientes WHERE fecha >= ?", (fecha_apertura,))
    cobros_efectivo = cursor.fetchone()[0] or 0
    
    # Gastos (Asumimos todos restan del efectivo de caja)
    cursor.execute("SELECT SUM(monto) FROM gastos WHERE fecha >= ?", (fecha_apertura,))
    gastos_efectivo = cursor.fetchone()[0] or 0
    
    conn.close()
    return {
        "ventas": ventas_efectivo,
        "cobros": cobros_efectivo,
        "gastos": gastos_efectivo
    }

def cerrar_caja(id_caja, monto_esperado, monto_real, diferencia):
    conn = conectar()
    cursor = conn.cursor()
    ahora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
        UPDATE caja_sesiones 
        SET fecha_cierre=?, monto_esperado=?, monto_real=?, diferencia=?, estado='CERRADA' 
        WHERE id=?
    """, (ahora, monto_esperado, monto_real, diferencia, id_caja))
    conn.commit()
    conn.close()

# --- Funciones de Usuarios ---

def obtener_usuarios():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM usuarios")
    res = cursor.fetchall()
    conn.close()
    return res

def guardar_usuario(datos):
    # datos: (id, username, password, nombre_completo, rol)
    with db_session() as conn:
        cursor = conn.cursor()
        
        # Hashear la contraseña si es una contraseña nueva (menos de 20 caracteres)
        # O si se está actualizando y se envió una contraseña nueva.
        # NOTA: En la UI de usuarios, si no se cambia la password, se debería enviar la anterior.
        pwd = datos[2]
        if len(pwd) < 20: 
            pwd = hash_password(pwd)
            
        if datos[0]:  # Update
            cursor.execute("UPDATE usuarios SET username=?, password=?, nombre_completo=?, rol=? WHERE id=?", 
                           (datos[1], pwd, datos[3], datos[4], datos[0]))
        else:  # Insert
            cursor.execute("INSERT INTO usuarios (username, password, nombre_completo, rol) VALUES (?, ?, ?, ?)", 
                           (datos[1], pwd, datos[3], datos[4]))

def eliminar_usuario(id_u):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM usuarios WHERE id=?", (id_u,))
    conn.commit()
    conn.close()

def verificar_usuario(u, p):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM usuarios WHERE username=?", (u,))
        res = cursor.fetchone()
        if res:
            # res[2] es la columna 'password'
            # Verificamos si la contraseña 'p' coincide con el hash en la DB
            if check_password(p, res[2]):
                return res
        return None

def obtener_config_general():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT clave, valor FROM config_texto")
    res = dict(cursor.fetchall())
    conn.close()
    return res

def guardar_config_general(clave, valor):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO config_texto (clave, valor) VALUES (?, ?)", (clave, valor))
    conn.commit()
    conn.close()

# --- Funciones para Dashboard de Operaciones ---

def obtener_resumen_dashboard():
    """Retorna métricas rápidas y alertas para el dashboard central"""
    conn = conectar()
    cursor = conn.cursor()
    hoy = datetime.datetime.now().strftime("%Y-%m-%d")
    
    # 1. Ventas de Hoy
    cursor.execute("SELECT SUM(total), COUNT(id) FROM ventas WHERE fecha LIKE ?", (f"{hoy}%",))
    res_ventas = cursor.fetchone()
    ventas_hoy = res_ventas[0] or 0
    cant_ventas = res_ventas[1] or 0
    
    # 2. Productos con Stock Bajo (< 5)
    cursor.execute("SELECT COUNT(*) FROM productos WHERE stock < 5 AND stock > 0")
    bajo_stock = cursor.fetchone()[0] or 0
    
    # 3. Verificar si hay caja abierta actualmente
    cursor.execute("SELECT id FROM caja_sesiones WHERE estado = 'ABIERTA' LIMIT 1")
    caja_abierta = cursor.fetchone() is not None
    
    # 4. Deuda Total en Mora (Instalments overdue)
    cursor.execute("""
        SELECT COUNT(DISTINCT cliente_id) 
        FROM ventas_cuotas 
        WHERE estado = 'PENDIENTE' AND fecha_vencimiento < ?
    """, (hoy,))
    clientes_en_mora = cursor.fetchone()[0] or 0
    
    conn.close()
    return {
        "ventas_monto": ventas_hoy,
        "ventas_cantidad": cant_ventas,
        "bajo_stock_count": bajo_stock,
        "caja_activa": caja_abierta,
        "mora_count": clientes_en_mora
    }

def obtener_clientes_cumpleanos():
    """Obtiene clientes que cumplen años hoy (basado en mes y día)"""
    conn = conectar()
    cursor = conn.cursor()
    # Formato esperado en DB: DD/MM/AAAA o similar. Buscaremos por pattern si es posible.
    # Si es TEXT, depende del formato. Vamos a intentar DD/MM
    hoy_mes_dia = datetime.datetime.now().strftime("%d/%m")
    
    cursor.execute("SELECT id, nombre, apellido, telefono, fecha_nacimiento FROM clientes WHERE fecha_nacimiento LIKE ?", (f"{hoy_mes_dia}%",))
    res = cursor.fetchall()
    conn.close()
    return res

def obtener_clientes_en_mora():
    """Obtiene lista de clientes con cuotas vencidas y el monto total en mora"""
    conn = conectar()
    cursor = conn.cursor()
    hoy = datetime.datetime.now().strftime("%Y-%m-%d")
    
    cursor.execute("""
        SELECT c.id, c.nombre, c.apellido, c.telefono, SUM(vc.monto) as deuda_mora, COUNT(vc.id) as cuotas_vencidas
        FROM clientes c
        JOIN ventas_cuotas vc ON c.id = vc.cliente_id
        WHERE vc.estado = 'PENDIENTE' AND vc.fecha_vencimiento < ?
        GROUP BY c.id
        ORDER BY deuda_mora DESC
    """, (hoy,))
    res = cursor.fetchall()
    conn.close()
    return res

def obtener_top_productos_mes():
    """Retorna los 5 productos más vendidos del mes actual"""
    conn = conectar()
    cursor = conn.cursor()
    mes_actual = datetime.datetime.now().strftime("%Y-%m")
    
    cursor.execute("""
        SELECT p.nombre, SUM(vd.cantidad) as total_vendido
        FROM ventas_detalle vd
        JOIN ventas v ON vd.venta_id = v.id
        JOIN productos p ON vd.producto_id = p.id
        WHERE v.fecha LIKE ?
        GROUP BY p.id
        ORDER BY total_vendido DESC
        LIMIT 5
    """, (f"{mes_actual}%",))
    res = cursor.fetchall()
    conn.close()
    return res

def obtener_ultimas_ventas(limite=5):
    """Retorna las N últimas ventas con nombre de cliente"""
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT v.id, v.fecha, c.nombre || ' ' || c.apellido as cliente, v.total, v.metodo_pago
        FROM ventas v
        LEFT JOIN clientes c ON v.cliente_id = c.id
        ORDER BY v.fecha DESC
        LIMIT ?
    """, (limite,))
    res = cursor.fetchall()
    conn.close()
    return res

def obtener_cobros_hoy():
    """Retorna el monto total cobrado hoy de cuentas corrientes"""
    conn = conectar()
    cursor = conn.cursor()
    hoy = datetime.datetime.now().strftime("%Y-%m-%d")
    cursor.execute("SELECT SUM(monto) FROM pagos_clientes WHERE fecha LIKE ?", (f"{hoy}%",))
    res = cursor.fetchone()[0] or 0
    conn.close()
    return res

# --- Funciones de Auditoría ---

def registrar_auditoria(usuario_id, usuario_nombre, accion, modulo, detalle="", ip=""):
    """Registra un evento importante en la tabla de auditoría."""
    with db_session() as conn:
        cursor = conn.cursor()
        fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
            INSERT INTO auditoria (fecha, usuario_id, usuario_nombre, accion, modulo, detalle, ip)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (fecha, usuario_id, usuario_nombre, accion, modulo, detalle, ip))

def obtener_auditoria(filtro="", modulo="", limite=100):
    """Retorna los últimos eventos de auditoría."""
    conn = conectar()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    query = "SELECT * FROM auditoria WHERE 1=1"
    params = []
    
    if filtro:
        query += " AND (usuario_nombre LIKE ? OR accion LIKE ? OR detalle LIKE ?)"
        params.extend([f"%{filtro}%", f"%{filtro}%", f"%{filtro}%"])
    
    if modulo:
        query += " AND modulo = ?"
        params.append(modulo)
        
    query += " ORDER BY fecha DESC LIMIT ?"
    params.append(limite)
    
    cursor.execute(query, params)
    res = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return res

# --- Funciones de Marketing ---

def guardar_promocion(promo_data):
    """Guarda o actualiza una promoción."""
    with db_session() as conn:
        cursor = conn.cursor()
        if promo_data.get('id'):
            cursor.execute("""
                UPDATE promociones 
                SET nombre=?, tipo=?, valor=?, categoria_id=?, producto_id=?, fecha_inicio=?, fecha_fin=?, estado=?
                WHERE id=?
            """, (promo_data['nombre'], promo_data['tipo'], promo_data['valor'], 
                  promo_data.get('categoria_id'), promo_data.get('producto_id'), 
                  promo_data['fecha_inicio'], promo_data['fecha_fin'], promo_data['estado'], 
                  promo_data['id']))
        else:
            cursor.execute("""
                INSERT INTO promociones (nombre, tipo, valor, categoria_id, producto_id, fecha_inicio, fecha_fin, estado)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (promo_data['nombre'], promo_data['tipo'], promo_data['valor'], 
                  promo_data.get('categoria_id'), promo_data.get('producto_id'), 
                  promo_data['fecha_inicio'], promo_data['fecha_fin'], promo_data.get('estado', 'Activo')))

def obtener_promociones(solo_activas=False):
    """Retorna la lista de promociones."""
    conn = conectar()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    query = "SELECT * FROM promociones"
    if solo_activas:
        query += " WHERE estado = 'Activo'"
    cursor.execute(query)
    res = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return res

def eliminar_promocion(promo_id):
    """Elimina una promoción por ID."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM promociones WHERE id=?", (promo_id,))

def obtener_promocion_activa_producto(producto_id, categoria_nombre=None):
    """Busca si hay una promoción activa para un producto específico o su categoría (por nombre)."""
    conn = conectar()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    hoy = datetime.datetime.now().strftime("%Y-%m-%d")
    
    # 1. Obtener ID de la categoría a partir del nombre si se proporciona
    categoria_id = None
    if categoria_nombre:
        cursor.execute("SELECT id FROM categorias WHERE nombre = ?", (categoria_nombre,))
        row_cat = cursor.fetchone()
        if row_cat:
            categoria_id = row_cat['id']

    # 2. Buscar promo (Prioridad: Producto específico > Categoría)
    cursor.execute("""
        SELECT * FROM promociones 
        WHERE estado = 'Activo' 
        AND (fecha_inicio <= ? AND fecha_fin >= ?)
        AND (producto_id = ? OR (categoria_id = ? AND producto_id IS NULL))
        ORDER BY producto_id DESC 
        LIMIT 1
    """, (hoy, hoy, producto_id, categoria_id))
    
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None
