import os
import secrets
from typing import List

from fastapi import Depends, FastAPI, HTTPException, Request, Response, Security, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .exceptions import InvalidDeadlineError, TaskNotFoundError
from .models import TaskModel  # noqa: F401  (necesario para que se cree la tabla)
from .schemas import TaskCreate, TaskResponse
from .services import TaskManager

# Crea las tablas en SQLite si todavía no existen
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Task Management API", version="1.0.0")


# ----------------------------------------------------------------------
# Manejadores de errores: traducen cada error de la aplicación a su código HTTP
# ----------------------------------------------------------------------
@app.exception_handler(TaskNotFoundError)
async def handle_not_found(request: Request, exc: TaskNotFoundError):
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})


@app.exception_handler(InvalidDeadlineError)
async def handle_invalid_deadline(request: Request, exc: InvalidDeadlineError):
    return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content={"detail": str(exc)})


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError):
    """FastAPI responde 422 por defecto; el enunciado pide 400 para datos incorrectos."""
    errors = [
        {"field": ".".join(str(part) for part in error["loc"]), "message": error["msg"]}
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": "Datos de entrada no válidos", "errors": errors},
    )


# ----------------------------------------------------------------------
# Dependencia: FastAPI crea un TaskManager para cada petición
# ----------------------------------------------------------------------
def get_task_manager(db: Session = Depends(get_db)) -> TaskManager:
    return TaskManager(db)


# ----------------------------------------------------------------------
# Autenticación por API key (solo para borrar)
# ----------------------------------------------------------------------
# La clave se lee de una variable de entorno; si no existe, se usa la de desarrollo
API_KEY = os.getenv("TASKS_API_KEY", "pontia-dev-key")
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(api_key: str | None = Security(api_key_header)) -> None:
    """Comprueba que la petición trae la clave correcta en la cabecera X-API-Key."""
    # compare_digest compara en tiempo constante (evita ataques por tiempo de respuesta)
    if api_key is None or not secrets.compare_digest(api_key, API_KEY):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key ausente o incorrecta (cabecera X-API-Key)",
        )


# ----------------------------------------------------------------------
# Endpoints
# ----------------------------------------------------------------------
@app.get("/")
def root():
    return {"message": "Task Management API"}


@app.post("/tasks/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def crear_tarea(task: TaskCreate, manager: TaskManager = Depends(get_task_manager)):
    """POST: crea una tarea nueva. Devuelve 201 Created."""
    return manager.create_task(task.titulo, task.contenido, task.deadline)


# /tasks/caducadas tiene que declararse antes que /tasks/{task_id};
# si no, FastAPI intentaría interpretar "caducadas" como un id
@app.get("/tasks/caducadas", response_model=List[TaskResponse])
def obtener_tareas_caducadas(manager: TaskManager = Depends(get_task_manager)):
    """GET: lista las tareas cuya fecha de vencimiento es anterior a hoy."""
    return manager.get_expired_tasks()


@app.get("/tasks/{task_id}", response_model=TaskResponse)
def obtener_tarea(task_id: int, manager: TaskManager = Depends(get_task_manager)):
    """GET: devuelve una tarea por su id."""
    return manager.get_task(task_id)


@app.put("/tasks/{task_id}/completar", response_model=TaskResponse)
def marcar_completada(task_id: int, manager: TaskManager = Depends(get_task_manager)):
    """PUT: marca la tarea como completada. Es idempotente: repetirla no cambia nada."""
    return manager.complete_task(task_id)


@app.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_api_key)],
)
def eliminar_tarea(task_id: int, manager: TaskManager = Depends(get_task_manager)):
    """DELETE: borra una tarea. Requiere la cabecera X-API-Key. Devuelve 204 sin body."""
    manager.delete_task(task_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)