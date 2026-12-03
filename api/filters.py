from abc import ABC, abstractmethod


class ContentFilter(ABC):
    """Clase abstracta: define QUÉ hace un filtro, pero no CÓMO.
    No se puede crear un objeto de esta clase directamente; solo de sus hijas."""

    @abstractmethod
    def apply(self, text: str) -> str:
        """Recibe un texto y devuelve el texto transformado."""


class WhitespaceFilter(ContentFilter):
    """Quita los espacios repetidos: 'hola     mundo' -> 'hola mundo'."""

    def apply(self, text: str) -> str:
        # TODO 1: devuelve el texto con los espacios repetidos reducidos a uno solo
        return " ".join(text.split())


class ProfanityFilter(ContentFilter):
    """Sustituye palabras malsonantes por asteriscos: 'idiota' -> '******'."""

    DEFAULT_WORDS = ["idiota", "tonto", "imbecil", "mierda"]

    def __init__(self, words: list[str] | None = None):
        # Atributo privado (empieza por _): solo lo usa la propia clase
        self._words = [w.lower() for w in (words or self.DEFAULT_WORDS)]

    @property
    def words(self) -> tuple[str, ...]:
        """Permite consultar la lista desde fuera, pero no modificarla (tupla)."""
        return tuple(self._words)

    def apply(self, text: str) -> str:
        # TODO 2: recorre las palabras del texto. Si una palabra (en minúsculas)
        # está en self._words, cámbiala por tantos '*' como letras tenga.
        # Devuelve el texto con las palabras ya cambiadas.
        palabras = text.split(" ")
        resultado = []
        for palabra in palabras:
            if palabra.lower() in self._words:
                resultado.append("*" * len(palabra))
            else:
                resultado.append(palabra)
        return " ".join(resultado)