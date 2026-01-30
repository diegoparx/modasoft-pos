import sqlite3
import database

def check():
    print("--- CHECKING SCHEMA ---")
    conn = sqlite3.connect("tienda_ropa.db")
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(clientes)")
    columns = cursor.fetchall()
    for col in columns:
        print(col)
    
    print("\n--- TESTING INSERTION ---")
    try:
        # Simulate data from clientes.py
        # datos = (id, nombre, apellido, fecha_nac, ciudad, direccion, telefono, email, tipo, limite)
        datos = (None, "Test", "User", "01/01/2000", "City", "Dir", "123", "email@test.com", "Contado", 0.0)
        
        # Calls database.guardar_cliente
        print(f"Attempting to insert: {datos}")
        database.guardar_cliente(datos)
        print("Insertion SUCCESS")
    except Exception as e:
        print(f"Insertion FAILED: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    check()
