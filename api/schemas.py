from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class NoteCreate(BaseModel):
    """Datos que envía el usuario para crear una nota (body del POST)."""

    # extra="forbid": si llega un campo que no existe, se rechaza
    # str_strip_whitespace: quita los espacios del principio y del final de los textos
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(..., min_length=1, max_length=120)
    content: str = Field("", max_length=2000)
    deadline: datetime


class NoteResponse(BaseModel):
    """Datos que devuelve la API al consultar una nota."""

    # from_attributes: permite construir la respuesta a partir de un objeto (no solo de un diccionario)
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    deadline: datetime
    completed: bool
    created_at: datetime
    