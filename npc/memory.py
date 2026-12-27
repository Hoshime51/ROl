"""Memoria local y olvido natural de los NPCs.

- Python actualiza y guarda automáticamente la memoria de cada NPC.
- Los NPC pueden olvidar detalles cotidianos con el tiempo del juego.
- Conservan los acontecimientos que los marcaron y las promesas importantes.
- El olvido se aplica también en los saltos temporales.
- Dejar el juego cerrado durante meses reales NO cambia los recuerdos.
- El historial de hechos está separado de lo que recuerda cada personaje.
- Para generar un diálogo, se envía a la API solo los recuerdos pertinentes.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class ImportanciaRecuerdo(Enum):
    """Qué tan probable es que se olvidge un recuerdo."""
    COTIDIANO = "cotidiano"       # Se olvida con el tiempo (ej: qué comieron)
    RELEVANTE = "relevante"       # Se conserva más tiempo
    IMPORTANTE = "importante"     # Casi nunca se olvida (ej: promesas)
    CRUCIAL = "crucial"           # Nunca se olvida (ej: traiciones, muertes)


# Días de juego hasta que empieza a desvanecerse cada tipo
DIAS_OLVIDO = {
    ImportanciaRecuerdo.COTIDIANO: 30,
    ImportanciaRecuerdo.RELEVANTE: 180,
    ImportanciaRecuerdo.IMPORTANTE: 720,
    ImportanciaRecuerdo.CRUCIAL: -1,  # Nunca
}


@dataclass
class Recuerdo:
    """Un recuerdo de un NPC."""
    id: str
    hecho_id: str  # Referencia al hecho en el historial del mundo
    descripcion: str
    importancia: ImportanciaRecuerdo
    minuto_creacion: int  # Minuto absoluto del reloj cuando se formó
    minuto_ultimo_recuerdo: int  # Última vez que se recordó (refuerza)
    intensidad: float = 1.0  # 0.0 = olvidado, 1.0 = fresco
    contexto_emocional: str = ""

    def esta_activo(self, minuto_actual: int) -> bool:
        """Verifica si el recuerdo sigue activo (no olvidado)."""
        dias = DIAS_OLVIDO.get(self.importancia, 30)
        if dias < 0:
            return True  # Crucial: nunca se olvida

        minutos_transcurridos = minuto_actual - self.minuto_ultimo_recuerdo
        dias_transcurridos = minutos_transcurridos / (24 * 60)

        if dias_transcurridos > dias * 2:
            return False
        return self.intensidad > 0.1

    def aplicar_olvido(self, minuto_actual: int) -> None:
        """Aplica el olvido natural según el tiempo transcurrido."""
        dias = DIAS_OLVIDO.get(self.importancia, 30)
        if dias < 0:
            return

        minutos_transcurridos = minuto_actual - self.minuto_ultimo_recuerdo
        dias_transcurridos = minutos_transcurridos / (24 * 60)

        if dias_transcurridos > dias:
            # Empezar a desvanecer
            factor = (dias_transcurridos - dias) / dias
            self.intensidad = max(0.0, self.intensidad - factor * 0.1)

    def reforzar(self, minuto_actual: int) -> None:
        """Recuérdalo de nuevo (refuerza la memoria)."""
        self.minuto_ultimo_recuerdo = minuto_actual
        self.intensidad = min(1.0, self.intensidad + 0.2)

    def to_dict(self) -> dict:
        d = vars(self).copy()
        d["importancia"] = self.importancia.value
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Recuerdo":
        d = d.copy()
        d["importancia"] = ImportanciaRecuerdo(d["importancia"])
        return cls(**d)


@dataclass
class MemoriaNPC:
    """Memoria de un NPC."""
    npc_id: str
    recuerdos: dict = field(default_factory=dict)  # recuerdo_id -> Recuerdo

    def formar_recuerdo(self, hecho_id: str, descripcion: str,
                        importancia: ImportanciaRecuerdo,
                        minuto_actual: int,
                        contexto_emocional: str = "") -> Recuerdo:
        """Forma un nuevo recuerdo a partir de un hecho."""
        recuerdo_id = f"rec_{hecho_id}"
        recuerdo = Recuerdo(
            id=recuerdo_id,
            hecho_id=hecho_id,
            descripcion=descripcion,
            importancia=importancia,
            minuto_creacion=minuto_actual,
            minuto_ultimo_recuerdo=minuto_actual,
            contexto_emocional=contexto_emocional,
        )
        self.recuerdos[recuerdo_id] = recuerdo
        return recuerdo

    def aplicar_olvido(self, minuto_actual: int) -> list:
        """Aplica el olvido natural a todos los recuerdos.

        Retorna los ids de los recuerdos que se olvidaron completamente.
        """
        olvidados = []
        for rid, recuerdo in list(self.recuerdos.items()):
            recuerdo.aplicar_olvido(minuto_actual)
            if not recuerdo.esta_activo(minuto_actual):
                # No se elimina el hecho del historial, solo se deja de usar
                olvidados.append(rid)
        return olvidados

    def recuerdos_activos(self, minuto_actual: int) -> list:
        """Devuelve los recuerdos que el NPC aún conserva."""
        return [
            r for r in self.recuerdos.values()
            if r.esta_activo(minuto_actual)
        ]

    def recuerdos_relevantes_para(self, contexto: str, minuto_actual: int,
                                   limite: int = 5) -> list:
        """Devuelve los recuerdos pertinentes para un diálogo.

        Solo se envían a la API los recuerdos relevantes que el NPC conserva.
        """
        activos = self.recuerdos_activos(minuto_actual)
        # Filtrar por contexto (simplificado: por palabras clave)
        relevantes = [
            r for r in activos
            if contexto.lower() in r.descripcion.lower()
            or contexto.lower() in r.contexto_emocional.lower()
        ]
        # Ordenar por intensidad (los más frescos primero)
        relevantes.sort(key=lambda r: r.intensidad, reverse=True)
        return relevantes[:limite]

    def recordar(self, recuerdo_id: str, minuto_actual: int) -> None:
        """Refuerza un recuerdo al recordarlo."""
        if recuerdo_id in self.recuerdos:
            self.recuerdos[recuerdo_id].reforzar(minuto_actual)

    def to_dict(self) -> dict:
        return {
            "npc_id": self.npc_id,
            "recuerdos": {rid: r.to_dict() for rid, r in self.recuerdos.items()},
        }

    @classmethod
    def from_dict(cls, d: dict) -> "MemoriaNPC":
        inst = cls(npc_id=d["npc_id"])
        for rid, rd in d.get("recuerdos", {}).items():
            inst.recuerdos[rid] = Recuerdo.from_dict(rd)
        return inst
