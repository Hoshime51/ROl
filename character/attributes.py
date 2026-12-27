"""Atributos del personaje.

Sistema inspirado en D&D. Los atributos base se conservan por separado
del equipo. Los valores efectivos se recalculan al equipar/quitar objetos.
"""

from dataclasses import dataclass, field

# Los 7 atributos
ATRIBUTOS = ["FUE", "DES", "CON", "INT", "SAB", "CAR", "LCK"]

NOMBRES_ATRIBUTOS = {
    "FUE": "Fuerza",
    "DES": "Destreza",
    "CON": "Constitución",
    "INT": "Inteligencia",
    "SAB": "Sabiduría",
    "CAR": "Carisma",
    "LCK": "Suerte",
}

# Suerte (LCK) solo influye en las probabilidades de rareza del Despertar.
# Queda fuera: botín, calidad de equipo, eventos aleatorios, tiradas de acción/combate.


@dataclass
class Attributes:
    """Atributos base y efectivos del personaje."""

    base: dict = field(default_factory=lambda: {a: 10 for a in ATRIBUTOS})
    # Bonificaciones por equipo, rasgos, efectos temporales
    bonus_equipo: dict = field(default_factory=lambda: {a: 0 for a in ATRIBUTOS})
    bonus_rasgos: dict = field(default_factory=lambda: {a: 0 for a in ATRIBUTOS})
    bonus_temporal: dict = field(default_factory=lambda: {a: 0 for a in ATRIBUTOS})

    # Puntos de nivel sin distribuir (separados de puntos de rasgos de creación)
    puntos_nivel_pendientes: int = 0

    def efectivo(self, attr: str) -> int:
        """Valor efectivo = base + equipo + rasgos + temporal."""
        return (self.base.get(attr, 10)
                + self.bonus_equipo.get(attr, 0)
                + self.bonus_rasgos.get(attr, 0)
                + self.bonus_temporal.get(attr, 0))

    def modificador(self, attr: str) -> int:
        """Modificador estilo D&D: (valor - 10) // 2."""
        return (self.efectivo(attr) - 10) // 2

    def todos_efectivos(self) -> dict:
        return {a: self.efectivo(a) for a in ATRIBUTOS}

    def aplicar_equipo(self, bonus: dict) -> None:
        """Recalcula bonus de equipo. Se llama al equipar/quitar."""
        self.bonus_equipo = {a: 0 for a in ATRIBUTOS}
        for attr, val in bonus.items():
            if attr in self.bonus_equipo:
                self.bonus_equipo[attr] += val

    def distribuir_punto(self, attr: str) -> bool:
        """Distribuye un punto de nivel en un atributo."""
        if self.puntos_nivel_pendientes <= 0:
            return False
        if attr not in ATRIBUTOS:
            return False
        self.base[attr] = self.base.get(attr, 10) + 1
        self.puntos_nivel_pendientes -= 1
        return True

    def to_dict(self) -> dict:
        return {
            "base": self.base,
            "bonus_equipo": self.bonus_equipo,
            "bonus_rasgos": self.bonus_rasgos,
            "bonus_temporal": self.bonus_temporal,
            "puntos_nivel_pendientes": self.puntos_nivel_pendientes,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Attributes":
        inst = cls()
        inst.base = d.get("base", {a: 10 for a in ATRIBUTOS})
        inst.bonus_equipo = d.get("bonus_equipo", {a: 0 for a in ATRIBUTOS})
        inst.bonus_rasgos = d.get("bonus_rasgos", {a: 0 for a in ATRIBUTOS})
        inst.bonus_temporal = d.get("bonus_temporal", {a: 0 for a in ATRIBUTOS})
        inst.puntos_nivel_pendientes = d.get("puntos_nivel_pendientes", 0)
        return inst
