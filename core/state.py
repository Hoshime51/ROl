"""Estado central del juego.

Contiene todo lo que se persiste: personaje, mundo, reloj, NPCs, flags.
"""

from dataclasses import dataclass, field, asdict
from typing import Any, Optional
from core.clock import Clock


@dataclass
class GameState:
    """Estado completo de una partida."""

    # Metadatos
    version: str = "0.1.0"
    terminada: bool = False
    causa_muerte: Optional[str] = None

    # Reloj compartido por los 4 planos
    clock: Clock = field(default_factory=Clock)

    # Personaje principal (dict serializable)
    character: dict = field(default_factory=dict)

    # Mundo
    mundo: dict = field(default_factory=dict)  # mapa, ubicaciones descubiertas, eventos
    plano_actual: str = "fisico"  # fisico, celestial, demoníaco, espiritual

    # NPCs: id -> datos (memoria, relaciones, estado)
    npcs: dict = field(default_factory=dict)

    # Economía del mundo (precios, tesoros municipales, etc.)
    economia_mundo: dict = field(default_factory=dict)

    # Eventos del mundo en curso
    eventos_mundo: list = field(default_factory=list)

    # Registro de hechos (separado de lo que cada NPC recuerda)
    historial_hechos: list = field(default_factory=list)

    #Flags de progresión
    flags: dict = field(default_factory=dict)

    # Despertares pendientes (cartas generadas y guardadas)
    despertares_pendientes: list = field(default_factory=list)

    # Viaje en curso (si hay interrupción)
    viaje_en_curso: Optional[dict] = None

    # Salto temporal en curso
    salto_temporal: Optional[dict] = None

    def to_dict(self) -> dict:
        d = asdict(self)
        d["clock"] = self.clock.to_dict()
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "GameState":
        clock_data = d.pop("clock", {})
        clock = Clock.from_dict(clock_data) if clock_data else Clock()
        return cls(clock=clock, **{k: v for k, v in d.items() if k in cls.__dataclass_fields__})

    def registrar_hecho(self, hecho: dict) -> None:
        """Registra un hecho en el historial del mundo.

        Separado de lo que cada NPC recuerda (ver npc/memory.py).
        """
        hecho["fecha"] = self.clock.fecha_corta()
        hecho["minuto_absoluto"] = self.clock.total_minutos()
        self.historial_hechos.append(hecho)
