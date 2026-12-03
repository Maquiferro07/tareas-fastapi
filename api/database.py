from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Dónde está la base de datos: un archivo notes.db en la carpeta del proyecto
DATABASE_URL = "sqlite:///./tasks.db"

# El "motor": gestiona la conexión con SQLite
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

# Fábrica de sesiones: cada petición a la API abrirá una sesión con la base de datos
SessionLocal = sessionmaker(bind=engine, autoflush=False)


# Clase base de la que heredarán todas las tablas
class Base(DeclarativeBase):
    pass


# Abre una sesión para cada petición y la cierra siempre al terminar
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
        