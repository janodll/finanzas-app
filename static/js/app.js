document.getElementById('fecha').valueAsDate = new Date();

function mostrarTab(tabName) {
    document.querySelectorAll('.tab-content').forEach(tab => tab.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.getElementById(tabName).classList.add('active');
    event.target.classList.add('active');
    
    if (tabName === 'graficos') cargarGraficos();
}

document.getElementById('formTransaccion').addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = {
        fecha: document.getElementById('fecha').value,
        tipo: document.getElementById('tipo').value,
        categoria: document.getElementById('categoria').value,
        descripcion: document.getElementById('descripcion').value,
        monto: document.getElementById('monto').value,
        tarjeta_id: document.getElementById('tarjeta').value
    };
    const response = await fetch('/api/agregar', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(data)
    });
    if (response.ok) {
        alert('✅ Transacción agregada');
        document.getElementById('formTransaccion').reset();
        document.getElementById('fecha').valueAsDate = new Date();
        cargarSaldos();
        cargarDeudas();
        cargarTransacciones();
        cargarResumen();
    }
});

async function cargarSaldos() {
    const response = await fetch('/api/saldos');
    const saldos = await response.json();
    const div = document.getElementById('saldos');
    div.innerHTML = '';
    saldos.forEach(s => {
        const color = s.saldo >= 0 ? '#00f2fe' : '#f5576c';
        div.innerHTML += `<div class="saldo-item" style="border-left: 4px solid ${color}"><strong>${s.nombre}:</strong> <span style="color: ${color}">S/${s.saldo.toFixed(2)}</span></div>`;
    });
}

async function cargarDeudas() {
    const response = await fetch('/api/deudas');
    const deudas = await response.json();
    const div = document.getElementById('deudas');
    div.innerHTML = '';
    deudas.filter(d => d.tipo === 'Credito').forEach(d => {
        const color = d.deuda > 0 ? '#f5576c' : '#00f2fe';
        div.innerHTML += `<div class="deuda-item" style="border-left: 4px solid ${color}"><strong>${d.nombre}:</strong> <span style="color: ${color}">S/${d.deuda.toFixed(2)}</span></div>`;
    });
}

async function cargarTransacciones() {
    const response = await fetch('/api/transacciones');
    const transacciones = await response.json();
    const tbody = document.getElementById('tablaTransacciones');
    tbody.innerHTML = '';
    transacciones.forEach(t => {
        tbody.innerHTML += `
            <tr class="${t.tipo.toLowerCase()}">
                <td>${t.fecha}</td>
                <td><span class="badge ${t.tipo.toLowerCase()}">${t.tipo}</span></td>
                <td>${t.categoria}</td>
                <td>${t.descripcion || '-'}</td>
                <td>S/${parseFloat(t.monto).toFixed(2)}</td>
                <td><button onclick="eliminarTransaccion(${t.id})" class="btn-delete">🗑️</button></td>
            </tr>
        `;
    });
}

async function eliminarTransaccion(id) {
    if (confirm('¿Eliminar esta transacción?')) {
        await fetch(`/api/eliminar/${id}`, {method: 'DELETE'});
        cargarTransacciones();
        cargarSaldos();
        cargarDeudas();
        cargarResumen();
    }
}

async function cargarResumen() {
    const response = await fetch('/api/resumen');
    const datos = await response.json();
    const resumen = document.getElementById('resumen');
    resumen.innerHTML = '';
    const agrupadoTipo = {};
    datos.forEach(item => {
        agrupadoTipo[item.tipo] = (agrupadoTipo[item.tipo] || 0) + item.total;
    });
    for (const [tipo, total] of Object.entries(agrupadoTipo)) {
        resumen.innerHTML += `
            <div class="resumen-card ${tipo.toLowerCase()}">
                <h3>${tipo}</h3>
                <div class="monto">S/${total.toFixed(2)}</div>
            </div>
        `;
    }
}

async function cargarGraficos() {
    const response1 = await fetch('/api/grafico-categorias');
    const categorias = await response1.json();
    
    const labels1 = categorias.map(c => c.categoria);
    const values1 = categorias.map(c => c.total);
    
    Plotly.newPlot('grafico-categorias', [{labels: labels1, values: values1, type: 'pie'}], {title: 'Gastos por Categoría', height: 400});
    
    const response2 = await fetch('/api/grafico-tendencia');
    const tendencia = await response2.json();
    
    const meses = [...new Set(tendencia.map(t => t.mes))];
    const gastos = meses.map(m => tendencia.filter(t => t.mes === m && t.tipo === 'GASTO').reduce((a, b) => a + b.total, 0));
    const ingresos = meses.map(m => tendencia.filter(t => t.mes === m && t.tipo === 'INGRESO').reduce((a, b) => a + b.total, 0));
    
    Plotly.newPlot('grafico-tendencia', [
        {x: meses, y: gastos, name: 'Gastos', type: 'scatter', mode: 'lines+markers'},
        {x: meses, y: ingresos, name: 'Ingresos', type: 'scatter', mode: 'lines+markers'}
    ], {title: 'Gastos vs Ingresos', height: 400, xaxis: {title: 'Mes'}, yaxis: {title: 'Monto (S/)'}});
}

cargarSaldos();
cargarDeudas();
cargarTransacciones();
cargarResumen();
