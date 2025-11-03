import json
import csv
import os
import sqlite3
from datetime import datetime as dt, date, time, timedelta


contactos = dict()
salasActivas = dict()
reservaciones = dict()

DB_PATH = "reservas.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS clientes (
            clave INTEGER PRIMARY KEY AUTOINCREMENT,
            apellido TEXT NOT NULL,
            nombre TEXT NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS salas (
            codigo TEXT PRIMARY KEY,
            nombre TEXT NOT NULL,
            cupo INTEGER NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS reservaciones (
            folio INTEGER PRIMARY KEY AUTOINCREMENT,
            clave_cliente INTEGER NOT NULL,
            codigo_sala TEXT NOT NULL,
            fecha TEXT NOT NULL,
            hora TEXT NOT NULL,
            evento TEXT NOT NULL,
            estado TEXT DEFAULT 'ACTIVA',
            FOREIGN KEY(clave_cliente) REFERENCES clientes(clave),
            FOREIGN KEY(codigo_sala) REFERENCES salas(codigo)
        )
    """)
    conn.commit()
    conn.close()

def cargar_estado_memoria():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT clave, apellido, nombre FROM clientes")
    for clave, apellido, nombre in c.fetchall():
        contactos[clave] = (apellido, nombre)
    
    c.execute("SELECT codigo, nombre, cupo FROM salas")
    for codigo, nombre, cupo in c.fetchall():
        salasActivas[codigo] = (nombre, cupo)
   
    c.execute("SELECT folio, clave_cliente, codigo_sala, fecha, hora, evento, estado FROM reservaciones")
    for folio, clave_cliente, codigo_sala, fecha_txt, hora_txt, evento, estado in c.fetchall():
        fecha_obj = dt.strptime(fecha_txt, "%m-%d-%Y").date()
        hora_obj = dt.strptime(hora_txt, "%H:%M").time()
        reservaciones[folio] = (clave_cliente, codigo_sala, fecha_obj, hora_obj, evento, estado)
    conn.close()

def guardar_cliente_db(apellido, nombre):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO clientes (apellido, nombre) VALUES (?, ?)", (apellido, nombre))
    conn.commit()
    clave = c.lastrowid
    conn.close()
    return clave

def guardar_sala_db(codigo, nombre, cupo):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO salas (codigo, nombre, cupo) VALUES (?, ?, ?)", (codigo, nombre, cupo))
    conn.commit()
    conn.close()

def guardar_reservacion_db(clave_cliente, codigo_sala, fecha, hora, evento):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    fecha_txt = fecha.strftime("%m-%d-%Y")
    hora_txt = hora.strftime("%H:%M")
    c.execute("""INSERT INTO reservaciones (clave_cliente, codigo_sala, fecha, hora, evento, estado)
                 VALUES (?, ?, ?, ?, ?, 'ACTIVA')""", (clave_cliente, codigo_sala, fecha_txt, hora_txt, evento))
    conn.commit()
    folio = c.lastrowid
    conn.close()
    return folio

def actualizar_evento_db(folio, nuevo_nombre):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE reservaciones SET evento = ? WHERE folio = ?", (nuevo_nombre, folio))
    conn.commit()
    conn.close()

def cancelar_reservacion_db(folio):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE reservaciones SET estado = 'CANCELADA' WHERE folio = ?", (folio,))
    conn.commit()
    conn.close()

def ordenador(item):
    clave, (apellido, nombre) = item
    return (apellido.lower(), nombre.lower())

def mostrar_clientes():
    if not contactos:
        print("No hay Clientes registrados.")
        return
    print("CLAVE\tAPELLIDO\tNOMBRE")
    for clave, (apellido, nombre) in sorted(contactos.items(), key=ordenador):
        print(f"{clave}\t{apellido}\t{nombre}")

def turno_a_hora(turno_str):
    t = turno_str.strip().lower()
    if t == "matutino":
        return time(9, 0)
    if t == "vespertino":
        return time(15, 0)
    if t == "nocturno":
        return time(19, 0)
    return None

def preguntar_apellido():
    while True:
        apellido = input("Apellido(s) (obligatorio): ").strip()
        if not apellido:
            print("Error: Debes ingresar al menos un apellido.")
            continue
        if not apellido.replace(" ", "").isalpha():
            print("Error: El apellido solo debe contener letras y espacios.")
            continue
        return apellido

def preguntar_nombre():
    while True:
        nombre = input("Nombre(s) (obligatorio): ").strip()
        if not nombre:
            print("Error: Debes ingresar el nombre.")
            continue
        if not nombre.replace(" ", "").isalpha():
            print("Error: El nombre solo debe contener letras y espacios.")
            continue
        return nombre

def preguntar_cupo():
    while True:
        cupo = input("Capacidad de la sala (número entero mayor a 0): ").strip()
        if not cupo.isdigit():
            print("Error: El cupo debe ser numérico.")
            continue
        cupo_int = int(cupo)
        if cupo_int <= 0:
            print("Error: El cupo debe ser mayor que 0.")
            continue
        return cupo_int

def formato_turno(h):
    if h == time(9, 0): return "MATUTINO"
    if h == time(15, 0): return "VESPERTINO"
    if h == time(19, 0): return "NOCTURNO"
    return "DESCONOCIDO"

def imprimir_reporte_tabular(reservas):
    w_folio, w_sala, w_cliente, w_evento, w_turno = 6, 6, 25, 40, 10
    total_width = w_folio + w_sala + w_cliente + w_evento + w_turno + 5
    star_line = "*" * total_width
    print(star_line)
    print("REPORTE DE RESERVACIONES".center(total_width))
    print(star_line)
    header = f"{'FOLIO':<{w_folio}} {'SALA':<{w_sala}} {'CLIENTE':<{w_cliente}} {'EVENTO':<{w_evento}} {'TURNO':<{w_turno}}"
    print(header)
    print(star_line)
    for folio, c, s, f, h, ne in reservas:
        cliente = contactos.get(c, ("Cliente no encontrado", ""))
        cliente_str = f"{cliente[0]}, {cliente[1]}"
        evento_str = ne if len(ne) <= w_evento else ne[:w_evento-3] + "..."
        print(f"{folio:<{w_folio}} {s:<{w_sala}} {cliente_str:<{w_cliente}} {evento_str:<{w_evento}} {formato_turno(h):<{w_turno}}")
    print(star_line)
    
def exportar_reporte(reservas, fecha_reporte):
    if not reservas:
        print("No hay datos para exportar.")
        return
    print("\nElige formato de exportación:")
    print("1. CSV")
    print("2. JSON")
    print("3. Excel (formato especial)")
    elec = input("Opción (1-3): ").strip()
    
    timestamp = dt.now().strftime("%Y%m%d_%H%M%S")
    out_dir = f"export_report_{timestamp}"
    os.makedirs(out_dir, exist_ok=True)
    
    rows = []
    for folio, c, s, f, h, ne in reservas:
        cliente = contactos.get(c, ("Cliente no encontrado", ""))
        rows.append({
            "folio": folio,
            "sala": s,
            "cliente_apellidos": cliente[0],
            "cliente_nombre": cliente[1],
            "evento": ne,
            "turno": formato_turno(h),
            "fecha": f.strftime("%m-%d-%Y")
        })
        
    if elec == "1":
        csv_path = os.path.join(out_dir, f"reporte_{fecha_reporte.strftime('%m-%d-%Y')}.csv")
        with open(csv_path, "w", newline='', encoding="utf-8") as cf:
            writer = csv.DictWriter(cf, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        print(f"Reporte exportado a CSV: {csv_path}")
        
    elif elec == "2":
        json_path = os.path.join(out_dir, f"reporte_{fecha_reporte.strftime('%m-%d-%Y')}.json")
        with open(json_path, "w", encoding="utf-8") as jf:
            json.dump(rows, jf, ensure_ascii=False, indent=2)
            print(f"Reporte exportado a JSON: {json_path}")

    elif elec == "3":
        try:
            import pandas as pd
            from openpyxl.utils import get_column_letter
            from openpyxl.styles import Font, Border, Side, Alignment
            from openpyxl import load_workbook
        except:
            print("Bibliotecas faltantes, exportando CSV por compatibilidad.")
            return
        
        df = pd.DataFrame(rows)
        excel_path = os.path.join(out_dir, f"reporte_{fecha_reporte.strftime('%m-%d-%Y')}.xlsx")
        df.to_excel(excel_path, index=False, sheet_name="Reporte")
        
        wb = load_workbook(excel_path)
        ws = wb.active
        
        max_col = ws.max_column
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
        title = f"REPORTE DE RESERVACIONES PARA EL DÍA {fecha_reporte.strftime('%m-%d-%Y')}"
        ws.cell(row=1, column=1).value = title
        ws.cell(row=1, column=1).font = Font(bold=True)
        ws.cell(row=1, column=1).alignment = Alignment(horizontal="center")
        
        thick = Side(border_style="thick", color="000000")
        for col in range(1, max_col + 1):
            cell = ws.cell(row=2, column=col)
            cell.font = Font(bold=True)
            cell.border = Border(bottom=thick)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            
        for col_idx in range(1, max_col + 1):
            col_letter = get_column_letter(col_idx)
            ws.column_dimensions[col_letter].width = 20
            for row in range(3, ws.max_row + 1):
                ws[f"{col_letter}{row}"].alignment = Alignment(horizontal="center")
                
        wb.save(excel_path)
        print(f"Reporte exportado a Excel: {excel_path}") 
    else:
        print("Opción inválida.")


if not os.path.exists(DB_PATH):
    init_db()
    print("No se encontró una base de datos previa. Iniciando con estado vacío.")
else:
    cargar_estado_memoria()
    print("Datos cargados desde la base de datos existente.")

while True:
    print("\n--- Menú de opciones ---")
    print("1. Registrar Cliente")
    print("2. Registrar Sala")
    print("3. Registrar Reservación")
    print("4. Modificar nombre del evento")
    print("5. Consultar reservaciones por fecha (MM-DD-YYYY)")
    print("6. Cancelar una reservación")
    print("7. Salir")
    opcion = input("Elige una opción (1-7): ").strip()

    if opcion == "1":
        apellido = preguntar_apellido()
        nombre = preguntar_nombre()
        claveCliente = guardar_cliente_db(apellido, nombre)
        contactos[claveCliente] = (apellido, nombre)
        print(f"Cliente registrado exitosamente. Clave: {claveCliente}")

    elif opcion == "2":
        salaNombre = input("Nombre de la sala: ").strip()
        if not salaNombre:
            print("El nombre de la sala no puede estar vacío.")
            continue
        cupo_int = preguntar_cupo()
        codigoSala = f"S{len(salasActivas)+1:02d}"
        guardar_sala_db(codigoSala, salaNombre, cupo_int)
        salasActivas[codigoSala] = (salaNombre, cupo_int)
        print(f"Sala registrada exitosamente. Código: {codigoSala}")

    elif opcion == "3":
        if not contactos or not salasActivas:
            print("Primero registra clientes y salas.")
            continue

        mostrar_clientes()
        try:
            claveCliente_selec = int(input("Clave del cliente: ").strip())
        except:
            print("Clave inválida.")
            continue
        if claveCliente_selec not in contactos:
            print("Cliente no encontrado.")
            continue

        while True:
            fecha_str = input("Fecha de reservación (MM-DD-YYYY, mínimo 2 días antes): ").strip()
            try:
                fecha = dt.strptime(fecha_str, "%m-%d-%Y").date()
            except ValueError:
                print("Formato incorrecto.")
                continue
            if (fecha - date.today()).days < 2:
                print("Debe haber al menos 2 días de anticipación.")
                continue
            if fecha.weekday() == 6:  
                siguiente_lunes = fecha + timedelta(days=1)
                print(f"La fecha cae en domingo. Se propone el lunes {siguiente_lunes.strftime('%m-%d-%Y')}.")
                aceptar = input("¿Aceptas el lunes siguiente? [s/n]: ").strip().lower()
                if aceptar == 's':
                    fecha = siguiente_lunes
                    break
                else:
                    continue
            break

        turno_input = input("Turno (Matutino/Vespertino/Nocturno): ").strip()
        hora = turno_a_hora(turno_input)
        if not hora:
            print("Turno no válido.")
            continue

        disponibles = []
        for codigo, (salaNombre, cupo) in salasActivas.items():
            ocupado = any(s == codigo and f == fecha and h == hora and e == 'ACTIVA' for _, (c, s, f, h, _, e) in reservaciones.items())
            if not ocupado:
                disponibles.append((codigo, salaNombre, cupo))

        if not disponibles:
            print("No hay salas disponibles para esa fecha/turno.")
            continue

        print("Salas disponibles:")
        for codigo, salaNombre, cupo in disponibles:
            print(f"{codigo} - {salaNombre} (Cupo: {cupo})")

        codigoSala_selec = input("Código de sala: ").strip()
        if codigoSala_selec not in salasActivas:
            print("Sala inválida.")
            continue

        nombre_evento = input("Nombre del evento: ").strip()
        if not nombre_evento:
            print("El evento no puede estar vacío.")
            continue

        folio = guardar_reservacion_db(claveCliente_selec, codigoSala_selec, fecha, hora, nombre_evento)
        reservaciones[folio] = (claveCliente_selec, codigoSala_selec, fecha, hora, nombre_evento, 'ACTIVA')
        print(f"Reservación registrada con folio {folio}.")

    elif opcion == "4":
        if not reservaciones:
            print("No hay reservaciones registradas.")
            continue

        inicio_str = input("Fecha inicio (MM-DD-YYYY): ").strip()
        fin_str = input("Fecha fin (MM-DD-YYYY): ").strip()
        try:
            fi = dt.strptime(inicio_str, "%m-%d-%Y").date()
            ff = dt.strptime(fin_str, "%m-%d-%Y").date()
        except:
            print("Formato inválido.")
            continue
        if ff < fi:
            print("Rango inválido.")
            continue

        eventos = [(f, c, s, fe, h, ne) for f, (c, s, fe, h, ne, e) in reservaciones.items() if fi <= fe <= ff and e == 'ACTIVA']
        if not eventos:
            print("No se encontraron reservaciones en el rango.")
            continue

        imprimir_reporte_tabular(eventos)
        try:
            folio_sel = int(input("Folio a modificar: ").strip())
        except:
            print("Entrada inválida.")
            continue

        if folio_sel not in reservaciones or reservaciones[folio_sel][5] != 'ACTIVA':
            print("Folio inexistente o cancelado.")
            continue

        nuevo_nombre = input("Nuevo nombre del evento: ").strip()
        if not nuevo_nombre:
            print("No puede estar vacío.")
            continue

        actualizar_evento_db(folio_sel, nuevo_nombre)
        c, s, f, h, _, e = reservaciones[folio_sel]
        reservaciones[folio_sel] = (c, s, f, h, nuevo_nombre, e)
        print("Evento actualizado correctamente.")

    elif opcion == "5":
        fecha_str = input("Fecha del reporte (MM-DD-YYYY): ").strip()
        try:
            fecha_reporte = dt.strptime(fecha_str, "%m-%d-%Y").date()
        except:
            print("Formato inválido.")
            continue

        reservas_filtradas = [(f, c, s, fe, h, ne) for f, (c, s, fe, h, ne, e) in reservaciones.items() if fe == fecha_reporte and e == 'ACTIVA']
        if not reservas_filtradas:
            print("No hay reservaciones para esa fecha.")
            continue

        imprimir_reporte_tabular(reservas_filtradas)
        if input("¿Exportar reporte? [s/n]: ").strip().lower() == 's':
            exportar_reporte(reservas_filtradas, fecha_reporte)

    elif opcion == "6":
        print("=== Cancelar una reservación ===")
        inicio_str = input("Fecha inicio (MM-DD-YYYY): ").strip()
        fin_str = input("Fecha fin (MM-DD-YYYY): ").strip()
        try:
            fi = dt.strptime(inicio_str, "%m-%d-%Y").date()
            ff = dt.strptime(fin_str, "%m-%d-%Y").date()
        except:
            print("Formato inválido.")
            continue

        if ff < fi:
            print("Rango inválido.")
            continue

        hoy = date.today()
        disponibles = [(f, c, s, fe, h, ne) for f, (c, s, fe, h, ne, e) in reservaciones.items() if fi <= fe <= ff and e == 'ACTIVA']

        if not disponibles:
            print("No se encontraron reservaciones activas en ese rango.")
            continue

        imprimir_reporte_tabular(disponibles)
        try:
            folio_sel = int(input("Folio de la reservación a cancelar: ").strip())
        except:
            print("Entrada inválida.")
            continue

        if folio_sel not in reservaciones or reservaciones[folio_sel][5] != 'ACTIVA':
            print("Folio no válido o ya cancelado.")
            continue

        _, _, fecha_r, _, _, _ = reservaciones[folio_sel]
        if (fecha_r - hoy).days < 2:
            print("Solo puede cancelarse con al menos 2 días de anticipación.")
            continue

        confirmar = input("¿Confirmas cancelar la reservación? [s/n]: ").strip().lower()
        if confirmar == 's':
            cancelar_reservacion_db(folio_sel)
            c, s, f, h, ne, _ = reservaciones[folio_sel]
            reservaciones[folio_sel] = (c, s, f, h, ne, 'CANCELADA')
            print("Reservación cancelada exitosamente.")
        else:
            print("Operación cancelada por el usuario.")

    elif opcion == "7":
        print("Saliendo del sistema...")
        break
    else:
        print("Opción inválida.")
