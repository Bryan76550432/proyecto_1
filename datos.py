import hashlib
import sqlite3
from datetime import datetime


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def init_database():
    """Inicializa la estructura de la base de datos"""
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
    print("✅ Estructura de base de datos creada")

def insertar_datos():
    """Inserta datos de prueba en la base de datos"""
    init_database()
    
    conn = sqlite3.connect('consultorio.db')
    cursor = conn.cursor()
    
    # Limpiar tablas existentes
    cursor.execute('DELETE FROM historial_medico')
    cursor.execute('DELETE FROM citas')
    cursor.execute('DELETE FROM servicios')
    cursor.execute('DELETE FROM medicos')
    cursor.execute('DELETE FROM pacientes')
    cursor.execute('DELETE FROM usuarios')
    
    # Médicos
    medicos = [
        ('Dr. Carlos Mendoza', 'Medicina General'),
        ('Dra. Ana López', 'Pediatría'),
        ('Dr. Roberto Silva', 'Cardiología'),
        ('Dra. María García', 'Ginecología'),
        ('Dr. Javier Ruiz', 'Dermatología')
    ]
    
    # Pacientes
    pacientes = [
        ('Juan', 'Pérez', '1234567', '1985-03-15', '78765432', 'Av. Siempre Viva 123'),
        ('María', 'González', '2345678', '1990-07-22', '69874521', 'Calle Falsa 456'),
        ('Carlos', 'Rodríguez', '3456789', '1978-11-30', '61234567', 'Plaza Central 789'),
        ('Ana', 'Martínez', '4567890', '1982-05-18', '72345678', 'Barrio Norte 321'),
        ('Luis', 'Fernández', '5678901', '1995-09-12', '63456789', 'Zona Sur 654'),
        ('Laura', 'Díaz', '6789012', '1988-12-03', '74567890', 'Centro 987'),
        ('Pedro', 'Sánchez', '7890123', '1975-02-28', '65678901', 'Urbanización Este 159'),
        ('Sofía', 'Ramírez', '8901234', '1992-08-14', '76789012', 'Colina Oeste 753')
    ]
    
    # Servicios
    servicios = [
        ('Consulta General', 50.00, 'Consulta médica general de medicina familiar'),
        ('Control Pediátrico', 60.00, 'Control y seguimiento de niño sano'),
        ('Electrocardiograma', 120.00, 'Estudio cardíaco por electrocardiograma'),
        ('Ecografía', 150.00, 'Estudio por imagen ecográfica'),
        ('Análisis de Sangre', 80.00, 'Perfil bioquímico completo'),
        ('Vacunación', 40.00, 'Aplicación de vacunas programadas'),
        ('Curaciones', 30.00, 'Limpieza y curación de heridas'),
        ('Control Prenatal', 70.00, 'Seguimiento de embarazo')
    ]
    
    # Usuarios
    usuarios = [
        ('admin', hash_password('admin123'), 'administrador'),
        ('recepcion', hash_password('recepcion123'), 'recepcionista'),
        ('medico1', hash_password('medico123'), 'medico')
    ]
    
    # Insertar datos
    cursor.executemany('INSERT INTO medicos (nombre, especialidad) VALUES (?, ?)', medicos)
    print(f"✅ {len(medicos)} médicos insertados")
    
    cursor.executemany(
        'INSERT INTO pacientes (nombres, apellidos, ci, fecha_nac, telefono, direccion) VALUES (?, ?, ?, ?, ?, ?)', 
        pacientes
    )
    print(f"✅ {len(pacientes)} pacientes insertados")
    
    cursor.executemany('INSERT INTO servicios (nombre_servicio, costo, descripcion) VALUES (?, ?, ?)', servicios)
    print(f"✅ {len(servicios)} servicios insertados")
    
    cursor.executemany('INSERT INTO usuarios (nombre_usuario, contraseña, rol) VALUES (?, ?, ?)', usuarios)
    print(f"✅ {len(usuarios)} usuarios insertados")
    
    # Citas para hoy
    fecha_hoy = datetime.now().strftime('%Y-%m-%d')
    citas = [
        (1, 1, fecha_hoy, '09:00', 'Control rutinario'),
        (2, 2, fecha_hoy, '10:30', 'Control pediátrico'),
        (3, 3, fecha_hoy, '11:00', 'Dolor en el pecho'),
        (4, 4, fecha_hoy, '15:30', 'Control prenatal'),
        (5, 1, fecha_hoy, '16:45', 'Consulta general')
    ]
    
    cursor.executemany(
        'INSERT INTO citas (id_paciente, id_medico, fecha, hora, motivo) VALUES (?, ?, ?, ?, ?)', 
        citas
    )
    print(f"✅ {len(citas)} citas insertadas para hoy ({fecha_hoy})")
    
    # Historial médico
    historial = [
        (1, 1, 1, 'Hipertensión arterial leve', 'Control de presión arterial cada 15 días, dieta baja en sal', '2024-12-10'),
        (2, 2, 2, 'Control niño sano - desarrollo normal', 'Vacunación según calendario, alimentación balanceada', '2024-12-11'),
        (3, 3, 3, 'Arritmia cardíaca', 'Electrocardiograma, referencia a cardiólogo', '2024-12-12')
    ]
    
    cursor.executemany(
        'INSERT INTO historial_medico (id_paciente, id_medico, id_servicio, diagnostico, tratamiento, fecha_registro) VALUES (?, ?, ?, ?, ?, ?)', 
        historial
    )
    print(f"✅ {len(historial)} registros de historial insertados")
    
    conn.commit()
    conn.close()
    
    print("\n🎉 BASE DE DATOS COMPLETAMENTE CONFIGURADA!")
    print("📊 Resumen:")
    print(f"   - {len(medicos)} médicos")
    print(f"   - {len(pacientes)} pacientes") 
    print(f"   - {len(servicios)} servicios")
    print(f"   - {len(usuarios)} usuarios")
    print(f"   - {len(citas)} citas para hoy")
    print(f"   - {len(historial)} registros de historial")
    print("\n🚀 Ahora ejecuta: python app.py")
    print("🌐 Ve a: http://localhost:5000")


if __name__ == '__main__':
    insertar_datos()