from google.auth.transport.requests import Request
from google.oauth2.service_account import Credentials
from google.sheets import build
import sqlite3
from datetime import datetime

SHEET_ID = '19p3m2PFkVwzCmOPxI7jr4EFvj7EZhDBAuruq3-ZIRus'

def get_sheet_data():
    try:
        from google.colab import auth
        auth.authenticate_user()
    except:
        pass
    
    try:
        service = build('sheets', 'v4')
        result = service.spreadsheets().values().get(
            spreadsheetId=SHEET_ID,
            range='Respuestas del formulario!A:F'
        ).execute()
        return result.get('values', [])
    except Exception as e:
        print(f"Error: {e}")
        print("Intenta desde Google Colab o configura credenciales JSON")
        return []

def db():
    c = sqlite3.connect('finanzas.db')
    c.row_factory = sqlite3.Row
    return c

def sync():
    data = get_sheet_data()
    if not data or len(data) < 2:
        print("No hay datos en Google Sheets")
        return
    
    con = db()
    cur = con.cursor()
    
    headers = data[0]
    for row in data[1:]:
        if len(row) < 4:
            continue
        
        fecha = row[1] if len(row) > 1 else datetime.now().strftime('%Y-%m-%d')
        tipo = row[2] if len(row) > 2 else 'GASTO'
        categoria = row[3] if len(row) > 3 else 'Otros'
        monto = float(row[4]) if len(row) > 4 and row[4] else 0
        descripcion = row[5] if len(row) > 5 else ''
        
        cur.execute('SELECT COUNT(*) FROM transacciones WHERE fecha=? AND tipo=? AND categoria=? AND monto=?', 
                   (fecha, tipo, categoria, monto))
        if cur.fetchone()[0] == 0:
            cur.execute('INSERT INTO transacciones (fecha, tipo, categoria, descripcion, monto) VALUES (?, ?, ?, ?, ?)',
                       (fecha, tipo, categoria, descripcion, monto))
            print(f"✅ Agregado: {fecha} - {tipo} - {categoria} - S/{monto}")
    
    con.commit()
    con.close()
    print("Sincronización completada!")

if __name__ == '__main__':
    sync()
