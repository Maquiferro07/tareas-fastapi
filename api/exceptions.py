class NoteError(Exception):
    """Error base de la aplicación. Todos los demás heredan de este."""


class NoteNotFoundError(NoteError):
    """La nota pedida no existe (se traducirá a 404)."""

    def __init__(self, note_id: int):
        super().__init__(f"No existe ninguna nota con id {note_id}")
        self.note_id = note_id


class InvalidDeadlineError(NoteError):
    """La fecha de vencimiento no es válida (se traducirá a 400)."""