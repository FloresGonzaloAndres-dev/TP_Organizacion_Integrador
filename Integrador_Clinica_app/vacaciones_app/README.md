# Gestion de Vacaciones - Clinica Odontologica (simulacion local)

Simula en una sola consola los 3 diagramas: Gestion del Usuario, Gestion del
ChatBox y Sistema de Gestion. No usa servidor ni base de datos: todo se lee y
escribe en los archivos CSV de la carpeta `data/` (que simulan el Excel del
diagrama 3).

## Como correrlo
Requiere solo Python 3 (sin librerias externas).

```
python main.py
```

## Usuarios de prueba (usuario / password)
| usuario     | password | nombre           | cargo         | dias disponibles |
|-------------|----------|------------------|---------------|-------------------|
| jperez      | 1234     | Juan Perez       | Dentista      | 15 |
| lrodriguez  | 1234     | Laura Rodriguez  | Dentista      | 18 |
| ctorres     | 1234     | Carlos Torres    | Dentista      | 4  |
| agomez      | 1234     | Ana Gomez        | Radiologo     | 20 |
| fdiaz       | 1234     | Fernando Diaz    | Radiologo     | 14 |
| ncruz       | 1234     | Nicolas Cruz     | Radiologo     | 10 |
| mlopez      | 1234     | Maria Lopez      | Recepcionista | 10 |
| svega       | 1234     | Sofia Vega       | Recepcionista | 16 |

`agomez` ya tiene vacaciones aprobadas del 2026-07-01 al 2026-07-10, util para
probar la regla de dotacion minima (hay 3 radiologos en total).

## Regla de negocio implementada
En `main.py`, el diccionario `DOTACION_MINIMA` define cuantos empleados de
cada cargo deben quedar disponibles (sin vacaciones) en cualquier dia del
periodo solicitado:

```python
DOTACION_MINIMA = {
    "Dentista": 2,
    "Radiologo": 2,
    "Recepcionista": 1,
}
```

Al solicitar vacaciones (opcion 3 del menu) se valida, en este orden:
1. Que el empleado tenga saldo de dias suficiente.
2. Que, de aprobarse, no se rompa la dotacion minima de su cargo durante
   esas fechas (considerando otras vacaciones ya aprobadas que se solapen).

Si alguna condicion falla, la solicitud queda registrada como "Rechazado"
en `data/vacaciones.csv" junto con el motivo. Si ambas se cumplen, se
registra como "Aprobado" y se descuenta el saldo del empleado.

## Casos sugeridos para probar
- Login: probar una password incorrecta y luego la correcta (reintento, como
  en el diagrama 3).
- Iniciar sesion como `fdiaz` y solicitar vacaciones del 2026-07-05 al
  2026-07-08 -> se RECHAZA por dotacion minima (quedaria solo 1 radiologo,
  porque `agomez` ya esta de vacaciones esas fechas).
- El mismo `fdiaz` solicitando 2026-09-01 a 2026-09-03 -> se APRUEBA.
- Iniciar sesion como `ctorres` (solo 4 dias disponibles) y pedir 10 dias ->
  se RECHAZA por saldo insuficiente.

## Ajustar los datos
Los CSV se pueden editar directamente (con Excel, Sheets o un editor de
texto) para agregar empleados, cambiar cargos, dias disponibles o las
dotaciones minimas en el codigo. Si se borran los CSV, el programa los
vuelve a crear con datos de ejemplo basicos al ejecutarse.
