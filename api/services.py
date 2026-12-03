from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .exceptions import InvalidDeadlineError, NoteNotFoundError
from .filters import ContentFilter, ProfanityFilter, WhitespaceFilter
from .models import NoteModel


class NoteManager:
    """Lógica de negocio de las tareas: validaciones, limpieza del contenido,
    comprobaciones de fechas y acceso a la base de datos."""

    EARLIEST_YEAR = 2000
    MAX_YEARS_AHEAD = 10

    def __init__(self, db: Session, filters: list[ContentFilter] | None = None):
        # Atributos privados: desde fuera no se accede a la sesión ni a los filtros
        self._db = db
        self._filters = filters or [WhitespaceFilter(), ProfanityFilter()]

    # ------------------------------------------------------------------
    # Métodos privados (uso interno de la clase)
    # ------------------------------------------------------------------
    def _clean_text(self, text: str) -> str:
        """Aplica todos los filtros al texto, uno detrás de otro."""
        for content_filter in self._filters:
            text = content_filter.apply(text)
        return text

    def _validate_deadline(self, deadline: datetime) -> datetime:
        """Comprueba que la fecha es razonable y la devuelve sin zona horaria."""
        if deadline.tzinfo is not None:
            # Si llega con zona horaria, se pasa a la hora local del servidor
            deadline = deadline.astimezone().replace(tzinfo=None)

        if deadline.year < self.EARLIEST_YEAR:
            raise InvalidDeadlineError(
                f"La fecha de vencimiento no puede ser anterior al año {self.EARLIEST_YEAR}"
            )
        if deadline > datetime.now() + timedelta(days=365 * self.MAX_YEARS_AHEAD):
            raise InvalidDeadlineError(
                f"La fecha de vencimiento no puede estar a más de {self.MAX_YEARS_AHEAD} años vista"
            )
        return deadline

    # ------------------------------------------------------------------
    # Métodos públicos (los que usarán los endpoints)
    # ------------------------------------------------------------------
    @staticmethod
    def is_expired(note: NoteModel) -> bool:
        """Una nota está caducada si su fecha de vencimiento ya ha pasado."""
        return note.deadline < datetime.now()

    def create_note(self, title: str, content: str, deadline: datetime) -> NoteModel:
        note = NoteModel(
            title=self._clean_text(title),
            content=self._clean_text(content),
            deadline=self._validate_deadline(deadline),
        )
        self._db.add(note)
        self._db.commit()
        self._db.refresh(note)  # recarga la nota para tener el id que ha puesto SQLite
        return note

    def get_note(self, note_id: int) -> NoteModel:
        note = self._db.get(NoteModel, note_id)
        if note is None:
            raise NoteNotFoundError(note_id)
        return note

    def complete_note(self, note_id: int) -> NoteModel:
        note = self.get_note(note_id)  # si no existe, ya lanza NoteNotFoundError
        if not note.completed:
            note.completed = True
            self._db.commit()
            self._db.refresh(note)
        return note

    def get_expired_notes(self) -> list[NoteModel]:
        query = (
            select(NoteModel)
            .where(NoteModel.deadline < datetime.now())
            .order_by(NoteModel.deadline)
        )
        return list(self._db.scalars(query))
    def delete_note(self, note_id: int) -> None:
        note = self.get_note(note_id)  # si no existe, ya lanza NoteNotFoundError (404)
        self._db.delete(note)
        self._db.commit()