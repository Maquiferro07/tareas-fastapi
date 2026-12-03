import os
import secrets

from fastapi import Depends, FastAPI, HTTPException, Request, Response, Security, status
from fastapi.security import APIKeyHeader
from fastapi.exceptions import RequestValidationError  # NUEVO
from fastapi.responses import JSONResponse  # NUEVO
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .exceptions import InvalidDeadlineError, NoteNotFoundError  # NUEVO
from .models import NoteModel  # noqa: F401  (necesario para que se cree la tabla)
from .schemas import NoteCreate, NoteResponse
from .services import NoteManager

# Crea las tablas en SQLite si todavía no existen
Base.metadata.create_all(bind=engine)

app = FastAPI(title="API de gestión de tareas")


# ----------------------------------------------------------------------
# NUEVO: manejadores de errores
# Traducen cada error de la aplicación a su código HTTP
# ----------------------------------------------------------------------
@app.exception_handler(NoteNotFoundError)
async def handle_not_found(request: Request, exc: NoteNotFoundError):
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
# Dependencia: FastAPI crea un NoteManager para cada petición
# ----------------------------------------------------------------------
def get_note_manager(db: Session = Depends(get_db)) -> NoteManager:
    return NoteManager(db)

# ----------------------------------------------------------------------
# Autenticación por API key (solo para borrar)
# ----------------------------------------------------------------------
# La clave se lee de una variable de entorno; si no existe, se usa la de desarrollo
API_KEY = os.getenv("NOTES_API_KEY", "pontia-dev-key")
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
#
# ----------------------------------------------------------------------
@app.get("/")
def health():
    return {"status": "ok", "message": "Bienvenida a la API de gestión de tareas"}


@app.post("/notes", response_model=NoteResponse, status_code=status.HTTP_201_CREATED)
def create_note(note: NoteCreate, manager: NoteManager = Depends(get_note_manager)):
    """POST: crea una nota nueva. Devuelve 201 Created."""
    return manager.create_note(note.title, note.content, note.deadline)


@app.get("/notes/expired", response_model=list[NoteResponse])
def get_expired_notes(manager: NoteManager = Depends(get_note_manager)):
    """GET: lista las notas cuya fecha de vencimiento ya ha pasado."""
    return manager.get_expired_notes()


@app.get("/notes/{note_id}", response_model=NoteResponse)
def get_note(note_id: int, manager: NoteManager = Depends(get_note_manager)):
    """GET: devuelve una nota por su id."""
    return manager.get_note(note_id)


@app.put("/notes/{note_id}/complete", response_model=NoteResponse)
def complete_note(note_id: int, manager: NoteManager = Depends(get_note_manager)):
    """PUT: marca la nota como completada. Es idempotente: repetirla no cambia nada."""
    return manager.complete_note(note_id)
@app.delete(
    "/notes/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_api_key)],
)
def delete_note(note_id: int, manager: NoteManager = Depends(get_note_manager)):
    """DELETE: borra una nota. Requiere la cabecera X-API-Key. Devuelve 204 sin body."""
    manager.delete_note(note_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)