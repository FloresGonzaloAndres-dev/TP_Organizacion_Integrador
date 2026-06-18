"""
============================================================
 GESTION DE VACACIONES - CLINICA ODONTOLOGICA (simulacion)
============================================================
Simula localmente, sin servidor ni base de datos real, el
flujo descripto en los 3 diagramas:

  1) Gestion del Usuario   -> bucle principal de interaccion
  2) Gestion del ChatBox   -> capa intermedia (menu, opciones)
  3) Sistema de Gestion    -> backend: valida credenciales,
                              consulta el "Excel" (aqui CSV) y
                              aplica las reglas de negocio.

Los archivos data/usuarios.csv y data/vacaciones.csv hacen de
base de datos (tal como se haria con Excel en la version real).

REGLA DE NEGOCIO incluida (ajustable mas abajo en DOTACION_MINIMA):
  Por cada cargo (Dentista, Radiologo, Recepcionista) se define
  una dotacion minima que SIEMPRE debe quedar disponible (no de
  vacaciones) en cualquier dia del periodo solicitado. Por ejemplo,
  si hay 3 radiologos y la minima es 2, no se puede aprobar una
  solicitud que deje solo 1 radiologo disponible ese periodo.

Ejecutar con:
    python main.py
============================================================
"""

import csv
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USUARIOS_CSV = os.path.join(BASE_DIR, "data", "usuarios.csv")
VACACIONES_CSV = os.path.join(BASE_DIR, "data", "vacaciones.csv")

USUARIOS_FIELDS = ["usuario", "password", "nombre", "cargo", "dias_disponibles"]
VACACIONES_FIELDS = ["usuario", "fecha_inicio", "fecha_fin", "dias", "estado", "motivo"]

# Dotacion minima requerida por cargo (cuantos deben quedar SIN vacaciones
# en cualquier dia del periodo solicitado). Ajustar segun la politica real.
DOTACION_MINIMA = {
    "Dentista": 2,
    "Radiologo": 2,
    "Recepcionista": 1,
}


# ============================================================
# CAPA DE DATOS (simula el Excel / tabla del Sistema de Gestion)
# ============================================================

def asegurar_archivos():
    """Crea los CSV con datos de ejemplo si todavia no existen,
    para que el programa funcione aunque se borren los archivos."""
    os.makedirs(os.path.join(BASE_DIR, "data"), exist_ok=True)

    if not os.path.isfile(USUARIOS_CSV):
        with open(USUARIOS_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=USUARIOS_FIELDS)
            writer.writeheader()
            writer.writerows([
                {"usuario": "jperez", "password": "1234", "nombre": "Juan Perez", "cargo": "Dentista", "dias_disponibles": "15"},
                {"usuario": "lrodriguez", "password": "1234", "nombre": "Laura Rodriguez", "cargo": "Dentista", "dias_disponibles": "18"},
                {"usuario": "ctorres", "password": "1234", "nombre": "Carlos Torres", "cargo": "Dentista", "dias_disponibles": "4"},
                {"usuario": "agomez", "password": "1234", "nombre": "Ana Gomez", "cargo": "Radiologo", "dias_disponibles": "20"},
                {"usuario": "fdiaz", "password": "1234", "nombre": "Fernando Diaz", "cargo": "Radiologo", "dias_disponibles": "14"},
                {"usuario": "ncruz", "password": "1234", "nombre": "Nicolas Cruz", "cargo": "Radiologo", "dias_disponibles": "10"},
                {"usuario": "mlopez", "password": "1234", "nombre": "Maria Lopez", "cargo": "Recepcionista", "dias_disponibles": "10"},
                {"usuario": "svega", "password": "1234", "nombre": "Sofia Vega", "cargo": "Recepcionista", "dias_disponibles": "16"},
            ])

    if not os.path.isfile(VACACIONES_CSV):
        with open(VACACIONES_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=VACACIONES_FIELDS)
            writer.writeheader()
            writer.writerows([
                {"usuario": "agomez", "fecha_inicio": "2026-07-01", "fecha_fin": "2026-07-10", "dias": "10", "estado": "Aprobado", "motivo": "-"},
                {"usuario": "mlopez", "fecha_inicio": "2026-03-01", "fecha_fin": "2026-03-05", "dias": "5", "estado": "Aprobado", "motivo": "-"},
            ])


def leer_usuarios():
    with open(USUARIOS_CSV, newline="", encoding="utf-8") as f:
        return {row["usuario"]: row for row in csv.DictReader(f)}


def escribir_usuarios(usuarios):
    with open(USUARIOS_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=USUARIOS_FIELDS)
        writer.writeheader()
        writer.writerows(usuarios.values())


def leer_vacaciones():
    with open(VACACIONES_CSV, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def agregar_registro_vacacion(usuario, fecha_inicio, fecha_fin, dias, estado, motivo):
    with open(VACACIONES_CSV, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=VACACIONES_FIELDS)
        writer.writerow({
            "usuario": usuario, "fecha_inicio": fecha_inicio, "fecha_fin": fecha_fin,
            "dias": dias, "estado": estado, "motivo": motivo,
        })


# ============================================================
# SISTEMA DE GESTION (logica de negocio / backend)
# ============================================================

def validar_credenciales(usuario, password):
    """-> 'Validar Credenciales' / 'Credenciales Validas?' (diagrama 3)"""
    user = leer_usuarios().get(usuario)
    if user and user["password"] == password:
        return user
    return None


def consultar_saldo_dias(usuario):
    """-> 'Solicitar saldo de dias' + 'Consultar Excel'"""
    user = leer_usuarios().get(usuario)
    return int(user["dias_disponibles"]) if user else None


def consultar_fechas_asignadas(usuario):
    """-> 'Solicitar Fechas asignadas' + 'Consultar Excel'"""
    return [v for v in leer_vacaciones()
            if v["usuario"] == usuario and v["estado"] == "Aprobado"]


def _fechas_superpuestas(ini1, fin1, ini2, fin2):
    return ini1 <= fin2 and ini2 <= fin1


def verificar_dotacion_minima(cargo, usuario_solicitante, fecha_inicio, fecha_fin):
    """Regla de negocio: revisa que, si se aprueba esta solicitud, no quede
    el cargo por debajo de la dotacion minima en ningun dia del periodo."""
    usuarios = leer_usuarios()
    compañeros = [u for u in usuarios.values() if u["cargo"] == cargo]
    total_cargo = len(compañeros)

    ausentes = {usuario_solicitante}  # quien pide tambien estaria ausente
    for v in leer_vacaciones():
        if v["estado"] != "Aprobado":
            continue
        otro = usuarios.get(v["usuario"])
        if not otro or otro["cargo"] != cargo:
            continue
        v_ini = datetime.strptime(v["fecha_inicio"], "%Y-%m-%d")
        v_fin = datetime.strptime(v["fecha_fin"], "%Y-%m-%d")
        if _fechas_superpuestas(fecha_inicio, fecha_fin, v_ini, v_fin):
            ausentes.add(v["usuario"])

    disponibles_resultantes = total_cargo - len(ausentes)
    minimo_requerido = DOTACION_MINIMA.get(cargo, 1)
    cumple = disponibles_resultantes >= minimo_requerido
    return cumple, disponibles_resultantes, minimo_requerido, total_cargo


def solicitar_vacaciones(usuario, fecha_inicio_str, fecha_fin_str):
    """-> 'Condiciones cumplidas?' / 'Registrar Vacaciones' / 'Rechazar solicitud'"""
    fecha_inicio = datetime.strptime(fecha_inicio_str, "%Y-%m-%d")
    fecha_fin = datetime.strptime(fecha_fin_str, "%Y-%m-%d")
    dias_solicitados = (fecha_fin - fecha_inicio).days + 1

    if dias_solicitados <= 0:
        return False, "La fecha de fin debe ser igual o posterior a la de inicio."

    usuarios = leer_usuarios()
    user = usuarios[usuario]
    cargo = user["cargo"]
    saldo_actual = int(user["dias_disponibles"])

    # Condicion 1: saldo de dias suficiente
    if dias_solicitados > saldo_actual:
        agregar_registro_vacacion(usuario, fecha_inicio_str, fecha_fin_str,
                                   dias_solicitados, "Rechazado", "Saldo insuficiente")
        return False, (f"Solicitud RECHAZADA: pidio {dias_solicitados} dia(s) y solo "
                        f"tiene {saldo_actual} disponibles.")

    # Condicion 2: dotacion minima del cargo/sector
    cumple, restantes, minimo, total = verificar_dotacion_minima(
        cargo, usuario, fecha_inicio, fecha_fin)
    if not cumple:
        agregar_registro_vacacion(usuario, fecha_inicio_str, fecha_fin_str,
                                   dias_solicitados, "Rechazado", "Dotacion minima no cubierta")
        return False, (f"Solicitud RECHAZADA: si se aprueba quedarian solo {restantes} "
                        f"{cargo}(s) disponibles en ese periodo (minimo requerido: "
                        f"{minimo} de {total} en total).")

    # Ambas condiciones cumplidas -> Registrar Vacaciones
    agregar_registro_vacacion(usuario, fecha_inicio_str, fecha_fin_str,
                               dias_solicitados, "Aprobado", "-")
    user["dias_disponibles"] = str(saldo_actual - dias_solicitados)
    usuarios[usuario] = user
    escribir_usuarios(usuarios)
    return True, (f"Solicitud APROBADA ({dias_solicitados} dia(s)). Saldo restante: "
                   f"{user['dias_disponibles']} dia(s). Quedan {restantes} {cargo}(s) "
                   f"disponibles en ese periodo.")


# ============================================================
# GESTION DEL CHATBOX (capa intermedia: menu y opciones)
# ============================================================

def chatbox_pedir_credenciales():
    print("\n--- Ingreso al sistema ---")
    usuario = input("Usuario: ").strip()
    password = input("Password: ").strip()
    return usuario, password


def chatbox_mostrar_menu():
    print("\n========== MENU PRINCIPAL ==========")
    print("1) Consultar dias disponibles")
    print("2) Consultar fechas asignadas")
    print("3) Solicitar vacaciones")
    print("=====================================")
    return input("Seleccione una opcion (1-3): ").strip()


def chatbox_mostrar_resultado(opcion, usuario):
    print("\n----------- RESULTADO -----------")
    if opcion == "1":
        dias = consultar_saldo_dias(usuario)
        print(f"Dias disponibles: {dias}")

    elif opcion == "2":
        fechas = consultar_fechas_asignadas(usuario)
        if fechas:
            for v in fechas:
                print(f"  {v['fecha_inicio']} -> {v['fecha_fin']}  ({v['dias']} dia(s))")
        else:
            print("No tiene fechas asignadas.")

    elif opcion == "3":
        f_ini = input("Fecha de inicio (YYYY-MM-DD): ").strip()
        f_fin = input("Fecha de fin (YYYY-MM-DD): ").strip()
        try:
            ok, mensaje = solicitar_vacaciones(usuario, f_ini, f_fin)
            print(mensaje)
        except ValueError:
            print("Formato de fecha invalido. Use YYYY-MM-DD.")

    else:
        print("Opcion invalida, intente nuevamente.")
    print("----------------------------------")


# ============================================================
# GESTION DEL USUARIO (bucle principal / interaccion)
# ============================================================

def main():
    print("=" * 50)
    print("  GESTION DE VACACIONES - CLINICA ODONTOLOGICA")
    print("  (simulacion local - datos en archivos CSV)")
    print("=" * 50)

    asegurar_archivos()

    # --- Ingresar Credenciales -> Validar Credenciales (con reintento) ---
    usuario = None
    while usuario is None:
        u, p = chatbox_pedir_credenciales()
        user = validar_credenciales(u, p)
        if user:
            usuario = u
            print(f"\nBienvenido/a, {user['nombre']} ({user['cargo']})!")
        else:
            print("Credenciales invalidas. Intente nuevamente.")

    # --- Seleccionar Opcion -> Resultado -> Realizar otra consulta? ---
    while True:
        opcion = chatbox_mostrar_menu()
        chatbox_mostrar_resultado(opcion, usuario)
        otra = input("\nDesea realizar otra consulta? (s/n): ").strip().lower()
        if otra != "s":
            print("\nFin. Gracias por usar el sistema.")
            break


if __name__ == "__main__":
    main()
