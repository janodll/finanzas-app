from flask import Flask, render_template, request, jsonify
import sqlite3
import csv
import io

app = Flask(__name__)

def db():
    c = sqlite3.connect('finanzas.db')
    c.row_factory = sqlite3.Row
    return c

def setup():
    con = db()
    cur = con.cursor()
    cur.execute('CREATE TABLE IF NOT EXISTS tarjetas (id INTEGER PRIMARY KEY, nombre TEXT, tipo TEXT, titular TEXT)')
    cur.execute('CREATE TABLE IF NOT EXISTS cuentas (id INTEGER PRIMARY KEY, nombre TEXT, titular TEXT, tipo TEXT)')
    cur.execute('CREATE TABLE IF NOT EXISTS transacciones (id INTEGER PRIMARY KEY, fecha TEXT, tipo TEXT, categoria TEXT, descripcion TEXT, monto REAL, tarjeta_id INTEGER, cuenta_id INTEGER)')
    con.commit()
    con.close()

setup()

CATS = ['Comida', 'Supermercado', 'Transporte', 'Casa', 'Servicios', 'Universidad', 'Moto', 'Ropa', 'Perros', 'Salud', 'Inversion', 'Otros', 'Seguros', 'Cuotas', 'Entretenimiento']

@app.route('/')
def index():
    con = db()
    cur = con.cursor()
    cur.execute('SELECT * FROM tarjetas')
    cards = cur.fetchall()
    cur.execute('SELECT * FROM cuentas')
    accounts = cur.fetchall()
    con.close()
    return render_template('index.html', transacciones=[], categorias=CATS, tarjetas=cards, cuentas=accounts)

@app.route('/api/saldos')
def saldos():
    con = db()
    cur = con.cursor()
    cur.execute('SELECT c.id, c.nombre, c.titular, COALESCE(SUM(CASE WHEN t.tipo="INGRESO" THEN t.monto ELSE -t.monto END), 0) saldo FROM cuentas c LEFT JOIN transacciones t ON c.id = t.cuenta_id GROUP BY c.id')
    result = [dict(s) for s in cur.fetchall()]
    con.close()
    return jsonify(result)

@app.route('/api/deudas')
def deudas():
    con = db()
    cur = con.cursor()
    cur.execute('SELECT t.id, t.nombre, t.tipo, COALESCE(SUM(CASE WHEN tr.tipo="GASTO" THEN tr.monto ELSE 0 END), 0) deuda FROM tarjetas t LEFT JOIN transacciones tr ON t.id = tr.tarjeta_id WHERE t.tipo="Credito" GROUP BY t.id')
    result = [dict(d) for d in cur.fetchall()]
    con.close()
    return jsonify(result)

@app.route('/api/transacciones')
def get_trans():
    con = db()
    cur = con.cursor()
    cur.execute('SELECT t.* FROM transacciones t ORDER BY t.fecha DESC')
    result = [dict(t) for t in cur.fetchall()]
    con.close()
    return jsonify(result)

@app.route('/api/agregar', methods=['POST'])
def add():
    d = request.json
    con = db()
    cur = con.cursor()
    cur.execute('INSERT INTO transacciones (fecha, tipo, categoria, descripcion, monto, tarjeta_id, cuenta_id) VALUES (?, ?, ?, ?, ?, ?, ?)', (d['fecha'], d['tipo'], d['categoria'], d.get('descripcion'), d['monto'], d.get('tarjeta_id'), d.get('cuenta_id')))
    con.commit()
    con.close()
    return jsonify({'ok': True})

@app.route('/api/editar/<int:id>', methods=['PUT'])
def editar(id):
    d = request.json
    con = db()
    cur = con.cursor()
    cur.execute('UPDATE transacciones SET fecha=?, tipo=?, categoria=?, descripcion=?, monto=? WHERE id=?', (d['fecha'], d['tipo'], d['categoria'], d.get('descripcion'), d['monto'], id))
    con.commit()
    con.close()
    return jsonify({'ok': True})

@app.route('/api/eliminar/<int:id>', methods=['DELETE'])
def eliminar(id):
    con = db()
    cur = con.cursor()
    cur.execute('DELETE FROM transacciones WHERE id = ?', (id,))
    con.commit()
    con.close()
    return jsonify({'ok': True})

@app.route('/api/resumen')
def resumen():
    con = db()
    cur = con.cursor()
    cur.execute('SELECT tipo, SUM(monto) total FROM transacciones GROUP BY tipo')
    result = [dict(r) for r in cur.fetchall()]
    con.close()
    return jsonify(result)

@app.route('/api/grafico-categorias')
def grafico_categorias():
    con = db()
    cur = con.cursor()
    cur.execute('SELECT categoria, SUM(monto) total FROM transacciones WHERE tipo="GASTO" GROUP BY categoria ORDER BY total DESC')
    result = [dict(d) for d in cur.fetchall()]
    con.close()
    return jsonify(result)

@app.route('/api/grafico-tendencia')
def grafico_tendencia():
    con = db()
    cur = con.cursor()
    cur.execute('SELECT strftime("%Y-%m", fecha) mes, tipo, SUM(monto) total FROM transacciones GROUP BY mes, tipo ORDER BY mes')
    result = [dict(d) for d in cur.fetchall()]
    con.close()
    return jsonify(result)

@app.route('/api/importar-csv', methods=['POST'])
def importar_csv():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file'}), 400
        
        tarjeta_id = request.form.get('tarjeta_id')
        if not tarjeta_id:
            return jsonify({'error': 'Tarjeta no seleccionada'}), 400
        
        file = request.files['file']
        stream = io.StringIO(file.stream.read().decode('UTF8'), newline=None)
        csv_data = csv.DictReader(stream)
        
        con = db()
        cur = con.cursor()
        agregados = 0
        
        for row in csv_data:
            fecha = row.get('Fecha')
            descripcion = row.get('Descripción')
            soles = float(row.get('Soles', 0))
            
            if soles != 0 and fecha:
                tipo = 'GASTO' if soles > 0 else 'INGRESO'
                cur.execute('INSERT INTO transacciones (fecha, tipo, categoria, descripcion, monto, tarjeta_id) VALUES (?, ?, ?, ?, ?, ?)',
                           (fecha, tipo, 'Otros', descripcion, abs(soles), int(tarjeta_id)))
                agregados += 1
        
        con.commit()
        con.close()
        return jsonify({'ok': True, 'agregados': agregados})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True, port=8000)
