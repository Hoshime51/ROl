"""Sistema de magia: afinidades, hechizos y creación libre.

- Se pueden inventar hechizos a partir de las afinidades mágicas.
- Mistral interpreta la idea, Python comprueba qué se puede intentar.
- Antes de confirmar: efecto posible, costo de maná, dificultad y riesgo.
- Los hechizos aptos para combate aparecen en el menú Magia.
- Cada hechizo conserva su progreso entre sesiones (dominio por práctica).
- Un único familiar mágico de por vida, ligado al alma.
"""

from dataclasses import dataclass, field
from typing import Optional, List
from enum import Enum


class Elemento(Enum):
    FUEGO = "fuego"
    AGUA = "agua"
    AIRE = "aire"
    TIERRA = "tierra"
    LUZ = "luz"
    SOMBRA = "sombra"
    TIEMPO = "tiempo"
    GRAVEDAD = "gravedad"
    REALIDAD = "realidad"


@dataclass
class Hechizo:
    """Un hechizo en el grimorio."""
    id: str
    nombre: str
    descripcion: str
    elemento: str
    costo_mana: int
    dificultad_base: int
    efecto: str
    es_combate: bool = False
    dominio: int = 0  # Práctica acumulada
    nivel_dominio: int = 0
    creador: str = "propio"  # "propio" o nombre del enseñante
    riesgo: str = ""

    def to_dict(self) -> dict:
        return vars(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Hechizo":
        return cls(**d)


@dataclass
class Familiar:
    """Familiar mágico. Único de por vida, ligado al alma."""
    id: str
    nombre: str
    especie: str
    afinidad_origen: str  # La afinidad de la carta que lo hizo compatible
    rareza_potencial: str
    vinculo: int = 0  # Se desarrolla con la práctica compartida
    # Regeneración: si cae en combate, se regenera consumiendo maná del dueño
    regenerando: bool = False
    tiempo_regeneracion_restante: int = 0  # En minutos de juego
    mana_regeneracion: int = 0
    vivo: bool = True
    recuerdos: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return vars(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Familiar":
        return cls(**d)


# --- Hechizos de ejemplo iniciales ---

HECHIZOS_EJEMPLO = {
    "chispa_fuego": Hechizo(
        id="chispa_fuego",
        nombre="Chispa de Fuego",
        descripcion="Genera una pequeña chispa de fuego.",
        elemento="fuego",
        costo_mana=3,
        dificultad_base=8,
        efecto="Enciende una llama menor.",
        es_combate=True,
        riesgo="Quemaduras leves si falla.",
    ),
    "pasarela_hielo": Hechizo(
        id="pasarela_hielo",
        nombre="Pasarela de Hielo",
        descripcion="Congela la superficie de un arroyo para cruzarlo.",
        elemento="agua",
        costo_mana=10,
        dificultad_base=12,
        efecto="Al principio un solo peldaño; con práctica, una pasarela que soporta varios.",
        es_combate=False,
        riesgo="El hielo puede romperse si el dominio es bajo.",
    ),
    "luz_danzante": Hechizo(
        id="luz_dan_zante",
        nombre="Luz Danzante",
        descripcion="Crea una esfera de luz que flota y sigue instrucciones.",
        elemento="luz",
        costo_mana=5,
        dificultad_base=10,
        efecto="Ilumina un área o distrae a alguien.",
        es_combate=False,
    ),
}


def evaluar_creacion_hechizo(character, descripcion_idea: str,
                             elemento: str) -> dict:
    """Evalúa si el personaje puede intentar crear un hechizo.

    Python comprueba qué puede intentar con sus afinidades y dominio actual.
    Retorna: efecto posible, costo de maná, dificultad y riesgo.
    Si supera sus capacidades, propone una versión más sencilla.
    """
    afinidad = character.afinidades_magicas.get(elemento, 0)

    # Nivel de afinidad: 0 (ninguna) a 5 (maestra)
    if afinidad == 0:
        return {
            "posible": False,
            "razon": f"No tienes afinidad con el elemento {elemento}.",
            "sugerencia": "Prueba con un elemento en el que tengas afinidad.",
        }

    # Calcular dificultad según la complejidad percibida de la idea
    # (simplificado: por ahora basado en longitud y palabras clave)
    complejidad = min(5, len(descripcion_idea.split()) // 10 + 1)
    dificultad = 8 + complejidad * 2 - afinidad

    costo_mana = 5 + complejidad * 3

    posible = dificultad <= 10 + afinidad * 2

    resultado = {
        "posible": posible,
        "efecto_posible": f"Un efecto de {elemento} de complejidad {complejidad}/5.",
        "costo_mana": costo_mana,
        "dificultad": max(5, dificultad),
        "riesgo": "Fallo puede causar efectos no deseados del elemento." if complejidad > 2 else "Riesgo mínimo.",
        "afinidad_actual": afinidad,
    }

    if not posible:
        resultado["sugerencia"] = (
            f"La idea supera tu capacidad actual. Podrías intentar una versión más sencilla: "
            f"un efecto básico de {elemento} con costo {max(3, costo_mana // 2)} de maná."
        )
        resultado["version_simplificada"] = {
            "costo_mana": max(3, costo_mana // 2),
            "dificultad": max(5, dificultad - 4),
        }

    return resultado


def crear_hechizo(character, nombre: str, descripcion: str, elemento: str,
                  evaluacion: dict) -> Optional[Hechizo]:
    """Crea un hechizo y lo guarda en el grimorio."""
    if not evaluacion.get("posible"):
        return None

    hechizo_id = f"hechizo_{nombre.lower().replace(' ', '_')}"
    hechizo = Hechizo(
        id=hechizo_id,
        nombre=nombre,
        descripcion=descripcion,
        elemento=elemento,
        costo_mana=evaluacion["costo_mana"],
        dificultad_base=evaluacion["dificultad"],
        efecto=evaluacion["efecto_posible"],
        es_combate="combate" in descripcion.lower() or "atacar" in descripcion.lower(),
        riesgo=evaluacion.get("riesgo", ""),
    )
    character.grimorio[hechizo_id] = hechizo.to_dict()
    return hechizo


def lancer_hechizo(character, hechizo_id: str, rng) -> dict:
    """Lanza un hechizo del grimorio.

    Python valida maná y calcula el resultado una sola vez.
    """
    from rules.dice import tirada_con_rasgos

    hb_data = character.grimorio.get(hechizo_id)
    if not hb_data:
        return {"exito": False, "mensaje": "No conoces ese hechizo."}

    hechizo = Hechizo.from_dict(hb_data)

    if not character.usar_mana(hechizo.costo_mana):
        return {"exito": False, "mensaje": "No tienes suficiente maná."}

    # Tirada de magia
    resultado = tirada_con_rasgos(
        character,
        contexto=f"magia_{hechizo.elemento}",
        atributo="INT",
        dificultad=hechizo.dificultad_base,
        accion=f"Lanzar {hechizo.nombre}",
        riesgo_fallo=hechizo.riesgo,
        rng=rng,
    )

    # Registrar práctica (dominio por uso)
    from progression.domain import registrar_practica
    msg_dominio = registrar_practica(character, hechizo_id)

    # Actualizar dominio en el grimorio
    hb_data = character.grimorio[hechizo_id]
    hb_data["dominio"] = hb_data.get("dominio", 0) + 1

    return {
        "exito": resultado.exito,
        "tirada": resultado.to_dict(),
        "mensaje": (
            f"{'✅' if resultado.exito else '❌'} {hechizo.nombre}: "
            f"{hechizo.efecto if resultado.exito else 'El hechizo falla. ' + hechizo.riesgo}"
        ),
        "dominio": msg_dominio,
    }
