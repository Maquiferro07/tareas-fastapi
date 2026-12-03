from fastapi import FastAPI

from .database import Base, engine
from .models import NoteModel

# Crea las tablas en SQLite si todavía no existen
Base.metadata.create_all(bind=engine)

app = FastAPI(title="API de gestión de tareas")


@app.get("/")
def health():
    return {"status": "ok", "message": "Bienvenida a la API de gestión de tareas"}