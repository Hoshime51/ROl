"""Relaciones y reputación.

- Reputación por ciudad, reino y facción, guardadas por SEPARADO.
- Un cambio en una ciudad NO se extiende automáticamente al reino ni a facciones.
- Los valores de relación quedan OCULTOS. Solo pistas en palabras ("Mi impresión").
- NO existe puntuación universal de karma. Cada NPC juzga según SUS valores.
- Si un NPC nunca se entera de un hecho, ese hecho no altera su opinión.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class DimensionRelacion(Enum):
    """Las relaciones pueden tener dimensiones contradictorias."""
    CONFIANZA = "confianza"
    AFECTO = "afecto"
    RESPETO = "respeto"
    MIEDO = "miedo"
    RESENTIMIENTO = "resentimiento"
    ATRACCION = "atraccion"
    DEUDA = "deuda"  # Se siente en deuda con el personaje


@dataclass
class RelacionNPC:
    """Relación interna de un NPC con el personaje (valores OCULTOS)."""
    npc_id: str
    dimensiones: dict = field(default_factory=dict)  # DimensionRelacion -> -100 a 100

    # Juicios morales específicos (según los valores del NPC)
    juicios: dict = field(default_factory=dict)  # hecho_id -> {"valoracion": -10 a 10, "razon": str}

    # Lo que el NPC CREER que sabe (puede ser incorrecto)
    creencias: dict = field(default_factory=dict)

    def valor(self, dimension: DimensionRelacion) -> int:
        return self.dimensiones.get(dimension.value, 0)

    def modificar(self, dimension: DimensionRelacion, delta: int,
                  razon: str = "") -> None:
        """Modifica una dimensión de la relación."""
        actual = self.valor(dimension)
        self.dimensiones[dimension.value] = max(-100, min(100, actual + delta))

    def juzgar_hecho(self, hecho_id: str, valoracion: int, razon: str,
                     valores_npc: dict) -> None:
        """El NPC juzga un hecho según SUS valores, no un karma universal.

        Si nunca se entera del hecho, no se registra ningún juicio.
        """
        self.juicios[hecho_id] = {
            "valoracion": valoracion,
            "razon": razon,
        }
        # El juicio afecta las dimensiones según los valores del NPC
        if valoracion > 0:
            self.modificar(DimensionRelacion.RESPETO, valoracion // 2, razon)
            self.modificar(DimensionRelacion.CONFIANZA, valoracion // 3, razon)
        elif valoracion < 0:
            self.modificar(DimensionRelacion.CONFIANZA, valoracion // 2, razon)
            self.modificar(DimensionRelacion.RESENTIMIENTO, -valoracion // 2, razon)

    def impresion_textual(self) -> str:
        """Genera la pista en palabras ("Mi impresión"), SIN valores numéricos.

        Solo se basa en lo que la protagonista pudo percibir.
        """
        confianza = self.valor(DimensionRelacion.CONFIANZA)
        afecto = self.valor(DimensionRelacion.AFECTO)
        resentimiento = self.valor(DimensionRelacion.RESENTIMIENTO)
        atraccion = self.valor(DimensionRelacion.ATRACCION)

        pistas = []

        if confianza >= 50:
            pistas.append("Parece confiar en ti.")
        elif confianza >= 20:
            pistas.append("Se muestra cordial contigo.")
        elif confianza <= -30:
            pistas.append("Te mira con desconfianza.")
        elif confianza <= -60:
            pistas.append("Evita tu mirada, no confía en ti.")

        if afecto >= 50:
            pistas.append("Parece disfrutar de tu compañía.")
        elif afecto >= 20:
            pistas.append("Te trata con calidez.")

        if resentimiento >= 30:
            pistas.append("Hay tensión cuando ciertos temas salen a la luz.")

        if atraccion >= 40:
            pistas.append("Hay algo más que amistad en su manera de mirarte.")

        if not pistas:
            if confianza == 0 and afecto == 0:
                return "Todavía te cuesta leerla."
            return "Su actitud es difícil de interpretar."

        return " ".join(pistas)

    def to_dict(self) -> dict:
        return {
            "npc_id": self.npc_id,
            "dimensiones": self.dimensiones,
            "juicios": self.juicios,
            "creencias": self.creencias,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "RelacionNPC":
        return cls(**d)


@dataclass
class Reputacion:
    """Reputación por ciudad, reino y facción (separadas)."""
    # clave: "ciudad:x", "reino:y", "faccion:z" -> valor -100 a 100
    valores: dict = field(default_factory=dict)

    def obtener(self, entidad: str) -> int:
        return self.valores.get(entidad, 0)

    def modificar(self, entidad: str, delta: int, razon: str = "") -> None:
        """Modifica la reputación con UNA entidad específica.

        NO se propaga automáticamente a otras entidades.
        """
        actual = self.obtener(entidad)
        self.valores[entidad] = max(-100, min(100, actual + delta))

    def nivel_textual(self, entidad: str) -> str:
        v = self.obtener(entidad)
        if v >= 75:
            return "Aliada de confianza"
        elif v >= 40:
            return "Bien considerada"
        elif v >= 10:
            return "Aceptable"
        elif v > -10:
            return "Neutral"
        elif v > -40:
            return "Mal vista"
        elif v > -75:
            return "Hostil"
        return "Enemiga pública"

    def to_dict(self) -> dict:
        return {"valores": self.valores}

    @classmethod
    def from_dict(cls, d: dict) -> "Reputacion":
        return cls(valores=d.get("valores", {}))
