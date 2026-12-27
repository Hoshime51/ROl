"""Razas jugables con condiciones de origen.

- Todas las razas están disponibles desde la creación.
- Las más poderosas están vinculadas a un lugar o acontecimiento y tienen desventajas.
- El mundo generado debe incluir ese vínculo desde el inicio.
- Durante la partida se puede cambiar de raza (transformación) o evolucionar dentro de la misma.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class CondicionOrigen(Enum):
    """Tipo de vínculo de la raza con el mundo."""
    NINGUNA = "ninguna"
    LUGAR = "lugar"           # Requiere nacer/vivir en un lugar concreto
    ACONTECIMIENTO = "acontecimiento"  # Depende de un evento
    AMBOS = "ambos"


@dataclass
class CapacidadRacial:
    """Una capacidad innata de la raza."""
    nombre: str
    descripcion: str
    efecto: dict = field(default_factory=dict)  # ej: {"tipo": "resistencia", "elemento": "fuego", "valor": 0.5}


@dataclass
class DesventajaRacial:
    """Una desventaja innata de la raza."""
    nombre: str
    descripcion: str
    efecto: dict = field(default_factory=dict)  # ej: {"tipo": "penalizacion", "contexto": "frio", "valor": -2}


@dataclass
class Raza:
    """Definición de una raza jugable."""
    id: str
    nombre: str
    descripcion: str
    condicion_origen: CondicionOrigen = CondicionOrigen.NINGUNA
    lugar_origen: Optional[str] = None       # Si requiere lugar concreto
    acontecimiento_origen: Optional[str] = None  # Si depende de evento
    capacidades: list = field(default_factory=list)   # list[CapacidadRacial]
    desventajas: list = field(default_factory=list)   # list[DesventajaRacial]
    esperanza_vida: int = 80                  # Años base
    ritmo_envejecimiento: float = 1.0         # 1.0 = normal

    # Si las desventajas innatas cuentan para el presupuesto de rasgos (por decidir)
    desventajas_cuentan_puntos: bool = False

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "condicion_origen": self.condicion_origen.value,
            "lugar_origen": self.lugar_origen,
            "acontecimiento_origen": self.acontecimiento_origen,
            "capacidades": [vars(c) for c in self.capacidades],
            "desventajas": [vars(d) for d in self.desventajas],
            "esperanza_vida": self.esperanza_vida,
            "ritmo_envejecimiento": self.ritmo_envejecimiento,
            "desventajas_cuentan_puntos": self.desventajas_cuentan_puntos,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Raza":
        return cls(
            id=d["id"],
            nombre=d["nombre"],
            descripcion=d["descripcion"],
            condicion_origen=CondicionOrigen(d.get("condicion_origen", "ninguna")),
            lugar_origen=d.get("lugar_origen"),
            acontecimiento_origen=d.get("acontecimiento_origen"),
            capacidades=[CapacidadRacial(**c) for c in d.get("capacidades", [])],
            desventajas=[DesventajaRacial(**desv) for desv in d.get("desventajas", [])],
            esperanza_vida=d.get("esperanza_vida", 80),
            ritmo_envejecimiento=d.get("ritmo_envejecimiento", 1.0),
            desventajas_cuentan_puntos=d.get("desventajas_cuentan_puntos", False),
        )


@dataclass
class HistorialTransformacion:
    """Registra un cambio de raza durante la partida."""
    fecha: str
    raza_anterior: str
    raza_nueva: str
    razon: str
    capacidades_conservadas: list = field(default_factory=list)
    capacidades_perdidas: list = field(default_factory=list)
    capacidades_nuevas: list = field(default_factory=list)
    debilidades_conservadas: list = field(default_factory=list)
    debilidades_perdidas: list = field(default_factory=list)
    debilidades_nuevas: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return vars(self)

    @classmethod
    def from_dict(cls, d: dict) -> "HistorialTransformacion":
        return cls(**d)


# --- Catálogo de razas inicial (provisional, ampliable en data/races.json) ---

RAZAS_INICIALES = {
    "humano": Raza(
        id="humano",
        nombre="Humano",
        descripcion="Versátiles y ambiciosos. Sin capacidades innatas ni desventajas raciales.",
        esperanza_vida=80,
        ritmo_envejecimiento=1.0,
    ),
    "elfo": Raza(
        id="elfo",
        nombre="Elfo",
        descripcion="Longevos y perciptivos, vinculados a los bosques antigua.",
        condicion_origen=CondicionOrigen.LUGAR,
        lugar_origen="bosque_ancestral",
        capacidades=[
            CapacidadRacial("Visión nocturna", "Ves en la oscuridad sin penalización.",
                            {"tipo": "especial", "contexto": "vision_nocturna"}),
            CapacidadRacial("Sentidos agudos", "Ventaja al detectar presencias.",
                            {"tipo": "ventaja", "contexto": "detectar_presencia"}),
        ],
        desventajas=[
            DesventajaRacial("Fragilidad física", "-2 a tiradas de Fuerza.",
                             {"tipo": "bonificador", "contexto": "fuerza", "valor": -2}),
        ],
        esperanza_vida=400,
        ritmo_envejecimiento=0.2,
    ),
    "enano": Raza(
        id="enano",
        nombre="Enano",
        descripcion="Resistentes y artesanos, vinculados a las montañas.",
        condicion_origen=CondicionOrigen.LUGAR,
        lugar_origen="montanas",
        capacidades=[
            CapacidadRacial("Resistencia al veneno", "Ventaja contra venenos.",
                            {"tipo": "ventaja", "contexto": "resistir_veneno"}),
            CapacidadRacial("Oficio de la piedra", "+2 en trabajos de cantería y herrería.",
                            {"tipo": "bonificador", "contexto": "oficio_piedra", "valor": 2}),
        ],
        desventajas=[
            DesventajaRacial(" Baja estatura", "-1 al alcanzar objetos en alto.",
                             {"tipo": "bonificador", "contexto": "alcance", "valor": -1}),
        ],
        esperanza_vida=250,
        ritmo_envejecimiento=0.4,
    ),
    "dragonida": Raza(
        id="dragonida",
        nombre="Dragonida",
        descripcion="Humanoides dracónicos con afinidad elemental. Poderosos pero con desventajas.",
        condicion_origen=CondicionOrigen.AMBOS,
        lugar_origen="caldera_volcanica",
        acontecimiento_origen="eclosion_durante_eclipse",
        capacidades=[
            CapacidadRacial("Resistencia ígnea", "Resiste el fuego y puede exhalarlo.",
                            {"tipo": "resistencia", "elemento": "fuego", "valor": 0.5}),
            CapacidadRacial("Aliento de fuego", "Exhala fuego en combate.",
                            {"tipo": "activa", "contexto": "combate", "costo_mana": 15}),
        ],
        desventajas=[
            DesventajaRacial("Vulnerabilidad al frío", "El frío intenso consume energía adicional.",
                             {"tipo": "penalizacion", "contexto": "frio", "valor": -2}),
            DesventajaRacial("Maná lento lejos del calor", "Recupera maná más despacio lejos de fuentes volcánicas.",
                             {"tipo": "penalizacion", "contexto": "regen_mana_frio", "valor": -0.5}),
        ],
        esperanza_vida=150,
        ritmo_envejecimiento=0.7,
    ),
    "kitsune": Raza(
        id="kitsune",
        nombre="Kitsune",
        descripcion="Espíritus zorro con magia innata. Pueden desarrollar nuevas colas con el poder.",
        condicion_origen=CondicionOrigen.ACONTECIMIENTO,
        acontecimiento_origen="pacto_espiritual",
        capacidades=[
            CapacidadRacial("Magia innata", "+2 a tiradas de magia.",
                            {"tipo": "bonificador", "contexto": "magia", "valor": 2}),
            CapacidadRacial("Engaño", "Ventaja al engañar o ilusionar.",
                            {"tipo": "ventaja", "contexto": "engaño"}),
        ],
        desventajas=[
            DesventajaRacial("Dependencia espiritual", "Necesita interactuar con lo espiritual regularmente.",
                             {"tipo": "penalizacion", "contexto": "aislamiento_espiritual", "valor": -1}),
        ],
        esperanza_vida=200,
        ritmo_envejecimiento=0.5,
        # Las kitsune pueden evolucionar: desarrollar nuevas colas
    ),
}


def obtener_raza(raza_id: str) -> Optional[Raza]:
    return RAZAS_INICIALES.get(raza_id)


def listar_razas() -> list:
    return list(RAZAS_INICIALES.values())
