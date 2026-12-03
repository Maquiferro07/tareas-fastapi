# API de gestión de tareas — FastAPI + SQLite

Actividad final del Módulo 2 · Programación avanzada · Máster en IA, Cloud Computing y DevOps (PontIA)

**Autora:** Alejandra Quintero Ferro

API REST para gestionar una lista de tareas (notas): crear, consultar, marcar como completadas, listar las caducadas y borrar. Persistencia en **SQLite** con SQLAlchemy, validación con **Pydantic** y lógica de negocio con **programación orientada a objetos**.

## Estructura del proyecto

```
.
├── api/
│   ├── __init__.py
│   ├── main.py          # aplicación FastAPI, endpoints y manejo de errores
│   ├── database.py      # conexión a SQLite
│   ├── models.py        # tabla de notas (SQLAlchemy)
│   ├── schemas.py       # modelos Pydantic de entrada y salida
│   ├── services.py      # NoteManager: lógica de negocio
│   ├── filters.py       # filtros de contenido (clase abstracta y clases hijas)
│   └── exceptions.py    # errores propios de la aplicación
├── capturas/            # capturas del desarrollo y de la API funcionando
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

La base de datos `notes.db` se crea automáticamente al arrancar.

Para ejecutar las pruebas, con la API arrancada y en otra terminal:

```bash
python test_python.py
```

## Endpoints

| Verbo | Ruta | Descripción | Éxito | Errores |
|---|---|---|---|---|
| GET | `/` | Comprueba que la API está funcionando | 200 | — |
| POST | `/notes` | Crea una nota nueva | 201 | 400 |
| GET | `/notes/{note_id}` | Devuelve una nota por su id | 200 | 400, 404 |
| GET | `/notes/expired` | Lista las notas caducadas (deadline anterior a ahora) | 200 | — |
| PUT | `/notes/{note_id}/complete` | Marca una nota como completada | 200 | 400, 404 |
| DELETE | `/notes/{note_id}` | Borra una nota (requiere cabecera `X-API-Key`) | 204 | 400, 401, 404 |

Ejemplo de body para crear una nota:

```json
{
  "title": "Entregar práctica",
  "content": "Subir el código a GitHub",
  "deadline": "2026-12-20T23:59:00"
}
```

### Justificación de los verbos HTTP

- **POST** para crear: genera un recurso nuevo y no es idempotente (dos peticiones iguales crean dos notas). Responde **201 Created**.
- **GET** para consultar: solo lee datos, no modifica nada.
- **PUT** para completar: fija el estado de la nota a "completada". Es **idempotente**: repetir la petición deja la nota igual y vuelve a responder 200.
- **DELETE** para borrar: elimina el recurso y responde **204 No Content**. Es la única operación destructiva, por eso es la que exige autenticación.

### Códigos de error

| Código | Cuándo |
|---|---|
| 400 | Datos incorrectos: título vacío, fecha con formato inválido, fecha anterior al año 2000 o a más de 10 años vista, campos desconocidos, id no numérico. FastAPI devuelve 422 por defecto; se ha cambiado a 400 con un manejador propio. |
| 401 | Se intenta borrar sin la cabecera `X-API-Key` o con una clave incorrecta. |
| 404 | La nota no existe. |

## Programación orientada a objetos

| Principio | Dónde se aplica |
|---|---|
| **Abstracción** | `ContentFilter` es una clase abstracta (`ABC`) que define el método `apply()` sin implementarlo. |
| **Herencia** | `WhitespaceFilter` y `ProfanityFilter` heredan de `ContentFilter`. Las excepciones `NoteNotFoundError` e `InvalidDeadlineError` heredan de `NoteError`. La tabla `NoteModel` hereda de `Base`. |
| **Polimorfismo** | `NoteManager` aplica todos los filtros llamando a `apply()` sin saber de qué tipo es cada uno. |
| **Encapsulamiento** | `NoteManager` guarda la sesión de base de datos y los filtros en atributos privados (`_db`, `_filters`), y sus métodos internos (`_clean_text`, `_validate_deadline`) no se usan desde fuera. `ProfanityFilter` permite leer su lista de palabras, pero no modificarla. |
| **Composición** | `NoteManager` contiene una lista de filtros y una sesión de base de datos y los usa para hacer su trabajo. |
| **Separación de responsabilidades** | Los endpoints no acceden a la base de datos, sino que delegan en `NoteManager`. `NoteManager` lanza errores propios sin saber nada de HTTP, y es `main.py` quien los traduce a códigos 400 y 404. |

### Lógica de negocio de `NoteManager`

- **Limpieza del contenido:** elimina los espacios repetidos y sustituye las palabras malsonantes por asteriscos.
- **Comprobaciones de fecha:** rechaza fechas anteriores al año 2000 o a más de 10 años vista. Se permiten fechas pasadas, para poder registrar tareas ya vencidas.
- **Caducidad:** una nota está caducada si su fecha de vencimiento es anterior al momento actual.
- **Completar:** es idempotente. Si la nota ya estaba completada, no se modifica.

## Funcionalidades adicionales

- **Autenticación por API key** para el borrado: cabecera `X-API-Key`, comparada de forma segura con `secrets.compare_digest`. La clave se lee de la variable de entorno `NOTES_API_KEY` (por defecto `pontia-dev-key`).
- **Control de errores centralizado** con manejadores propios para 400 y 404.
- Validación estricta: los campos desconocidos en el body se rechazan.

## Pruebas

`test_python.py` hace 31 comprobaciones con `requests` contra la API en localhost: creación de notas, consulta, notas caducadas, marcar como completada, borrado con autenticación y casos de error (400, 401 y 404).

![Resultado de las pruebas](capturas/23-test-python-final.png)

## Capturas

### Funcionamiento de la API

| Prueba | Captura |
|---|---|
| Servidor arrancado en localhost | ![](capturas/02-servidor-arrancado.png) |
| Primer endpoint (`GET /`) | ![](capturas/03-primer-endpoint.png) |
| Documentación Swagger | ![](capturas/04-swagger.png) |
| `POST /notes` → 201 | ![](capturas/12-post-201.png) |
| `GET /notes/{id}` → 200 | ![](capturas/13-get-nota.png) |
| `PUT /notes/{id}/complete` → 200 | ![](capturas/14-put-complete.png) |
| `GET /notes/expired` → 200 | ![](capturas/15-get-expired.png) |
| Nota inexistente → 404 | ![](capturas/16-error-404.png) |
| Título vacío → 400 | ![](capturas/17-error-400-validacion.png) |
| Fecha con formato incorrecto → 400 | ![](capturas/18-error-400-formato.png) |
| Fecha anterior al año 2000 → 400 | ![](capturas/19-error-400-fecha.png) |
| `DELETE` sin API key → 401 | ![](capturas/21-delete-401.png) |
| `DELETE` con API key → 204 | ![](capturas/22-delete-204.png) |
| Script de pruebas (antes del DELETE) | ![](capturas/20-test-python.png) |
| Script de pruebas final: 31 correctas | ![](capturas/23-test-python-final.png) |

### Proceso de desarrollo

| Paso | Captura |
|---|---|
| Entorno: Python, entorno virtual y librerías | ![](capturas/00-preparacion-python.png) |
| `.gitignore` | ![](capturas/01-gitignore.png) |
| `database.py`: conexión a SQLite | ![](capturas/05-database-py.png) |
| `models.py`: tabla de notas | ![](capturas/06-models-py.png) |
| `schemas.py`: modelos Pydantic | ![](capturas/07-schemas-py.png) |
| `exceptions.py`: errores propios | ![](capturas/08-exceptions-py.png) |
| `filters.py`: clase abstracta y filtros | ![](capturas/09-filters-py.png) |
| `services.py`: `NoteManager` | ![](capturas/10-services-py.png) |
| `main.py`: endpoints y manejo de errores | ![](capturas/11-main-py.png) |