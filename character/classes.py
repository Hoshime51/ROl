"""Clases de personaje con modificadores de atributos y afinidades.

Los atributos finales se calculan automáticamente:
  base (8) + modificador racial + modificador de clase

Cada clase define:
- Modificadores de atributos
- Ventajas y desventajas (texto para mostrar)
- Afinidades mágicas iniciales
- Equipo inicial
- Bonificaciones especiales (vida, maná)
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ClasePersonaje:
    """Definición de una clase de personaje."""
    id: str
    nombre: str
    descripcion: str
    # Modificadores de atributos (se suman a base 8 + racial)
    mods_atributos: dict = field(default_factory=dict)  # ej: {"FUE": 2, "INT": -1}
    # Afinidades mágicas iniciales
    afinidades: dict = field(default_factory=dict)  # ej: {"fuego": 1}
    # Equipo inicial (item_id -> cantidad)
    equipo_inicial: dict = field(default_factory=dict)
    # Bonificaciones
    bonus_vida: int = 0
    bonus_mana: int = 0
    # Texto para mostrar en la UI
    ventajas: list = field(default_factory=list)
    desventajas: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "mods_atributos": self.mods_atributos,
            "afinidades": self.afinidades,
            "ventajas": self.ventajas,
            "desventajas": self.desventajas,
        }


CLASES = {
    "guerrero": ClasePersonaje(
        id="guerrero",
        nombre="Guerrero",
        descripcion="Maestro del combate cuerpo a cuerpo. Aguanta lo que sea necesario.",
        mods_atributos={"FUE": 3, "CON": 2, "INT": -1, "CAR": -1},
        equipo_inicial={"espada_corta": 1, "cota_malla": 1, "pocion_vida": 1},
        bonus_vida=20,
        ventajas=[
            "+3 Fuerza, +2 Constitución",
            "+20 de vida máxima",
            "Espada y cota de malla iniciales",
        ],
        desventajas=[
            "-1 Inteligencia, -1 Carisma",
            "Sin afinidades mágicas",
        ],
    ),
    "mago": ClasePersonaje(
        id="mago",
        nombre="Mago",
        descripcion="Estudioso de las artes arcanas. Frágil pero devastador con magia.",
        mods_atributos={"INT": 3, "SAB": 2, "FUE": -2, "CON": -1},
        afinidades={"fuego": 1, "agua": 1},
        equipo_inicial={"baculo_arcano": 1, "pocion_mana": 2},
        bonus_mana=30,
        ventajas=[
            "+3 Inteligencia, +2 Sabiduría",
            "+30 de maná máximo",
            "Afinidad con fuego y agua",
            "Báculo arcano y pociones de maná",
        ],
        desventajas=[
            "-2 Fuerza, -1 Constitución",
            "Poca vida: dependé de la magia",
        ],
    ),
    "explorador": ClasePersonaje(
        id="explorador",
        nombre="Explorador",
        descripcion="Superviviente de la naturaleza. Rastrea, caza y sobrevive.",
        mods_atributos={"DES": 3, "SAB": 2, "INT": -1},
        afinidades={"aire": 1, "tierra": 1},
        equipo_inicial={"arco_fresno": 1, "botas_exploradora": 1, "racion_viaje": 3},
        bonus_vida=10,
        ventajas=[
            "+3 Destreza, +2 Sabiduría",
            "Afinidad con aire y tierra",
            "Arco, botas de exploradora y raciones",
            "+10 de vida",
        ],
        desventajas=[
            "-1 Inteligencia",
            "Magia limitada",
        ],
    ),
    "picaro": ClasePersonaje(
        id="picaro",
        nombre="Pícaro",
        descripcion="Sombras, cerraduras y bolsillos. Nadie lo ve hasta que es tarde.",
        mods_atributos={"DES": 3, "CAR": 2, "FUE": -1, "CON": -1},
        equipo_inicial={"daga_sombre": 1, "botas_viento": 1, "antorcha": 2},
        ventajas=[
            "+3 Destreza, +2 Carisma",
            "Daga de las sombras y botas del viento",
            "Ventaja natural en sigilo",
        ],
        desventajas=[
            "-1 Fuerza, -1 Constitución",
            "Sin magia",
        ],
    ),
    "clerigo": ClasePersonaje(
        id="clerigo",
        nombre="Clérigo",
        descripcion="Servidor de lo divino. Sana heridas y ahuyenta la oscuridad.",
        mods_atributos={"SAB": 3, "CAR": 2, "FUE": -1, "DES": -1},
        afinidades={"luz": 2},
        equipo_inicial={"pocion_vida": 2, "tunica_magica": 1},
        bonus_mana=20,
        bonus_vida=10,
        ventajas=[
            "+3 Sabiduría, +2 Carisma",
            "Afinidad con luz (nivel 2)",
            "+20 maná, +10 vida",
            "Túnica de tejemagia y pociones",
        ],
        desventajas=[
            "-1 Fuerza, -1 Destreza",
            "Combatir cuerpo a cuerpo no es lo suyo",
        ],
    ),
    "bardo": ClasePersonaje(
        id="bardo",
        nombre="Bardo",
        descripcion="Palabras, música y carisma. Convence donde otros fallan.",
        mods_atributos={"CAR": 3, "DES": 2, "INT": 1, "FUE": -2},
        afinidades={"aire": 1, "luz": 1},
        equipo_inicial={"espada_corta": 1, "racion_viaje": 2},
        bonus_mana=10,
        ventajas=[
            "+3 Carisma, +2 Destreza, +1 Inteligencia",
            "Afinidad con aire y luz",
            "El mejor regateo y persuasión del juego",
            "+10 de maná",
        ],
        desventajas=[
            "-2 Fuerza",
            "Poca vida y defensa",
        ],
    ),
    "aventurero": ClasePersonaje(
        id="aventurero",
        nombre="Aventurero",
        descripcion="Sin especialización. Un poco de todo, maestro de nada. Flexible.",
        mods_atributos={"FUE": 1, "DES": 1, "CON": 1, "INT": 1, "SAB": 1, "CAR": 1},
        afinidades={"fuego": 1},
        equipo_inicial={"espada_corta": 1, "pocion_vida": 1, "antorcha": 1, "racion_viaje": 2},
        bonus_vida=5,
        bonus_mana=5,
        ventajas=[
            "+1 a todos los atributos",
            "Afinidad básica con fuego",
            "Equipo variado para empezar",
            "Balanced: sin grandes debilidades",
        ],
        desventajas=[
            "No sobresale en nada",
        ],
    ),
}


# Modificadores raciales de atributos (se suman a la base)
MODS_RACIALES = {
    "humano": {"FUE": 1, "CAR": 1},           # Versátiles y ambiciosos
    "elfo": {"DES": 2, "INT": 2, "FUE": -2},  # Ágiles y perceptivos, frágiles
    "enano": {"FUE": 2, "CON": 2, "DES": -2}, # Fuertes y resistentes, lentos
    "dragonida": {"FUE": 2, "CON": 2, "CAR": -2},  # Poderosos, intimidantes
    "kitsune": {"DES": 2, "CAR": 2, "CON": -1},    # Ágiles y encantadores
}

# Afinidades raciales innatas
AFINIDADES_RACIALES = {
    "humano": {},
    "elfo": {"luz": 1, "tierra": 1},
    "enano": {"tierra": 1, "fuego": 1},
    "dragonida": {"fuego": 2},
    "kitsune": {"sombra": 1, "aire": 1},
}


def obtener_clase(clase_id: str) -> Optional[ClasePersonaje]:
    return CLASES.get(clase_id)


def listar_clases() -> list:
    return list(CLASES.values())


def calcular_atributos(raza_id: str, clase_id: str) -> dict:
    """Calcula los atributos finales: base 8 + racial + clase."""
    from character.attributes import ATRIBUTOS
    attrs = {a: 8 for a in ATRIBUTOS}

    # Modificador racial
    mods_raza = MODS_RACIALES.get(raza_id, {})
    for attr, val in mods_raza.items():
        attrs[attr] = attrs.get(attr, 8) + val

    # Modificador de clase
    clase = obtener_clase(clase_id)
    if clase:
        for attr, val in clase.mods_atributos.items():
            attrs[attr] = attrs.get(attr, 8) + val

    # Mínimos y máximos
    for attr in attrs:
        attrs[attr] = max(3, min(18, attrs[attr]))

    return attrs


def calcular_afinidades(raza_id: str, clase_id: str) -> dict:
    """Combina las afinidades raciales con las de clase."""
    afinidades = {}

    for elem, val in AFINIDADES_RACIALES.get(raza_id, {}).items():
        afinidades[elem] = afinidades.get(elem, 0) + val

    clase = obtener_clase(clase_id)
    if clase:
        for elem, val in clase.afinidades.items():
            afinidades[elem] = afinidades.get(elem, 0) + val

    # Máximo 3 por elemento
    for elem in afinidades:
        afinidades[elem] = min(3, afinidades[elem])

    return afinidades
