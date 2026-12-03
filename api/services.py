from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .exceptions import InvalidDeadlineError, TaskNotFoundError
from .filters import ContentFilter, ProfanityFilter, WhitespaceFilter
from .models import TaskModel


class TaskManager:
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

    def _validate_deadline(self, deadline: date) -> date:
        """Comprueba que la fecha de vencimiento es razonable."""
        if deadline.year < self.EARLIEST_YEAR:
            raise InvalidDeadlineError(
                f"La fecha de vencimiento no puede ser anterior al año {self.EARLIEST_YEAR}"
            )
        if deadline > date.today() + timedelta(days=365 * self.MAX_YEARS_AHEAD):
            raise InvalidDeadlineError(
                f"La fecha de vencimiento no puede estar a más de {self.MAX_YEARS_AHEAD} años vista"
            )
        return deadline

    # ------------------------------------------------------------------
    # Métodos públicos (los que usarán los endpoints)
    # ------------------------------------------------------------------
    @staticmethod
    def is_expired(task: TaskModel) -> bool:
        """Una tarea está caducada si su fecha de vencimiento es anterior a hoy."""
        return task.deadline < date.today()

    def create_task(self, titulo: str, contenido: str, deadline: date) -> TaskModel:
        task = TaskModel(
            titulo=self._clean_text(titulo),
            contenido=self._clean_text(contenido),
            deadline=self._validate_deadline(deadline),
        )
        self._db.add(task)
        self._db.commit()
        self._db.refresh(task)  # recarga la tarea para tener el id que ha puesto SQLite
        return task

    def get_task(self, task_id: int) -> TaskModel:
        task = self._db.get(TaskModel, task_id)
        if task is None:
            raise TaskNotFoundError(task_id)
        return task

    def complete_task(self, task_id: int) -> TaskModel:
        task = self.get_task(task_id)  # si no existe, ya lanza TaskNotFoundError
        if not task.completada:
            task.completada = True
            self._db.commit()
            self._db.refresh(task)
        return task

    def get_expired_tasks(self) -> list[TaskModel]:
        query = (
            select(TaskModel)
            .where(TaskModel.deadline < date.today())
            .order_by(TaskModel.deadline)
        )
        return list(self._db.scalars(query))

    def delete_task(self, task_id: int) -> None:
        task = self.get_task(task_id)  # si no existe, ya lanza TaskNotFoundError (404)
        self._db.delete(task)
        self._db.commit()