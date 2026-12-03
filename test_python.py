"""
Script de pruebas de la Task Management API usando la librería requests.

Este script NO arranca la API: la prueba desde fuera, como lo haría un cliente real.

Cómo usarlo:
    1. En una terminal, arrancar la API:   python -m uvicorn api.main:app --reload
    2. En otra terminal, ejecutar:         python test_python.py

Criterio de las comprobaciones:
    - En los POST se comprueba sobre todo el código HTTP (201).
    - En los GET se comprueban el código HTTP y el contenido del body.
    - Las pruebas con datos incorrectos esperan 400 (o 401 / 404 según el caso).

Cada función test_... es independiente: crea las tareas que necesita.
"""

import sys
from datetime import date, timedelta

import requests

# Dirección de la API desplegada en local.
# Se usa 127.0.0.1 (equivale a localhost) porque en Windows "localhost" puede
# intentar primero IPv6 y hacer cada petición unos segundos más lenta.
BASE_URL = "http://127.0.0.1:8000"

# Clave para el endpoint DELETE (la misma que usa la API por defecto)
API_KEY = "pontia-dev-key"

# Tiempo máximo de espera de cada petición, en segundos
TIMEOUT = 5

# Fechas de prueba (la API trabaja con fechas sin hora: "AAAA-MM-DD")
HOY = date.today()
FECHA_FUTURA = (HOY + timedelta(days=7)).isoformat()
FECHA_PASADA = (HOY - timedelta(days=3)).isoformat()

# Contadores de resultados
passed = 0
failed = 0


# ======================================================================
# Funciones auxiliares
# ======================================================================
def check(condition: bool, description: str) -> None:
    """Registra una comprobación y muestra [OK] o [FALLO] por pantalla."""
    global passed, failed
    if condition:
        passed += 1
        print(f"  [OK]    {description}")
    else:
        failed += 1
        print(f"  [FALLO] {description}")


def crear_tarea(titulo: str, contenido: str, deadline: str) -> requests.Response:
    """Envía un POST /tasks/ con los datos indicados y devuelve la respuesta."""
    return requests.post(
        f"{BASE_URL}/tasks/",
        json={"titulo": titulo, "contenido": contenido, "deadline": deadline},
        timeout=TIMEOUT,
    )


# ======================================================================
# Tests
# ======================================================================
def test_api_disponible():
    """GET /: la API responde y devuelve su mensaje de bienvenida."""
    print("\n--- test_api_disponible ---")
    response = requests.get(f"{BASE_URL}/", timeout=TIMEOUT)
    check(response.status_code == 200, "GET / devuelve 200")
    check(response.json().get("message") == "Task Management API", "GET / devuelve el mensaje esperado")


def test_crear_tarea():
    """POST /tasks/: crear tareas (se comprueba sobre todo el código 201)."""
    print("\n--- test_crear_tarea ---")

    response = crear_tarea("Entregar práctica", "Subir el código a GitHub", FECHA_FUTURA)
    check(response.status_code == 201, "Crear una tarea válida devuelve 201")
    check(isinstance(response.json().get("id"), int), "La respuesta incluye un id numérico")

    # POST no es idempotente: dos peticiones iguales crean dos tareas distintas
    r1 = crear_tarea("Tarea repetida", "Mismo contenido", FECHA_FUTURA)
    r2 = crear_tarea("Tarea repetida", "Mismo contenido", FECHA_FUTURA)
    check(
        r1.status_code == r2.status_code == 201 and r1.json()["id"] != r2.json()["id"],
        "Dos POST iguales crean dos tareas con ids distintos",
    )


def test_obtener_tarea():
    """GET /tasks/{task_id}: obtener una tarea (se comprueban código y contenido)."""
    print("\n--- test_obtener_tarea ---")

    # Se crea una tarea con espacios repetidos para comprobar la limpieza del contenido
    task_id = crear_tarea("Revisar informe", "Leer   el informe   completo", FECHA_FUTURA).json()["id"]

    response = requests.get(f"{BASE_URL}/tasks/{task_id}", timeout=TIMEOUT)
    check(response.status_code == 200, "Obtener una tarea existente devuelve 200")
    tarea = response.json()
    check(tarea["id"] == task_id, "El id coincide")
    check(tarea["titulo"] == "Revisar informe", "El título coincide")
    check(tarea["contenido"] == "Leer el informe completo", "El contenido llega con los espacios limpiados")
    check(tarea["deadline"] == FECHA_FUTURA, "La fecha de vencimiento coincide")
    check(tarea["completada"] is False, "Una tarea nueva no está completada")
    check("fecha_creacion" in tarea, "La respuesta incluye la fecha de creación")

    # TaskManager censura las palabras malsonantes
    task_id = crear_tarea("Comentario", "Esto lo ha escrito un idiota", FECHA_FUTURA).json()["id"]
    response = requests.get(f"{BASE_URL}/tasks/{task_id}", timeout=TIMEOUT)
    check(response.json()["contenido"] == "Esto lo ha escrito un ******", "La palabra malsonante aparece censurada")

    # Casos de error
    response = requests.get(f"{BASE_URL}/tasks/999999", timeout=TIMEOUT)
    check(response.status_code == 404, "Pedir una tarea que no existe devuelve 404")
    check("999999" in response.json().get("detail", ""), "El mensaje del 404 indica el id buscado")

    response = requests.get(f"{BASE_URL}/tasks/abc", timeout=TIMEOUT)
    check(response.status_code == 400, "Pedir una tarea con id no numérico devuelve 400")


def test_marcar_completada():
    """PUT /tasks/{task_id}/completar: marcar una tarea como completada."""
    print("\n--- test_marcar_completada ---")

    task_id = crear_tarea("Llamar al cliente", "Confirmar la reunión", FECHA_FUTURA).json()["id"]

    response = requests.put(f"{BASE_URL}/tasks/{task_id}/completar", timeout=TIMEOUT)
    check(response.status_code == 200, "Marcar como completada devuelve 200")
    check(response.json()["completada"] is True, "La tarea queda como completada")

    # PUT es idempotente: repetir la petición da el mismo resultado
    response = requests.put(f"{BASE_URL}/tasks/{task_id}/completar", timeout=TIMEOUT)
    check(response.status_code == 200, "Repetir la petición también devuelve 200 (idempotente)")
    check(response.json()["completada"] is True, "La tarea sigue completada")

    # El cambio se ha guardado en la base de datos
    response = requests.get(f"{BASE_URL}/tasks/{task_id}", timeout=TIMEOUT)
    check(response.json()["completada"] is True, "Al volver a consultarla sigue completada (persistencia)")

    response = requests.put(f"{BASE_URL}/tasks/999999/completar", timeout=TIMEOUT)
    check(response.status_code == 404, "Completar una tarea que no existe devuelve 404")


def test_obtener_tareas_caducadas():
    """GET /tasks/caducadas: listar las tareas con deadline anterior a hoy."""
    print("\n--- test_obtener_tareas_caducadas ---")

    id_pasada = crear_tarea("Pagar matrícula", "Se pasó el plazo", FECHA_PASADA).json()["id"]
    id_hoy = crear_tarea("Enviar correo", "Vence hoy", HOY.isoformat()).json()["id"]
    id_futura = crear_tarea("Preparar examen", "Todavía hay tiempo", FECHA_FUTURA).json()["id"]

    response = requests.get(f"{BASE_URL}/tasks/caducadas", timeout=TIMEOUT)
    check(response.status_code == 200, "Listar tareas caducadas devuelve 200")
    caducadas = response.json()
    check(isinstance(caducadas, list), "La respuesta es una lista")

    ids = [t["id"] for t in caducadas]
    check(id_pasada in ids, "La tarea con fecha pasada aparece en la lista")
    check(id_hoy not in ids, "La tarea que vence hoy NO aparece (aún no ha caducado)")
    check(id_futura not in ids, "La tarea con fecha futura NO aparece")
    check(
        all(date.fromisoformat(t["deadline"]) < HOY for t in caducadas),
        "Todas las tareas devueltas tienen la fecha anterior a hoy",
    )


def test_datos_incorrectos():
    """POST /tasks/ con datos incorrectos: se espera 400."""
    print("\n--- test_datos_incorrectos ---")

    datos_incorrectos = {
        "Título vacío": {"titulo": "", "contenido": "x", "deadline": FECHA_FUTURA},
        "Título solo con espacios": {"titulo": "   ", "contenido": "x", "deadline": FECHA_FUTURA},
        "Falta el contenido": {"titulo": "Sin contenido", "deadline": FECHA_FUTURA},
        "Contenido vacío": {"titulo": "Contenido vacío", "contenido": "", "deadline": FECHA_FUTURA},
        "Falta la fecha de vencimiento": {"titulo": "Sin fecha", "contenido": "x"},
        "Fecha con texto": {"titulo": "Fecha rara", "contenido": "x", "deadline": "mañana"},
        "Fecha con formato DD/MM/AAAA": {"titulo": "Fecha rara", "contenido": "x", "deadline": "31/12/2026"},
        "Fecha anterior al año 2000": {"titulo": "Muy antigua", "contenido": "x", "deadline": "1990-01-01"},
        "Fecha a más de 10 años vista": {"titulo": "Muy lejana", "contenido": "x", "deadline": "2050-01-01"},
    }

    for descripcion, payload in datos_incorrectos.items():
        response = requests.post(f"{BASE_URL}/tasks/", json=payload, timeout=TIMEOUT)
        check(
            response.status_code == 400 and "detail" in response.json(),
            f"{descripcion} -> 400 con mensaje de error",
        )

    # Un body que ni siquiera es JSON también se rechaza con 400
    response = requests.post(
        f"{BASE_URL}/tasks/",
        data="esto no es JSON",
        headers={"Content-Type": "application/json"},
        timeout=TIMEOUT,
    )
    check(response.status_code == 400, "Un body que no es JSON -> 400")


def test_eliminar_tarea():
    """DELETE /tasks/{task_id}: borrar una tarea (requiere la cabecera X-API-Key)."""
    print("\n--- test_eliminar_tarea ---")

    task_id = crear_tarea("Tarea para borrar", "Se eliminará", FECHA_FUTURA).json()["id"]

    response = requests.delete(f"{BASE_URL}/tasks/{task_id}", timeout=TIMEOUT)
    check(response.status_code == 401, "Borrar sin API key devuelve 401")

    response = requests.delete(
        f"{BASE_URL}/tasks/{task_id}", headers={"X-API-Key": "clave-falsa"}, timeout=TIMEOUT
    )
    check(response.status_code == 401, "Borrar con una API key incorrecta devuelve 401")

    response = requests.delete(
        f"{BASE_URL}/tasks/{task_id}", headers={"X-API-Key": API_KEY}, timeout=TIMEOUT
    )
    check(response.status_code == 204, "Borrar con la API key correcta devuelve 204")
    check(response.content == b"", "La respuesta 204 no tiene body")

    response = requests.get(f"{BASE_URL}/tasks/{task_id}", timeout=TIMEOUT)
    check(response.status_code == 404, "La tarea borrada ya no existe (404)")

    response = requests.delete(
        f"{BASE_URL}/tasks/{task_id}", headers={"X-API-Key": API_KEY}, timeout=TIMEOUT
    )
    check(response.status_code == 404, "Borrar otra vez la misma tarea devuelve 404")


# ======================================================================
# Ejecución
# ======================================================================
if __name__ == "__main__":
    print("Ejecutando tests...")

    # Antes de nada, comprobar que la API está arrancada
    try:
        requests.get(f"{BASE_URL}/", timeout=TIMEOUT)
    except requests.ConnectionError:
        print(f"No se puede conectar con {BASE_URL}. Arranca antes la API con:")
        print("    python -m uvicorn api.main:app --reload")
        sys.exit(1)

    test_api_disponible()
    test_crear_tarea()
    test_obtener_tarea()
    test_marcar_completada()
    test_obtener_tareas_caducadas()
    test_datos_incorrectos()
    test_eliminar_tarea()

    print("\n" + "=" * 60)
    print(f"Resultado: {passed} correctas, {failed} fallidas")
    print("=" * 60)
    print("Tests completados")

    # Código de salida 0 si todo pasa, 1 si algo falla
    sys.exit(0 if failed == 0 else 1)