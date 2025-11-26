from flask import Flask, render_template, request, redirect, url_for, flash, session
from datetime import datetime, timedelta
import sqlite3
import hashlib
from functools import wraps

app = Flask(__name__)
app.secret_key = 'clave_secreta_consultorio_manos_abiertas_2024'

def init_database():
    conn = sqlite3.connect('consultorio.db')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS medicos (
            id_medico INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            especialidad TEXT NOT NULL
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS pacientes (
            id_paciente INTEGER PRIMARY KEY AUTOINCREMENT,
            nombres TEXT NOT NULL,
            apellidos TEXT NOT NULL,
            ci TEXT NOT NULL UNIQUE,
            fecha_nac DATE NOT NULL,
            telefono TEXT,
            direccion TEXT
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS servicios (
            id_servicio INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_servicio TEXT NOT NULL,
            costo REAL NOT NULL,
            descripcion TEXT
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_usuario TEXT NOT NULL UNIQUE,
            contraseña TEXT NOT NULL,
            rol TEXT NOT NULL
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS citas (
            id_cita INTEGER PRIMARY KEY AUTOINCREMENT,
            id_paciente INTEGER NOT NULL,
            id_medico INTEGER NOT NULL,
            fecha DATE NOT NULL,
            hora TIME NOT NULL,
            motivo TEXT NOT NULL,
            estado TEXT DEFAULT 'programada',
            FOREIGN KEY (id_paciente) REFERENCES pacientes (id_paciente),
            FOREIGN KEY (id_medico) REFERENCES medicos (id_medico)
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS historial_medico (
            id_historial INTEGER PRIMARY KEY AUTOINCREMENT,
            id_paciente INTEGER NOT NULL,
            id_medico INTEGER NOT NULL,
            id_servicio INTEGER NOT NULL,
            diagnostico TEXT NOT NULL,
            tratamiento TEXT NOT NULL,
            fecha_registro DATE NOT NULL,
            FOREIGN KEY (id_paciente) REFERENCES pacientes (id_paciente),
            FOREIGN KEY (id_medico) REFERENCES medicos (id_medico),
            FOREIGN KEY (id_servicio) REFERENCES servicios (id_servicio)
        )
    ''')
    
    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# Decoradores para control de acceso
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'usuario_id' not in session:
            flash('Debe iniciar sesión para acceder a esta página', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

init_database()

# ===== RUTAS DE AUTENTICACIÓN =====
@app.route('/')
def login():
    if 'usuario_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/auth', methods=['POST'])
def auth():
    nombre_usuario = request.form['nombre_usuario']
    contraseña = hash_password(request.form['contraseña'])
    
    conn = sqlite3.connect('consultorio.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM usuarios WHERE nombre_usuario = ? AND contraseña = ?', 
                  (nombre_usuario, contraseña))
    usuario = cursor.fetchone()
    conn.close()  
    if usuario:
        session['usuario_id'] = usuario['id_usuario']
        session['nombre_usuario'] = usuario['nombre_usuario']
        session['rol'] = usuario['rol']
        flash(f'✅ Bienvenido/a {usuario["nombre_usuario"]} ({usuario["rol"].title()})', 'success')
        return redirect(url_for('dashboard'))
    else:
        flash('❌ Usuario o contraseña incorrectos', 'danger')
        return redirect(url_for('login'))
@app.route('/dashboard')
@login_required
def dashboard():
    conn = sqlite3.connect('consultorio.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) as total FROM pacientes')
    total_pacientes = cursor.fetchone()['total']
    
    fecha_hoy = datetime.now().strftime('%Y-%m-%d')
    cursor.execute('SELECT COUNT(*) as total FROM citas WHERE fecha = ?', (fecha_hoy,))
    resultado = cursor.fetchone()
    citas_hoy = resultado['total'] if resultado else 0
    
    cursor.execute('SELECT COUNT(*) as total FROM medicos')
    total_medicos = cursor.fetchone()['total']
    
    cursor.execute('SELECT COUNT(*) as total FROM servicios')
    total_servicios = cursor.fetchone()['total']
    
    cursor.execute('''
        SELECT c.*, p.nombres, p.apellidos, m.nombre as medico_nombre 
        FROM citas c 
        JOIN pacientes p ON c.id_paciente = p.id_paciente 
        JOIN medicos m ON c.id_medico = m.id_medico 
        WHERE c.fecha = ?
        ORDER BY c.hora
    ''', (fecha_hoy,))
    citas_hoy_detalle = cursor.fetchall()
    
    conn.close()
    
    return render_template('dashboard.html', 
                         total_pacientes=total_pacientes,
                         citas_hoy=citas_hoy,
                         total_medicos=total_medicos,
                         total_servicios=total_servicios,
                         citas_hoy_detalle=citas_hoy_detalle,
                         fecha_hoy=fecha_hoy)

@app.route('/logout')
def logout():
    session.clear()
    flash('🔒 Sesión cerrada correctamente', 'info')
    return redirect(url_for('login'))

# ===== RUTAS PARA PACIENTES =====
@app.route('/pacientes')
@login_required
def index_pacientes():
    conn = sqlite3.connect('consultorio.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    buscar = request.args.get('buscar', '')
    
    if buscar:
        cursor.execute('''
            SELECT * FROM pacientes 
            WHERE nombres LIKE ? OR apellidos LIKE ? OR ci LIKE ?
            ORDER BY apellidos, nombres
        ''', (f'%{buscar}%', f'%{buscar}%', f'%{buscar}%'))
    else:
        cursor.execute('SELECT * FROM pacientes ORDER BY apellidos, nombres')
    
    pacientes = cursor.fetchall()
    conn.close()
    return render_template('index_pacientes.html', pacientes=pacientes, buscar=buscar)

@app.route('/create_paciente')
@login_required
def create_paciente():
    return render_template('create_paciente.html')
@app.route('/save_paciente', methods=["POST"])
@login_required
def save_paciente():
    nombres = request.form['nombres']
    apellidos = request.form['apellidos']
    ci = request.form['ci']
    fecha_nac = request.form['fecha_nac']
    telefono = request.form['telefono']
    direccion = request.form['direccion']
    
    conn = sqlite3.connect('consultorio.db')
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO pacientes (nombres, apellidos, ci, fecha_nac, telefono, direccion) 
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (nombres, apellidos, ci, fecha_nac, telefono, direccion))
        conn.commit()
        flash('✅ Paciente registrado exitosamente', 'success')
    except sqlite3.IntegrityError:
        flash('❌ Error: Ya existe un paciente con esa cédula de identidad', 'danger')
    except Exception as e:
        flash(f'❌ Error al registrar paciente: {str(e)}', 'danger')
    finally:
        conn.close()
    
    return redirect(url_for('index_pacientes'))

@app.route('/edit_paciente/<int:id>')
@login_required
def edit_paciente(id):
    conn = sqlite3.connect('consultorio.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM pacientes WHERE id_paciente = ?', (id,))
    paciente = cursor.fetchone()
    conn.close()
    
    if not paciente:
        flash('❌ Paciente no encontrado', 'danger')
        return redirect(url_for('index_pacientes'))
        
    return render_template('edit_paciente.html', paciente=paciente)

@app.route('/update_paciente/<int:id>', methods=["POST"])
@login_required
def update_paciente(id):
    nombres = request.form['nombres']
    apellidos = request.form['apellidos']
    ci = request.form['ci']
    fecha_nac = request.form['fecha_nac']
    telefono = request.form['telefono']
    direccion = request.form['direccion']
    
    conn = sqlite3.connect('consultorio.db')
    cursor = conn.cursor()
    try:
        cursor.execute('''
            UPDATE pacientes 
            SET nombres=?, apellidos=?, ci=?, fecha_nac=?, telefono=?, direccion=?
            WHERE id_paciente=?
        ''', (nombres, apellidos, ci, fecha_nac, telefono, direccion, id))
        conn.commit()
        flash('✅ Paciente actualizado exitosamente', 'success')
    except Exception as e:
        flash(f'❌ Error al actualizar paciente: {str(e)}', 'danger')
    finally:
        conn.close()
    
    return redirect(url_for('index_pacientes'))

@app.route('/delete_paciente/<int:id>')
@login_required
def delete_paciente(id):
    conn = sqlite3.connect('consultorio.db')
    cursor = conn.cursor()
    try:
        cursor.execute('DELETE FROM pacientes WHERE id_paciente = ?', (id,))
        conn.commit()
        flash('✅ Paciente eliminado exitosamente', 'success')
    except Exception as e:
        flash(f'❌ Error al eliminar paciente: {str(e)}', 'danger')
    finally:
        conn.close()
    
    return redirect(url_for('index_pacientes'))

# ===== RUTAS PARA MÉDICOS =====
@app.route('/medicos')
@login_required
def index_medicos():
    conn = sqlite3.connect('consultorio.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM medicos ORDER BY nombre')
    medicos = cursor.fetchall()
    conn.close()
    return render_template('index_medicos.html', medicos=medicos)
@app.route('/create_medico')
@login_required
def create_medico():
    return render_template('create_medico.html')

@app.route('/save_medico', methods=["POST"])
@login_required
def save_medico():
    nombre = request.form['nombre']
    especialidad = request.form['especialidad']
    
    conn = sqlite3.connect('consultorio.db')
    cursor = conn.cursor()
    try:
        cursor.execute('INSERT INTO medicos (nombre, especialidad) VALUES (?, ?)', 
                      (nombre, especialidad))
        conn.commit()
        flash('✅ Médico registrado exitosamente', 'success')
    except Exception as e:
        flash(f'❌ Error al registrar médico: {str(e)}', 'danger')
    finally:
        conn.close()
    
    return redirect(url_for('index_medicos'))

# ===== RUTAS PARA CITAS =====
@app.route('/citas')
@login_required
def index_citas():
    conn = sqlite3.connect('consultorio.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    fecha = request.args.get('fecha', datetime.now().strftime('%Y-%m-%d'))
    
    cursor.execute('''
        SELECT c.*, p.nombres, p.apellidos, m.nombre as medico_nombre, m.especialidad
        FROM citas c 
        JOIN pacientes p ON c.id_paciente = p.id_paciente 
        JOIN medicos m ON c.id_medico = m.id_medico 
        WHERE c.fecha = ?
        ORDER BY c.hora
    ''', (fecha,))
    citas = cursor.fetchall()
    conn.close()
    return render_template('index_citas.html', citas=citas, fecha_seleccionada=fecha)

@app.route('/create_cita')
@login_required
def create_cita():
    conn = sqlite3.connect('consultorio.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM pacientes ORDER BY apellidos, nombres')
    pacientes = cursor.fetchall()
    
    cursor.execute('SELECT * FROM medicos ORDER BY nombre')
    medicos = cursor.fetchall()
    
    conn.close()
    return render_template('create_cita.html', pacientes=pacientes, medicos=medicos)

@app.route('/save_cita', methods=["POST"])
@login_required
def save_cita():
    id_paciente = request.form['id_paciente']
    id_medico = request.form['id_medico']
    fecha = request.form['fecha']
    hora = request.form['hora']
    motivo = request.form['motivo']
    
    conn = sqlite3.connect('consultorio.db')
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO citas (id_paciente, id_medico, fecha, hora, motivo) 
            VALUES (?, ?, ?, ?, ?)
        ''', (id_paciente, id_medico, fecha, hora, motivo))
        conn.commit()
        flash('✅ Cita registrada exitosamente', 'success')
    except Exception as e:
        flash(f'❌ Error al registrar cita: {str(e)}', 'danger')
    finally:
        conn.close()
    
    return redirect(url_for('index_citas'))
@app.route('/completar_cita/<int:id>')
@login_required
def completar_cita(id):
    conn = sqlite3.connect('consultorio.db')
    cursor = conn.cursor()
    try:
        cursor.execute('UPDATE citas SET estado = "completada" WHERE id_cita = ?', (id,))
        conn.commit()
        flash('✅ Cita marcada como completada', 'success')
    except Exception as e:
        flash(f'❌ Error al completar cita: {str(e)}', 'danger')
    finally:
        conn.close()
    
    return redirect(url_for('index_citas'))

# ===== RUTAS PARA SERVICIOS =====
@app.route('/servicios')
@login_required
def index_servicios():
    conn = sqlite3.connect('consultorio.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM servicios ORDER BY nombre_servicio')
    servicios = cursor.fetchall()
    conn.close()
    return render_template('index_servicios.html', servicios=servicios)

@app.route('/create_servicio')
@login_required
def create_servicio():
    return render_template('create_servicio.html')

@app.route('/save_servicio', methods=["POST"])
@login_required
def save_servicio():
    nombre_servicio = request.form['nombre_servicio']
    costo = request.form['costo']
    descripcion = request.form['descripcion']
    
    conn = sqlite3.connect('consultorio.db')
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO servicios (nombre_servicio, costo, descripcion) 
            VALUES (?, ?, ?)
        ''', (nombre_servicio, costo, descripcion))
        conn.commit()
        flash('✅ Servicio registrado exitosamente', 'success')
    except Exception as e:
        flash(f'❌ Error al registrar servicio: {str(e)}', 'danger')
    finally:
        conn.close()
    
    return redirect(url_for('index_servicios'))

# ===== RUTAS PARA HISTORIAL MÉDICO =====
@app.route('/historial')
@login_required
def index_historial():
    conn = sqlite3.connect('consultorio.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT h.*, p.nombres, p.apellidos, m.nombre as medico_nombre, s.nombre_servicio
        FROM historial_medico h
        JOIN pacientes p ON h.id_paciente = p.id_paciente
        JOIN medicos m ON h.id_medico = m.id_medico
        JOIN servicios s ON h.id_servicio = s.id_servicio
        ORDER BY h.fecha_registro DESC
    ''')
    historial = cursor.fetchall()
    conn.close()
    return render_template('index_historial.html', historial=historial)

@app.route('/create_historial')
@login_required
def create_historial():
    conn = sqlite3.connect('consultorio.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM pacientes ORDER BY apellidos, nombres')
    pacientes = cursor.fetchall()
    
    cursor.execute('SELECT * FROM medicos ORDER BY nombre')
    medicos = cursor.fetchall()
    
    cursor.execute('SELECT * FROM servicios ORDER BY nombre_servicio')
    servicios = cursor.fetchall()
    
    conn.close()
    return render_template('create_historial.html', 
                         pacientes=pacientes, 
                         medicos=medicos, 
                         servicios=servicios)
@app.route('/save_historial', methods=["POST"])
@login_required
def save_historial():
    id_paciente = request.form['id_paciente']
    id_medico = request.form['id_medico']
    id_servicio = request.form['id_servicio']
    diagnostico = request.form['diagnostico']
    tratamiento = request.form['tratamiento']
    fecha_registro = datetime.now().strftime('%Y-%m-%d')
    
    conn = sqlite3.connect('consultorio.db')
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO historial_medico (id_paciente, id_medico, id_servicio, diagnostico, tratamiento, fecha_registro) 
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (id_paciente, id_medico, id_servicio, diagnostico, tratamiento, fecha_registro))
        conn.commit()
        flash('✅ Historial médico registrado exitosamente', 'success')
    except Exception as e:
        flash(f'❌ Error al registrar historial: {str(e)}', 'danger')
    finally:
        conn.close()
    
    return redirect(url_for('index_historial'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)