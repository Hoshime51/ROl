"""Reloj del juego: 360 días, 12 meses de 30 días, 4 estaciones.

El tiempo SOLO avanza cuando una acción lo consume.
Los 4 planos comparten el mismo reloj.
"""

from dataclasses import dataclass, field
from typing import Optional

# Nombres de los meses (provisorios, pendientes de definir)
MESES = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]

ESTACIONES = ["Primavera", "Verano", "Otoño", "Invierno"]

DIAS_POR_MES = 30
MESES_POR_ANIO = 12
DIAS_POR_ANIO = 360
HORAS_POR_DIA = 24


@dataclass
class Clock:
    """Reloj del mundo. Compartido por los 4 planos."""

    dia: int = 1          # Día del mes (1-30)
    mes: int = 0          # Mes (0-11)
    anio: int = 1         # Año de juego
    hora: int = 8         # Hora (0-23)
    minuto: int = 0       # Minuto (0-59)

    def total_minutos(self) -> int:
        """Minutos totales transcurridos desde el inicio del mundo."""
        dias_totales = (self.anio - 1) * DIAS_POR_ANIO + self.mes * DIAS_POR_MES + (self.dia - 1)
        return dias_totales * HORAS_POR_DIA * 60 + self.hora * 60 + self.minuto

    @classmethod
    def desde_minutos(cls, total: int) -> "Clock":
        """Crea un Clock a partir de minutos totales."""
        minutos_por_dia = HORAS_POR_DIA * 60
        dias_totales = total // minutos_por_dia
        resto = total % minutos_por_dia
        hora = resto // 60
        minuto = resto % 60

        anio = dias_totales // DIAS_POR_ANIO + 1
        dias_resto = dias_totales % DIAS_POR_ANIO
        mes = dias_resto // DIAS_POR_MES
        dia = dias_resto % DIAS_POR_MES + 1

        return cls(dia=dia, mes=mes, anio=anio, hora=hora, minuto=minuto)

    def avanzar(self, minutos: int) -> "Clock":
        """Avanza el reloj. Retorna nuevo Clock (inmutable)."""
        return Clock.desde_minutos(self.total_minutos() + minutos)

    def fecha_str(self) -> str:
        return f"{self.dia} de {MESES[self.mes]}, {self.anio}° año — {self.hora:02d}:{self.minuto:02d} h"

    def fecha_corta(self) -> str:
        return f"{self.dia}/{self.mes + 1}/{self.anio} {self.hora:02d}:{self.minuto:02d}"

    def estacion(self) -> str:
        # 3 meses por estación
        return ESTACIONES[(self.mes // 3) % 4]

    def dia_de_la_semana(self) -> str:
        """7 días por semana, ciclo continuo."""
        dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
        dias_totales = (self.anio - 1) * DIAS_POR_ANIO + self.mes * DIAS_POR_MES + (self.dia - 1)
        return dias[dias_totales % 7]

    def to_dict(self) -> dict:
        return {
            "dia": self.dia, "mes": self.mes, "anio": self.anio,
            "hora": self.hora, "minuto": self.minuto,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Clock":
        return cls(**d)
