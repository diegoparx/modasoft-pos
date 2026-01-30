import sqlite3

def migrar():
    conn = sqlite3.connect("tienda_ropa.db")
    cursor = conn.cursor()
    
    print("Iniciando migración para módulo de Cobros...")

    # 1. Agregar 'deuda_actual' a clientes si no existe
    try:
        cursor.execute("ALTER TABLE clientes ADD COLUMN deuda_actual REAL DEFAULT 0")
        print("Columna 'deuda_actual' agregada a clientes.")
    except sqlite3.OperationalError:
        print("Columna 'deuda_actual' ya existe en clientes.")

    # 2. Crear tabla 'pagos_clientes'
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
    print("Tabla 'pagos_clientes' asegurada.")

    conn.commit()
    conn.close()
    print("Migración completada con éxito.")

if __name__ == "__main__":
    migrar()
