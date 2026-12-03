# Task Management API — FastAPI + SQLite

Actividad final del Módulo 2 · Programación avanzada · Máster en IA, Cloud Computing y DevOps (PontIA)

**Autora:** Alejandra Quintero Ferro

API REST para gestionar una lista de tareas: crear, consultar, marcar como completadas, listar las caducadas y borrar. Desarrollada a partir de la plantilla de la actividad, con persistencia en **SQLite** (SQLAlchemy), validación con **Pydantic** y lógica de negocio con **programación orientada a objetos**.

## Estructura del proyecto

```
.
├── api/
│   ├── __init__.py
│   ├── main.py          # aplicación FastAPI, endpoints y manejo de errores
│   ├── database.py      # conexión a SQLite
│   ├── models.py        # tabla de tareas (SQLAlchemy)
│   ├── schemas.py       # modelos Pydantic de la plantilla (TaskCreate, TaskUpdate, TaskResponse)
│   ├── services.py      # TaskManager: lógica de negocio
│   ├── filters.py       # filtros de contenido (clase abstracta y clases hijas)
│   └── exceptions.py    # errores propios de la aplicación
├── Capturas/            # capturas del desarrollo y de la API funcionando
├── test_python.py       # pruebas de la API con requests
├── requirements.txt
└── README.md
```

## Cómo ejecutarlo

Requiere Python 3.10 o superior.

```bash
python -m venv .venv
.venv\Scripts\activate          # en Mac/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt

python -m uvicorn api.main:app --reload
```

- API: http://127.0.0.1:8000
- Documentación interactiva (Swagger): http://127.0.0.1:8000/docs

La base de datos `tasks.db` se crea automáticamente al arrancar.

Para ejecutar las pruebas, con la API arrancada y en otra terminal:

```bash
python test_python.py
```

## Endpoints

| Verbo | Ruta | Descripción | Éxito | Errores |
|---|---|---|---|---|
| GET | `/` | Comprueba que la API está funcionando | 200 | — |
| POST | `/tasks/` | Crea una tarea nueva | 201 | 400 |
| GET | `/tasks/caducadas` | Lista las tareas caducadas (deadline anterior a hoy) | 200 | — |
| GET | `/tasks/{task_id}` | Devuelve una tarea por su id | 200 | 400, 404 |
| PUT | `/tasks/{task_id}/completar` | Marca una tarea como completada | 200 | 400, 404 |
| DELETE | `/tasks/{task_id}` | Borra una tarea (requiere cabecera `X-API-Key`) | 204 | 400, 401, 404 |

`/tasks/caducadas` se declara antes que `/tasks/{task_id}` para que FastAPI no interprete "caducadas" como un id.

Ejemplo de body para crear una tarea:

```json
{
  "titulo": "Entregar práctica",
  "contenido": "Subir el código a GitHub",
  "deadline": "2026-12-20"
}
```

Ejemplo de respuesta:

```json
{
  "id": 1,
  "titulo": "Entregar práctica",
  "contenido": "Subir el código a GitHub",
  "deadline": "2026-12-20",
  "completada": false,
  "fecha_creacion": "2026-12-03T22:30:00"
}
```

### Justificación de los verbos HTTP

- **POST** para crear: genera un recurso nuevo y no es idempotente (dos peticiones iguales crean dos tareas). Responde **201 Created**.
- **GET** para consultar: solo lee datos, no modifica nada.
- **PUT** para completar: fija el estado de la tarea a "completada". Es **idempotente**: repetir la petición deja la tarea igual y vuelve a responder 200.
- **DELETE** para borrar: elimina el recurso y responde **204 No Content**. Es la única operación destructiva, por eso es la que exige autenticación.

### Códigos de error

| Código | Cuándo |
|---|---|
| 400 | Datos incorrectos: título o contenido vacíos, campos que faltan, fecha con formato inválido, fecha anterior al año 2000 o a más de 10 años vista, body que no es JSON, id no numérico. FastAPI devuelve 422 por defecto; se ha cambiado a 400 con un manejador propio, como indica la plantilla. |
| 401 | Se intenta borrar sin la cabecera `X-API-Key` o con una clave incorrecta. |
| 404 | La tarea no existe. |

## Programación orientada a objetos

| Principio | Dónde se aplica |
|---|---|
| **Abstracción** | `ContentFilter` es una clase abstracta (`ABC`) que define el método `apply()` sin implementarlo. |
| **Herencia** | `WhitespaceFilter` y `ProfanityFilter` heredan de `ContentFilter`. Las excepciones `TaskNotFoundError` e `InvalidDeadlineError` heredan de `TaskError`. La tabla `TaskModel` hereda de `Base`. |
| **Polimorfismo** | `TaskManager` aplica todos los filtros llamando a `apply()` sin saber de qué tipo es cada uno. |
| **Encapsulamiento** | `TaskManager` guarda la sesión de base de datos y los filtros en atributos privados (`_db`, `_filters`), y sus métodos internos (`_clean_text`, `_validate_deadline`) no se usan desde fuera. `ProfanityFilter` permite leer su lista de palabras, pero no modificarla. |
| **Composición** | `TaskManager` contiene una lista de filtros y una sesión de base de datos y los usa para hacer su trabajo. |
| **Separación de responsabilidades** | Los endpoints no acceden a la base de datos, sino que delegan en `TaskManager`. `TaskManager` lanza errores propios sin saber nada de HTTP, y es `main.py` quien los traduce a códigos 400 y 404. |

### Lógica de negocio de `TaskManager`

- **Limpieza del contenido:** elimina los espacios repetidos y sustituye las palabras malsonantes por asteriscos.
- **Comprobaciones de fecha:** rechaza fechas anteriores al año 2000 o a más de 10 años vista. Se permiten fechas pasadas, para poder registrar tareas ya vencidas.
- **Caducidad:** una tarea está caducada si su fecha de vencimiento es anterior a hoy. Una tarea que vence hoy todavía no está caducada.
- **Completar:** es idempotente. Si la tarea ya estaba completada, no se modifica.

## Funcionalidades adicionales

- **Autenticación por API key** para el borrado: cabecera `X-API-Key`, comparada de forma segura con `secrets.compare_digest`. La clave se lee de la variable de entorno `TASKS_API_KEY` (por defecto `pontia-dev-key`).
- **Endpoint DELETE** adicional a los mínimos pedidos.
- **Control de errores centralizado** con manejadores propios para 400 y 404.

## Pruebas

`test_python.py` sigue la estructura de la plantilla (`test_crear_tarea`, `test_obtener_tarea`, `test_marcar_completada`, `test_obtener_tareas_caducadas`, `test_datos_incorrectos`) y añade `test_api_disponible` y `test_eliminar_tarea`. En total hace **44 comprobaciones** con `requests` contra la API en localhost:

- En los POST se comprueba principalmente el código de respuesta (201).
- En los GET se comprueban el código y el contenido del body.
- `test_datos_incorrectos` envía 10 casos de datos incorrectos y verifica que la API responde 400.

![Resultado de las pruebas](Capturas/23-test-python-final.png)

## Capturas

### Funcionamiento de la API

| Prueba | Captura |
|---|---|
| Servidor arrancado en localhost | ![](Capturas/02-servidor-arrancado.png) |
| `GET /` | ![](Capturas/03-primer-endpoint.png) |
| Documentación Swagger | ![](Capturas/04-swagger.png) |
| `POST /tasks/` → 201 | ![](Capturas/12-post-201.png) |
| `GET /tasks/{task_id}` → 200 | ![](Capturas/13-get-nota.png) |
| `PUT /tasks/{task_id}/completar` → 200 | ![](Capturas/14-put-complete.png) |
| `GET /tasks/caducadas` → 200 | ![](Capturas/15-get-expired.png) |
| Tarea inexistente → 404 | ![](Capturas/16-error-404.png) |
| Título vacío → 400 | ![](Capturas/17-error-400-validacion.png) |
| Fecha con formato incorrecto → 400 | ![](Capturas/18-error-400-formato.png) |
| Fecha anterior al año 2000 → 400 | ![](Capturas/19-error-400-fecha.png) |
| `DELETE` sin API key → 401 | ![](Capturas/21-delete-401.png) |
| `DELETE` con API key → 204 | ![](Capturas/22-delete-204.png) |
| Script de pruebas (inicio) | ![](Capturas/20-test-python.png) |
| Script de pruebas (final): 44 correctas | ![](Capturas/23-test-python-final.png) |

### Proceso de desarrollo

| Paso | Captura |
|---|---|
| Entorno: Python, entorno virtual y librerías | ![](Capturas/00-preparacion-python.png) |
| `.gitignore` | ![](Capturas/01-gitignore.png) |
| `database.py`: conexión a SQLite | ![](Capturas/05-database-py.png) |
| `models.py`: tabla de tareas | ![](Capturas/06-models-py.png) |
| `schemas.py`: modelos Pydantic | ![](Capturas/07-schemas-py.png) |
| `exceptions.py`: errores propios | ![](Capturas/08-exceptions-py.png) |
| `filters.py`: clase abstracta y filtros | ![](Capturas/09-filters-py.png) |
| `services.py`: `TaskManager` | ![](Capturas/10-services-py.png) |
| `main.py`: endpoints y manejo de errores | ![](Capturas/11-main-py.png) |