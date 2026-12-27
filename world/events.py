"""Eventos del mundo y acontecimientos políticos.

- Pueden estallar guerras, celebrarse elecciones, cambiar autoridades.
- Ocurren aunque el protagonista no participe.
- Las consecuencias permanecen en la partida.
- Se registra: fecha, regiones afectadas y consecuencias.
- Se distingue lo que OCURRIÓ de lo que el personaje LLEGÓ A SABER.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class TipoEvento(Enum):
    GUERRA = "guerra"
    ELECCION = "eleccion"
    DESASTRE = "desastre"
    FESTIVIDAD = "festividad"
    ASTRONOMICO = "astronomico"
    ECONOMICO = "economico"
    SOCIAL = "social"


@dataclass
class EventoMundo:
    """Un evento que ocurre en el mundo."""
    id: str
    tipo: TipoEvento
    nombre: str
    descripcion: str
    fecha_inicio: str
    minuto_inicio: int

    # Regiones afectadas
    regiones_afectadas: list = field(default_factory=list)

    # Consecuencias (ej: {"ruta_grano_cortada": True, "precio_pan": +50%})
    consecuencias: dict = field(default_factory=dict)

    # Estado
    activo: bool = True
    fecha_fin: Optional[str] = None
    resolucion: Optional[str] = None

    # Lo que el personaje sabe (separado de lo que ocurrió)
    conocido_por_protagonista: bool = False
    fuentes_conocimiento: list = field(default_factory=list)  # ej: ["carta", "rumor", "anuncio"]

    def to_dict(self) -> dict:
        d = vars(self).copy()
        d["tipo"] = self.tipo.value
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "EventoMundo":
        d = d.copy()
        d["tipo"] = TipoEvento(d["tipo"])
        return cls(**d)


class GestorEventos:
    """Gestiona los eventos del mundo."""

    def __init__(self):
        self.eventos: dict = {}  # id -> EventoMundo

    def crear_evento(self, evento: EventoMundo) -> None:
        self.eventos[evento.id] = evento

    def procesar_tick(self, minuto_actual: int, rng) -> list:
        """Procesa los eventos en cada tick de tiempo.

        Los eventos pueden comenzar, evolucionar y resolverse de forma autónoma.
        Retorna lista de eventos que requieren atención del jugador.
        """
        pendientes = []
        for evento in self.eventos.values():
            if not evento.activo:
                continue

            # Los eventos pueden evolucionar aleatoriamente
            if rng.random() < 0.05:  # 5% de cambio por tick
                pendientes.append({
                    "evento_id": evento.id,
                    "tipo": "evolucion",
                    "descripcion": f"{evento.nombre} evoluciona...",
                })

        return pendientes

    def aplicar_consecuencias(self, evento_id: str, estado_mundo: dict) -> None:
        """Aplica las consecuencias de un evento al estado del mundo."""
        evento = self.eventos.get(evento_id)
        if not evento:
            return

        for region_id in evento.regiones_afectadas:
            if region_id not in estado_mundo.get("cambios_ubicaciones", {}):
                estado_mundo.setdefault("cambios_ubicaciones", {})[region_id] = {}
            estado_mundo["cambios_ubicaciones"][region_id].update(evento.consecuencias)

    def eventos_conocidos(self) -> list:
        """Eventos que el protagonista conoce."""
        return [e for e in self.eventos.values() if e.conocido_por_protagonista]

    def evento_desconocido_para_protagonista(self, evento_id: str) -> bool:
        evento = self.eventos.get(evento_id)
        return evento and not evento.conocido_por_protagonista

    def marcar_conocido(self, evento_id: str, fuente: str) -> None:
        """Marca un evento como conocido por la protagonista."""
        evento = self.eventos.get(evento_id)
        if evento:
            evento.conocido_por_protagonista = True
            evento.fuentes_conocimiento.append(fuente)

    def to_dict(self) -> dict:
        return {eid: e.to_dict() for eid, e in self.eventos.items()}

    @classmethod
    def from_dict(cls, d: dict) -> "GestorEventos":
        inst = cls()
        for eid, ed in d.items():
            inst.eventos[eid] = EventoMundo.from_dict(ed)
        return inst


# --- Evento de ejemplo: guerra que corta la ruta del grano ---

def crear_evento_guerra_grano(fecha: str, minuto: int) -> EventoMundo:
    """Ejemplo del documento: una guerra corta la ruta del grano."""
    return EventoMundo(
        id="guerra_grano_001",
        tipo=TipoEvento.GUERRA,
        nombre="Guerra de las Tierras Altas",
        descripcion="Una disputa territorial escala a guerra abierta. Las rutas del grano quedan cortadas.",
        fecha_inicio=fecha,
        minuto_inicio=minuto,
        regiones_afectadas=["ruta_bosque", "ciudad_valdeluz"],
        consecuencias={
            "ruta_cortada": True,
            "precio_pan_modificador": 0.5,  # +50%
            "patrullas_retiradas": True,
        },
    )
