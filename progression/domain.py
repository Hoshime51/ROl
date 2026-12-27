"""Dominio por práctica.

- Para perfeccionar una magia o técnica hay que USARLA.
- Cada técnica conserva su propio progreso.
- Subir un atributo puede ayudar a ejecutar una técnica, pero por sí solo
  no da dominio sobre ella.
- La práctica de una magia NO perfecciona automáticamente otras técnicas.
"""

from dataclasses import dataclass, field
from typing import Optional


# Niveles de dominio
NIVELES_DOMINIO = ["Iniciado", "Aprendiz", "Competente", "Experto", "Maestro", "Gran Maestro"]

# Práctica necesaria por nivel de dominio (provisional)
PRACTICA_POR_NIVEL = [0, 10, 30, 60, 100, 200]


@dataclass
class DominioHabilidad:
    """Progreso de dominio de una habilidad específica."""
    habilidad_id: str
    nombre: str
    rareza: str  # comun, poco_comun, raro, epico, legendario, mitico
    tipo: str    # magia, espada, otra disciplina
    practica: int = 0
    nivel_dominio: int = 0  # Índice en NIVELES_DOMINIO

    # Usos ingeniosos registrados (para superación por creatividad)
    usos_ingeniosos: list = field(default_factory=list)

    def nombre_nivel(self) -> str:
        return NIVELES_DOMINIO[min(self.nivel_dominio, len(NIVELES_DOMINIO) - 1)]

    def practica_siguiente(self) -> int:
        if self.nivel_dominio + 1 >= len(PRACTICA_POR_NIVEL):
            return PRACTICA_POR_NIVEL[-1]
        return PRACTICA_POR_NIVEL[self.nivel_dominio + 1]

    def registrar_uso(self, ingenioso: bool = False, descripcion: str = "") -> bool:
        """Registra un uso de la habilidad. Retorna True si subió de nivel de dominio."""
        self.practica += 1
        if ingenioso and descripcion:
            self.usos_ingeniosos.append(descripcion)
            # Los usos ingeniosos aceleran el dominio
            self.practica += 2

        subir = self.practica >= self.practica_siguiente()
        if subir and self.nivel_dominio < len(NIVELES_DOMINIO) - 1:
            self.nivel_dominio += 1
            return True
        return False

    def to_dict(self) -> dict:
        return vars(self)

    @classmethod
    def from_dict(cls, d: dict) -> "DominioHabilidad":
        return cls(**d)


def registrar_practica(character, habilidad_id: str, ingenioso: bool = False,
                       descripcion: str = "") -> Optional[str]:
    """Registra práctica de una habilidad del personaje.

    Retorna mensaje si subió de nivel de dominio, None si no.
    """
    hab = character.habilidades.get(habilidad_id)
    if not hab:
        return None

    dominio = DominioHabilidad.from_dict(hab)
    subio = dominio.registrar_uso(ingenioso, descripcion)
    character.habilidades[habilidad_id] = dominio.to_dict()

    if subio:
        return (f"📈 {dominio.nombre} alcanzó dominio "
                f"{dominio.nombre_nivel()}!")
    return None
