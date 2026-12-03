from fastapi import Depends, FastAPI, Request, status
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