"""
Script de pruebas de la API de gestión de tareas usando la librería requests.

Este script NO arranca la API: la prueba desde fuera, como lo haría un cliente real.

Cómo usarlo:
    1. En una terminal, arrancar la API:   python -m uvicorn api.main:app --reload
    2. En otra terminal, ejecutar:         python test_python.py

Criterio de las comprobaciones:
    - En los POST se comprueba sobre todo el código HTTP (201).
    - En los GET se comprueban el código HTTP y el contenido del body.
    - Las pruebas con datos incorrectos esperan 400 o 404.
"""

import sys
from datetime import datetime, timedelta

import requests

# Dirección de la API desplegada en local
BASE_URL = "http://127.0.0.1:8000"
# Clave para el endpoint DELETE (la misma que usa la API por defecto)
API_KEY = "pontia-dev-key"

# Contadores de resultados
passed = 0
failed = 0


def check(condition: bool, description: str) -> None:
    """Registra una comprobación y muestra [OK] o [FALLO] por pantalla."""
    global passed, failed
    if condition:
        passed += 1
        print(f"  [OK]    {description}")
    else:
        failed += 1
        print(f"  [FALLO] {description}")


# Fechas de prueba: una futura (dentro de 7 días) y una pasada (hace 3 días)
FUTURE = (datetime.now() + timedelta(days=7)).replace(microsecond=0).isoformat()
PAST = (datetime.now() - timedelta(days=3)).replace(microsecond=0).isoformat()


# ======================================================================
# 0. Comprobar que la API está arrancada
# ======================================================================
print("\n--- 0. La API está disponible ---")
try:
    response = requests.get(f"{BASE_URL}/", timeout=5)
except requests.ConnectionError:
    print(f"No se puede conectar con {BASE_URL}. Arranca antes la API con:")
    print("    python -m uvicorn api.main:app --reload")
    sys.exit(1)

check(response.status_code == 200, "GET / devuelve 200")
check(response.json()["status"] == "ok", "GET / devuelve status = ok")


# ======================================================================
# 1. POST /notes: crear notas (se comprueba sobre todo el código 201)
# ======================================================================
print("\n--- 1. POST /notes (crear notas) ---")

# Nota con fecha futura: no está caducada
response = requests.post(
    f"{BASE_URL}/notes",
    json={"title": "Entregar práctica", "content": "Subir el   código a GitHub", "deadline": FUTURE},
    timeout=5,
)
check(response.status_code == 201, "Crear nota con fecha futura devuelve 201")
future_id = response.json()["id"]

# Nota con fecha pasada: estará caducada
response = requests.post(
    f"{BASE_URL}/notes",
    json={"title": "Pagar matrícula", "content": "Se pasó el plazo", "deadline": PAST},
    timeout=5,
)
check(response.status_code == 201, "Crear nota con fecha pasada devuelve 201")
expired_id = response.json()["id"]

# Nota con una palabra malsonante: NoteManager debe censurarla
response = requests.post(
    f"{BASE_URL}/notes",
    json={"title": "Revisar comentario", "content": "Esto lo ha escrito un idiota", "deadline": FUTURE},
    timeout=5,
)
check(response.status_code == 201, "Crear nota con palabra malsonante devuelve 201")
profanity_id = response.json()["id"]


# ======================================================================
# 2. POST /notes con datos incorrectos: se espera 400
# ======================================================================
print("\n--- 2. POST /notes con datos incorrectos (se espera 400) ---")

wrong_payloads = {
    "Título vacío": {"title": "", "deadline": FUTURE},
    "Falta la fecha de vencimiento": {"title": "Sin fecha"},
    "Fecha con formato incorrecto": {"title": "Fecha rara", "deadline": "mañana"},
    "Fecha anterior al año 2000": {"title": "Muy antigua", "deadline": "1990-01-01T00:00:00"},
    "Campo que no existe": {"title": "Extra", "deadline": FUTURE, "color": "rojo"},
}

for description, payload in wrong_payloads.items():
    response = requests.post(f"{BASE_URL}/notes", json=payload, timeout=5)
    check(response.status_code == 400, f"{description} -> 400")


# ======================================================================
# 3. GET /notes/{id}: obtener una nota (se comprueban código y contenido)
# ======================================================================
print("\n--- 3. GET /notes/{id} ---")

response = requests.get(f"{BASE_URL}/notes/{future_id}", timeout=5)
check(response.status_code == 200, "Obtener la nota creada devuelve 200")
note = response.json()
check(note["id"] == future_id, "El id coincide")
check(note["title"] == "Entregar práctica", "El título coincide")
check(note["content"] == "Subir el código a GitHub", "El contenido llega con los espacios limpiados")
check(note["completed"] is False, "Una nota nueva no está completada")

response = requests.get(f"{BASE_URL}/notes/{profanity_id}", timeout=5)
check(response.json()["content"] == "Esto lo ha escrito un ******", "La palabra malsonante aparece censurada")

response = requests.get(f"{BASE_URL}/notes/999999", timeout=5)
check(response.status_code == 404, "Pedir una nota que no existe devuelve 404")

response = requests.get(f"{BASE_URL}/notes/abc", timeout=5)
check(response.status_code == 400, "Pedir una nota con id no numérico devuelve 400")


# ======================================================================
# 4. GET /notes/expired: listar las notas caducadas
# ======================================================================
print("\n--- 4. GET /notes/expired ---")

response = requests.get(f"{BASE_URL}/notes/expired", timeout=5)
check(response.status_code == 200, "Listar caducadas devuelve 200")
expired_ids = [n["id"] for n in response.json()]
check(expired_id in expired_ids, "La nota con fecha pasada aparece en la lista")
check(future_id not in expired_ids, "La nota con fecha futura NO aparece en la lista")


# ======================================================================
# 5. PUT /notes/{id}/complete: marcar como completada
# ======================================================================
print("\n--- 5. PUT /notes/{id}/complete ---")

response = requests.put(f"{BASE_URL}/notes/{future_id}/complete", timeout=5)
check(response.status_code == 200, "Completar la nota devuelve 200")
check(response.json()["completed"] is True, "La nota queda como completada")

# PUT es idempotente: repetir la petición da el mismo resultado
response = requests.put(f"{BASE_URL}/notes/{future_id}/complete", timeout=5)
check(response.status_code == 200, "Repetir la petición también devuelve 200 (idempotente)")

# El cambio se ha guardado en la base de datos
response = requests.get(f"{BASE_URL}/notes/{future_id}", timeout=5)
check(response.json()["completed"] is True, "Al volver a consultarla sigue completada (persistencia)")

response = requests.put(f"{BASE_URL}/notes/999999/complete", timeout=5)
check(response.status_code == 404, "Completar una nota que no existe devuelve 404")
# ======================================================================
# 6. DELETE /notes/{id}: borrar (requiere la cabecera X-API-Key)
# ======================================================================
print("\n--- 6. DELETE /notes/{id} (autenticación) ---")

response = requests.delete(f"{BASE_URL}/notes/{profanity_id}", timeout=5)
check(response.status_code == 401, "Borrar sin API key devuelve 401")

response = requests.delete(
    f"{BASE_URL}/notes/{profanity_id}", headers={"X-API-Key": "clave-falsa"}, timeout=5
)
check(response.status_code == 401, "Borrar con una API key incorrecta devuelve 401")

response = requests.delete(
    f"{BASE_URL}/notes/{profanity_id}", headers={"X-API-Key": API_KEY}, timeout=5
)
check(response.status_code == 204, "Borrar con la API key correcta devuelve 204")

response = requests.get(f"{BASE_URL}/notes/{profanity_id}", timeout=5)
check(response.status_code == 404, "La nota borrada ya no existe (404)")

response = requests.delete(
    f"{BASE_URL}/notes/{profanity_id}", headers={"X-API-Key": API_KEY}, timeout=5
)
check(response.status_code == 404, "Borrar otra vez la misma nota devuelve 404")

# ======================================================================
# Resumen
# ======================================================================
print("\n" + "=" * 60)
print(f"Resultado: {passed} correctas, {failed} fallidas")
print("=" * 60)

# Código de salida 0 si todo pasa, 1 si algo falla
sys.exit(0 if failed == 0 else 1)