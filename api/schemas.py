from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class TaskCreate(BaseModel):
    """Datos que envía el usuario para crear una tarea (body del POST)."""

    # Quita los espacios del principio y del final: un título "   " se rechaza
    model_config = ConfigDict(str_strip_whitespace=True)

    titulo: str = Field(min_length=1, max_length=120, description="Título de la tarea")
    contenido: str = Field(min_length=1, description="Contenido de la tarea")
    deadline: date = Field(description="Fecha de vencimiento")


class TaskUpdate(BaseModel):
    """Estado de completado de una tarea (modelo incluido en la plantilla)."""

    completada: bool = Field(description="Estado de completado")


class TaskResponse(BaseModel):
    """Datos que devuelve la API al consultar una tarea."""

    # Permite construir la respuesta a partir del objeto de la base de datos
    model_config = ConfigDict(from_attributes=True)

    id: int
    titulo: str
    contenido: str
    deadline: date
    completada: bool
    fecha_creacion: datetime