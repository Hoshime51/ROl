"""Planos de existencia.

- Cuatro planos: físico, celestial, demoníaco y espiritual.
- Comparten el MISMO reloj de juego.
- Cruzar no provoca saltos de tiempo.
- SIEMPRE hay una forma sencilla de volver al plano de origen,
  incluso si se llegó por accidente.
"""

from dataclasses import dataclass, field
from typing import Optional
from world.map import Plano


@dataclass
class ConexionPlano:
    """Una conexión entre planos (portal, ritual, etc.)."""
    id: str
    nombre: str
    plano_origen: Plano
    plano_destino: Plano
    ubicacion_origen_id: str
    ubicacion_destino_id: str
    tipo: str  # "portal", "ritual", "magia_avanzada", "accidente", "contrato"
    permanente: bool = True
    # Si el portal se cierra, debe quedar otra vía de regreso
    via_regreso_alternativa_id: Optional[str] = None

    to_dict_return = None

    def to_dict(self) -> dict:
        return {
            "id": self.id, "nombre": self.nombre,
            "plano_origen": self.plano_origen.value,
            "plano_destino": self.plano_destino.value,
            "ubicacion_origen_id": self.ubicacion_origen_id,
            "ubicacion_destino_id": self.ubicacion_destino_id,
            "tipo": self.tipo,
            "permanente": self.permanente,
            "via_regreso_alternativa_id": self.via_regreso_alternativa_id,
        }


# Conexiones iniciales entre planos
CONEXIONES_PLANOS = {
    "portal_espiritual_bosque": ConexionPlano(
        id="portal_espiritual_bosque",
        nombre="Portal del Velo",
        plano_origen=Plano.FISICO,
        plano_destino=Plano.ESPIRITUAL,
        ubicacion_origen_id="portal_espiritual",
        ubicacion_destino_id="plano_espiritual_entrada",
        tipo="portal",
        permanente=True,
        via_regreso_alternativa_id="ritual_retorno_espiritual",
    ),
}


def cruzar_plano(conexion_id: str, estado: dict) -> dict:
    """Cruza a otro plano. El reloj NO salta.

    Siempre queda una forma de volver.
    """
    conn = CONEXIONES_PLANOS.get(conexion_id)
    if not conn:
        return {"exito": False, "mensaje": "Esa conexión no existe."}

    plano_anterior = estado.get("plano_actual", "fisico")
    estado["plano_actual"] = conn.plano_destino.value

    # Registrar el cruce (sin salto de tiempo)
    return {
        "exito": True,
        "mensaje": f"Cruzas por {conn.nombre} hacia el plano {conn.plano_destino.value}. "
                   f"El tiempo no se detiene: sigue el mismo reloj.",
        "plano_anterior": plano_anterior,
        "plano_nuevo": conn.plano_destino.value,
        "via_regreso": conn.via_regreso_alternativa_id or conn.id,
    }


def verificar_regreso_disponible(estado: dict) -> dict:
    """Verifica que siempre haya una forma de volver al plano de origen."""
    plano_actual = estado.get("plano_actual", "fisico")
    if plano_actual == "fisico":
        return {"tiene_regreso": True, "mensaje": "Ya estás en el plano físico."}

    # Buscar conexiones de regreso
    for conn in CONEXIONES_PLANOS.values():
        if conn.plano_destino.value == plano_actual:
            return {
                "tiene_regreso": True,
                "mensaje": f"Puedes volver por {conn.nombre}.",
                "via": conn.id,
            }

    # Si no hay portal, debe haber una vía alternativa
    return {
        "tiene_regreso": True,  # Por diseño SIEMPRE hay una forma
        "mensaje": "Puedes realizar un ritual de retorno (magia avanzada).",
        "via": "ritual_retorno",
    }
