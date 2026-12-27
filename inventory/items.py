"""Definición de objetos.

Cada pieza guarda sus estadísticas propias, bonificaciones y penalizaciones.
La calidad se calcula a partir de sus propiedades.
Una pieza conserva su calidad aunque cambie de dueña.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class TipoItem(Enum):
    ARMA = "arma"
    ARMADURA = "armadura"
    ROPA = "ropa"
    ACCESORIO = "accesorio"
    CONSUMIBLE = "consumible"
    MATERIAL = "material"
    MISION = "mision"
    OTRO = "otro"


class RarezaItem(Enum):
    """La calidad se calcula a partir de las estadísticas."""
    COMUN = "comun"
    POCO_COMUN = "poco_comun"
    RARO = "raro"
    EPICO = "epico"
    LEGENDARIO = "legendario"
    MITICO = "mitico"


NOMBRES_RAREZA_ITEM = {
    RarezaItem.COMUN: "Común",
    RarezaItem.POCO_COMUN: "Poco común",
    RarezaItem.RARO: "Raro",
    RarezaItem.EPICO: "Épico",
    RarezaItem.LEGENDARIO: "Legendario",
    RarezaItem.MITICO: "Mítico",
}


@dataclass
class Item:
    """Definición de un objeto."""
    id: str
    nombre: str
    tipo: TipoItem
    descripcion: str
    peso: float = 0.5  # En kg
    valor: int = 10    # En cobres
    slot: Optional[str] = None  # Para equipable: "arma", "cabeza", "pecho", "anillo", etc.

    # Estadísticas (bonificaciones y penalizaciones)
    stats: dict = field(default_factory=dict)  # ej: {"FUE": 2, "DES": -1}
    efectos_especiales: list = field(default_factory=list)  # ej: [{"contexto": "sigilo", "tipo": "desventaja"}]

    # Para armas
    dano: int = 0
    precision: int = 0
    alcance: str = "cuerpo a cuerpo"  # o "largo"
    costo_energia: int = 0

    # Para armaduras
    defensa_fisica: int = 0
    defensa_magica: int = 0

    # Para consumibles
    efecto_consumible: dict = field(default_factory=dict)  # ej: {"vida": 20} o {"mana": 15}

    # Calidad calculada
    rareza: RarezaItem = RarezaItem.COMUN

    # Para ropa en el armario (equipo estético)
    es_estetica: bool = False
    apariencia_descripcion: str = ""

    def calcular_rareza(self) -> RarezaItem:
        """Calcula la calidad a partir de las propiedades.

        Compara con otras de su categoría. Las penalizaciones reducen la valoración.
        """
        puntaje = 0
        for v in self.stats.values():
            puntaje += v if v > 0 else v  # Las penalizaciones restan
        puntaje += self.dano + self.defensa_fisica + self.defensa_magica
        puntaje -= self.costo_energia  # Penalización

        if puntaje >= 20:
            return RarezaItem.MITICO
        elif puntaje >= 15:
            return RarezaItem.LEGENDARIO
        elif puntaje >= 10:
            return RarezaItem.EPICO
        elif puntaje >= 6:
            return RarezaItem.RARO
        elif puntaje >= 3:
            return RarezaItem.POCO_COMUN
        return RarezaItem.COMUN

    def to_dict(self) -> dict:
        d = {
            "id": self.id, "nombre": self.nombre, "tipo": self.tipo.value,
            "descripcion": self.descripcion, "peso": self.peso, "valor": self.valor,
            "slot": self.slot, "stats": self.stats,
            "efectos_especiales": self.efectos_especiales,
            "dano": self.dano, "precision": self.precision,
            "alcance": self.alcance, "costo_energia": self.costo_energia,
            "defensa_fisica": self.defensa_fisica, "defensa_magica": self.defensa_magica,
            "efecto_consumible": self.efecto_consumible,
            "rareza": self.rareza.value,
            "es_estetica": self.es_estetica,
            "apariencia_descripcion": self.apariencia_descripcion,
        }
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Item":
        d = d.copy()
        d["tipo"] = TipoItem(d["tipo"])
        d["rareza"] = RarezaItem(d.get("rareza", "comun"))
        return cls(**d)


# --- Catálogo inicial de objetos ---

ITEMS_INICIALES = {
    "espada_corta": Item(
        id="espada_corta", nombre="Espada corta", tipo=TipoItem.ARMA,
        descripcion="Una espada corta confiable.",
        peso=1.5, valor=50, slot="arma",
        dano=6, precision=2, costo_energia=2,
        stats={"FUE": 1},
    ),
    "espada_guardia": Item(
        id="espada_guardia", nombre="Espada de la guardia", tipo=TipoItem.ARMA,
        descripcion="Espada de los guardias municipales. Pesada pero poderosa.",
        peso=2.0, valor=200, slot="arma",
        dano=10, precision=1, costo_energia=4,
        stats={"FUE": 2, "DES": -1},
    ),
    "arco_fresno": Item(
        id="arco_fresno", nombre="Arco de fresno", tipo=TipoItem.ARMA,
        descripcion="Arco flexible de madera de fresno.",
        peso=1.0, valor=120, slot="arma",
        dano=5, precision=3, alcance="largo",
        stats={"DES": 2},
        efectos_especiales=[
            {"contexto": "ataque_largo", "tipo": "bonificador", "valor": 2},
            {"contexto": "ataque_cercano", "tipo": "bonificador", "valor": -1},
        ],
    ),
    "cota_malla": Item(
        id="cota_malla", nombre="Cota de malla", tipo=TipoItem.ARMADURA,
        descripcion="Armadura de anillas metálicas. Ruidosa.",
        peso=8.0, valor=150, slot="pecho",
        defensa_fisica=6, defensa_magica=2,
        stats={"DES": -1},
        efectos_especiales=[
            {"contexto": "sigilo", "tipo": "desventaja"},
        ],
    ),
    "vestido_azul": Item(
        id="vestido_azul", nombre="Vestido azul", tipo=TipoItem.ROPA,
        descripcion="Un vestido azul de tela fina.",
        peso=0.5, valor=30, slot="pecho",
        es_estetica=True,
        apariencia_descripcion="vestido azul de tela fina",
    ),
    "capa_verde": Item(
        id="capa_verde", nombre="Capa verde", tipo=TipoItem.ROPA,
        descripcion="Capa de viaje color verde bosque.",
        peso=0.8, valor=25, slot="capa",
        es_estetica=True,
        apariencia_descripcion="capa verde de viaje",
    ),
    "camisa_lino": Item(
        id="camisa_lino", nombre="Camisa de lino", tipo=TipoItem.ROPA,
        descripcion="Camisa fresca de lino.",
        peso=0.3, valor=15, slot="pecho",
        es_estetica=True,
        apariencia_descripcion="camisa de lino clara",
    ),
    "anillo_azahar": Item(
        id="anillo_azahar", nombre="Anillo del azahar", tipo=TipoItem.ACCESORIO,
        descripcion="Anillo con una flor de azahar grabada.",
        peso=0.05, valor=300, slot="anillo",
        stats={"LCK": 2, "INT": 0},
        efectos_especiales=[
            {"contexto": "despertar_rareza", "tipo": "bonificador", "valor": 2},
        ],
        # Penalización: -5 de maná máximo (se aplica en el cálculo)
    ),
    "collar_escarcha": Item(
        id="collar_escarcha", nombre="Collar de escarcha", tipo=TipoItem.ACCESORIO,
        descripcion="Collar de cristal que nunca se derrite.",
        peso=0.1, valor=250, slot="cuello",
        efectos_especiales=[
            {"contexto": "magia_hielo", "tipo": "bonificador", "valor": 2},
            {"contexto": "magia_fuego", "tipo": "bonificador", "valor": -1},
        ],
    ),
    "botas_exploradora": Item(
        id="botas_exploradora", nombre="Botas de exploradora", tipo=TipoItem.ARMADURA,
        descripcion="Botas resistentes para teren difficile.",
        peso=1.0, valor=80, slot="pies",
        defensa_fisica=1,
        efectos_especiales=[
            {"contexto": "terreno_dificil", "tipo": "ventaja"},
            {"contexto": "sigilo", "tipo": "bonificador", "valor": -1},
        ],
    ),
    "pocion_vida": Item(
        id="pocion_vida", nombre="Poción de vida", tipo=TipoItem.CONSUMIBLE,
        descripcion="Restaura 30 puntos de vida.",
        peso=0.2, valor=40,
        efecto_consumible={"vida": 30},
    ),
    "pocion_mana": Item(
        id="pocion_mana", nombre="Poción de maná", tipo=TipoItem.CONSUMIBLE,
        descripcion="Restaura 25 puntos de maná.",
        peso=0.2, valor=45,
        efecto_consumible={"mana": 25},
    ),
    "pan": Item(
        id="pan", nombre="Pan", tipo=TipoItem.CONSUMIBLE,
        descripcion="Pan fresco del día.",
        peso=0.3, valor=5,
        efecto_consumible={"saciedad": 30},
    ),
    "antorcha": Item(
        id="antorcha", nombre="Antorcha", tipo=TipoItem.OTRO,
        descripcion="Ilumina la oscuridad.",
        peso=0.5, valor=2,
    ),
    # --- Armas avanzadas ---
    "espada_largahoja": Item(
        id="espada_largahoja", nombre="Espada largahoja", tipo=TipoItem.ARMA,
        descripcion="Hoja larga yafilada, forjada para caballeros.",
        peso=2.2, valor=500, slot="arma",
        dano=14, precision=3, costo_energia=3,
        stats={"FUE": 2, "DES": 1},
    ),
    "arco_largo": Item(
        id="arco_largo", nombre="Arco largo de tejo", tipo=TipoItem.ARMA,
        descripcion="Arco de gran alcance usado por los exploradores élficos.",
        peso=1.2, valor=400, slot="arma",
        dano=8, precision=5, alcance="largo",
        stats={"DES": 3},
        efectos_especiales=[
            {"contexto": "ataque_largo", "tipo": "bonificador", "valor": 3},
        ],
    ),
    "baculo_arcano": Item(
        id="baculo_arcano", nombre="Báculo arcano", tipo=TipoItem.ARMA,
        descripcion="Báculo de madera antigua con un cristal en la punta.",
        peso=1.0, valor=350, slot="arma",
        dano=4, precision=1,
        stats={"INT": 3, "SAB": 1},
        efectos_especiales=[
            {"contexto": "magia", "tipo": "bonificador", "valor": 2},
        ],
    ),
    "daga_sombre": Item(
        id="daga_sombre", nombre="Daga de las sombras", tipo=TipoItem.ARMA,
        descripcion="Hoja curva que parece absorber la luz.",
        peso=0.5, valor=450, slot="arma",
        dano=9, precision=4, costo_energia=1,
        stats={"DES": 2},
        efectos_especiales=[
            {"contexto": "sigilo", "tipo": "ventaja"},
            {"contexto": "ataque_sorpresa", "tipo": "bonificador", "valor": 4},
        ],
    ),
    # --- Armaduras avanzadas ---
    "armadura_placas": Item(
        id="armadura_placas", nombre="Armadura de placas", tipo=TipoItem.ARMADURA,
        descripcion="Placas de acero pulido. Máxima protección, mínimo sigilo.",
        peso=15.0, valor=800, slot="pecho",
        defensa_fisica=12, defensa_magica=4,
        stats={"FUE": 1, "DES": -2},
        efectos_especiales=[
            {"contexto": "sigilo", "tipo": "desventaja"},
        ],
    ),
    "tunica_magica": Item(
        id="tunica_magica", nombre="Túnica de tejemagia", tipo=TipoItem.ARMADURA,
        descripcion="Túnica entretejida con hilos arcanos que absorben magia.",
        peso=1.5, valor=600, slot="pecho",
        defensa_fisica=2, defensa_magica=10,
        stats={"INT": 2, "SAB": 2},
    ),
    "casco_guardia": Item(
        id="casco_guardia", nombre="Casco de la guardia", tipo=TipoItem.ARMADURA,
        descripcion="Casco de acero con la insignia de Valdeluz.",
        peso=2.0, valor=200, slot="cabeza",
        defensa_fisica=4, defensa_magica=1,
        stats={"CON": 1},
    ),
    # --- Accesorios ---
    "amuleto_vida": Item(
        id="amuleto_vida", nombre="Amuleto de vitalidad", tipo=TipoItem.ACCESORIO,
        descripcion="Piedra verde que late como un corazón.",
        peso=0.1, valor=500, slot="cuello",
        stats={"CON": 3},
    ),
    "anillo_sabiduria": Item(
        id="anillo_sabiduria", nombre="Anillo del sabio", tipo=TipoItem.ACCESORIO,
        descripcion="Anillo de plata con runas élficas.",
        peso=0.05, valor=550, slot="anillo",
        stats={"INT": 2, "SAB": 2},
    ),
    "botas_viento": Item(
        id="botas_viento", nombre="Botas del viento", tipo=TipoItem.ARMADURA,
        descripcion="Botas livianas que parecen no tocar el suelo.",
        peso=0.8, valor=400, slot="pies",
        defensa_fisica=2,
        stats={"DES": 3},
        efectos_especiales=[
            {"contexto": "huir", "tipo": "bonificador", "valor": 3},
            {"contexto": "sigilo", "tipo": "ventaja"},
        ],
    ),
    # --- Consumibles ---
    "pocion_vida_grande": Item(
        id="pocion_vida_grande", nombre="Poción de vida mayor", tipo=TipoItem.CONSUMIBLE,
        descripcion="Restaura 60 puntos de vida.",
        peso=0.3, valor=100,
        efecto_consumible={"vida": 60},
    ),
    "pocion_mana_grande": Item(
        id="pocion_mana_grande", nombre="Poción de maná mayor", tipo=TipoItem.CONSUMIBLE,
        descripcion="Restaura 50 puntos de maná.",
        peso=0.3, valor=110,
        efecto_consumible={"mana": 50},
    ),
    "elixir_energia": Item(
        id="elixir_energia", nombre="Elixir de energía", tipo=TipoItem.CONSUMIBLE,
        descripcion="Restaura 50 puntos de energía.",
        peso=0.2, valor=60,
        efecto_consumible={"energia": 50},
    ),
    "racion_viaje": Item(
        id="racion_viaje", nombre="Ración de viaje", tipo=TipoItem.CONSUMIBLE,
        descripcion="Comida seca que dura días. Nutritiva pero insípida.",
        peso=0.5, valor=15,
        efecto_consumible={"saciedad": 50},
    ),
    # --- Materiales ---
    "mineral_hierro": Item(
        id="mineral_hierro", nombre="Mineral de hierro", tipo=TipoItem.MATERIAL,
        descripcion="Mineral crudo para forjar.",
        peso=2.0, valor=20,
    ),
    "esencia_magica": Item(
        id="esencia_magica", nombre="Esencia mágica", tipo=TipoItem.MATERIAL,
        descripcion="Cristal con magia residual. Usado en alquimia.",
        peso=0.1, valor=80,
    ),
    "piel_lobo": Item(
        id="piel_lobo", nombre="Piel de lobo", tipo=TipoItem.MATERIAL,
        descripcion="Piel gruesa de lobo. Sirve para peletería.",
        peso=1.5, valor=35,
    ),
}


def obtener_item(item_id: str) -> Optional[Item]:
    return ITEMS_INICIALES.get(item_id)
