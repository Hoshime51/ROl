"""Sistema de viajes.

- El jugador elige destino y medio de viaje (a pie, caballo, carruaje, barco, magia).
- El recorrido avanza automáticamente y puede interrumpirse por encuentros.
- Si hace falta una decisión, el juego se detiene y deja elegir.
- Python registra el tramo recorrido, el tiempo y los gastos ya pagados.
- Al reanudar, continúa desde ese punto. Cada gasto se procesa UNA SOLA VEZ.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class MedioTransporte(Enum):
    A_PIE = "a_pie"
    CABALLO = "caballo"
    CARRUAJE = "carruaje"
    BARCO = "barco"
    MAGIA = "magia"


# Duración por tramo según medio (en minutos de juego) — provisional
DURACION_POR_MEDIO = {
    MedioTransporte.A_PIE: 120,      # 2 horas por tramo
    MedioTransporte.CABALLO: 60,     # 1 hora
    MedioTransporte.CARRUAJE: 90,    # 1.5 horas
    MedioTransporte.BARCO: 180,      # 3 horas
    MedioTransporte.MAGIA: 5,        # Casi instantáneo
}

# Costo por tramo según medio (en cobres) — provisional
COSTO_POR_MEDIO = {
    MedioTransporte.A_PIE: 0,
    MedioTransporte.CABALLO: 20,
    MedioTransporte.CARRUAJE: 50,
    MedioTransporte.BARCO: 80,
    MedioTransporte.MAGIA: 200,
}


@dataclass
class TramoViaje:
    """Un tramo del viaje entre dos ubicaciones."""
    origen_id: str
    destino_id: str
    medio: MedioTransporte
    minutos_totales: int
    minutos_recorridos: int = 0
    costo_total: int = 0
    costo_pagado: bool = False
    interrupcion: Optional[dict] = None  # Si hay una interrupción pendiente
    completado: bool = False

    def progreso(self) -> float:
        if self.minutos_totales == 0:
            return 1.0
        return self.minutos_recorridos / self.minutos_totales

    def to_dict(self) -> dict:
        d = vars(self).copy()
        d["medio"] = self.medio.value
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "TramoViaje":
        d = d.copy()
        d["medio"] = MedioTransporte(d["medio"])
        return cls(**d)


@dataclass
class Viaje:
    """Un viaje completo con posible interrupción."""
    id: str
    destino_final_id: str
    tramos: list = field(default_factory=list)  # list[TramoViaje]
    tramo_actual: int = 0
    en_curso: bool = True
    esperando_decision: bool = False
    decision_pendiente: Optional[dict] = None

    def tramo_actual_obj(self) -> Optional[TramoViaje]:
        if 0 <= self.tramo_actual < len(self.tramos):
            return self.tramos[self.tramo_actual]
        return None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "destino_final_id": self.destino_final_id,
            "tramos": [t.to_dict() for t in self.tramos],
            "tramo_actual": self.tramo_actual,
            "en_curso": self.en_curso,
            "esperando_decision": self.esperando_decision,
            "decision_pendiente": self.decision_pendiente,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Viaje":
        return cls(
            id=d["id"],
            destino_final_id=d["destino_final_id"],
            tramos=[TramoViaje.from_dict(t) for t in d["tramos"]],
            tramo_actual=d["tramo_actual"],
            en_curso=d["en_curso"],
            esperando_decision=d["esperando_decision"],
            decision_pendiente=d.get("decision_pendiente"),
        )


def crear_viaje(viaje_id: str, ruta: list, medio: MedioTransporte) -> Viaje:
    """Crea un viaje a partir de una ruta (lista de ubicacion_ids)."""
    duracion = DURACION_POR_MEDIO.get(medio, 120)
    costo = COSTO_POR_MEDIO.get(medio, 0)

    tramos = []
    for i in range(len(ruta) - 1):
        tramos.append(TramoViaje(
            origen_id=ruta[i],
            destino_id=ruta[i + 1],
            medio=medio,
            minutos_totales=duracion,
            costo_total=costo,
        ))

    return Viaje(
        id=viaje_id,
        destino_final_id=ruta[-1],
        tramos=tramos,
    )


def avanzar_viaje(viaje: Viaje, minutos: int, rng) -> dict:
    """Avanza el viaje. Puede interrumpirse por eventos.

    Retorna un dict con el resultado: si sigue, si se interrumpió, si llegó.
    """
    resultado = {
        "sigue": False,
        "interrumpido": False,
        "llegó": False,
        "evento": None,
        "minutos_consumidos": 0,
    }

    tramo = viaje.tramo_actual_obj()
    if not tramo:
        viaje.en_curso = False
        resultado["llegó"] = True
        return resultado

    if viaje.esperando_decision:
        resultado["interrumpido"] = True
        resultado["evento"] = viaje.decision_pendiente
        return resultado

    # Avanzar el tramo
    restante = tramo.minutos_totales - tramo.minutos_recorridos
    avanzar = min(minutos, restante)
    tramo.minutos_recorridos += avanzar
    resultado["minutos_consumidos"] = avanzar

    # Verificar si hay interrupción aleatoria (provisional: 20% por tramo)
    if rng.random() < 0.2 and not tramo.completado:
        eventos_posibles = [
            {"tipo": "encuentro", "descripcion": "¡Un comerciante se acerca por el camino!",
             "opciones": ["Hablar", "Seguir de largo"]},
            {"tipo": "emboscada", "descripcion": "¡Una emboscada! Enemigos bloquean el paso.",
             "opciones": ["Luchar", "Intentar huir", "Negociar"]},
            {"tipo": "clima", "descripcion": "Una tormenta corta la ruta. Debes esperar o buscar refugio.",
             "opciones": ["Esperar", "Buscar refugio", "Continuar bajo la lluvia"]},
        ]
        evento = rng.choice(eventos_posibles)
        viaje.esperando_decision = True
        viaje.decision_pendiente = evento
        tramo.interrupcion = evento
        resultado["interrumpido"] = True
        resultado["evento"] = evento
        return resultado

    # Verificar si el tramo se completó
    if tramo.minutos_recorridos >= tramo.minutos_totales:
        tramo.completado = True
        viaje.tramo_actual += 1

        if viaje.tramo_actual >= len(viaje.tramos):
            viaje.en_curso = False
            resultado["llegó"] = True
        else:
            resultado["sigue"] = True
    else:
        resultado["sigue"] = True

    return resultado


def resolver_interrupcion(viaje: Viaje, opcion_elegida: str) -> dict:
    """Resuelve la decisión pendiente de una interrupción."""
    if not viaje.esperando_decision:
        return {"exito": False, "mensaje": "No hay decisión pendiente."}

    evento = viaje.decision_pendiente
    viaje.esperando_decision = False
    viaje.decision_pendiente = None

    tramo = viaje.tramo_actual_obj()
    if tramo:
        tramo.interrupcion = None

    return {
        "exito": True,
        "mensaje": f"Decidiste: {opcion_elegida}. El viaje continúa.",
        "evento_resuelto": evento,
    }
