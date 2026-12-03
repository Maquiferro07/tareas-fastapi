class TaskError(Exception):
    """Error base de la aplicación. Todos los demás heredan de este."""


class TaskNotFoundError(TaskError):
    """La tarea pedida no existe (se traducirá a 404)."""

    def __init__(self, task_id: int):
        super().__init__(f"No existe ninguna tarea con id {task_id}")
        self.task_id = task_id


class InvalidDeadlineError(TaskError):
    """La fecha de vencimiento no es válida (se traducirá a 400)."""