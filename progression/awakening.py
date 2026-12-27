"""Evento de especialización «El Despertar».

- Todas las historias incluyen al menos un Despertar (el primero garantizado).
- Se revelan CINCO cartas y se elige UNA.
- Seis rarezas: Común, Poco común, Raro, Épico, Legendario, Mítico.
- Python genera y GUARDA las opciones antes de mostrarlas (recargar no cambia el resultado).
- La Suerte (LCK) influye ligeramente en las probabilidades de rareza.
- Los NPC también despiertan y pueden superar a la protagonista.
- La rareza no impone techo absoluto: la práctica y creatividad pueden superarla.
"""

import random
from dataclasses import dataclass, field
from typing import Optional, List
from enum import Enum


class Rareza(Enum):
    COMUN = "comun"
    POCO_COMUN = "poco_comun"
    RARO = "raro"
    EPICO = "epico"
    LEGENDARIO = "legendario"
    MITICO = "mitico"


NOMBRES_RAREZA = {
    Rareza.COMUN: "Común",
    Rareza.POCO_COMUN: "Poco común",
    Rareza.RARO: "Raro",
    Rareza.EPICO: "Épico",
    Rareza.LEGENDARIO: "Legendario",
    Rareza.MITICO: "Mítico",
}

# Probabilidades base por rareza (provisional, pendiente de equilibrar)
# Deben sumar 100%
PROBABILIDADES_BASE = {
    Rareza.COMUN: 50.0,
    Rareza.POCO_COMUN: 25.0,
    Rareza.RARO: 13.0,
    Rareza.EPICO: 7.0,
    Rareza.LEGENDARIO: 4.0,
    Rareza.MITICO: 1.0,
}

# Ajuste por punto de Suerte (provisional)
# La suerte desplaza probabilidad hacia rarezas mayores
AJUSTE_SUERTE_POR_PUNTO = 0.5  # % por punto de LCK por encima de 10


@dataclass
class CartaDespertar:
    """Una carta de habilidad del Despertar."""
    id: str
    nombre: str
    rareza: Rareza
    tipo: str  # magia, espada, otra disciplina
    efecto: str
    costo_mana: int
    descripcion: str
    ejemplo_dominio: str  # Lo que permite hacer al dominarla
    afinidad_elemento: Optional[str] = None  # Para magia, orienta el familiar compatible

    def to_dict(self) -> dict:
        d = vars(self).copy()
        d["rareza"] = self.rareza.value
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "CartaDespertar":
        d = d.copy()
        d["rareza"] = Rareza(d["rareza"])
        return cls(**d)


@dataclass
class Despertar:
    """Un evento de Despertar con 5 cartas generadas y guardadas."""
    id: str
    fecha_generacion: str
    contexto: str  # ej: "academia_ceremonia", "durmiendo_bajo_estrellas"
    cartas: list = field(default_factory=list)  # list[CartaDespertar], exactamente 5
    eleccion_realizada: bool = False
    carta_elegida_id: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "fecha_generacion": self.fecha_generacion,
            "contexto": self.contexto,
            "cartas": [c.to_dict() for c in self.cartas],
            "eleccion_realizada": self.eleccion_realizada,
            "carta_elegida_id": self.carta_elegida_id,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Despertar":
        return cls(
            id=d["id"],
            fecha_generacion=d["fecha_generacion"],
            contexto=d["contexto"],
            cartas=[CartaDespertar.from_dict(c) for c in d["cartas"]],
            eleccion_realizada=d["eleccion_realizada"],
            carta_elegida_id=d.get("carta_elegida_id"),
        )


# --- Catálogo de habilidades por rareza (ejemplos de referencia) ---

CATALOGO_HABILIDADES = {
    Rareza.COMUN: [
        {"nombre": "Control de Fuego", "tipo": "magia", "elemento": "fuego",
         "efecto": "Controla uno de los cuatro elementos básicos: fuego.",
         "costo_mana": 5, "ejemplo": "Encender una fogata o calentar una habitación."},
        {"nombre": "Control de Agua", "tipo": "magia", "elemento": "agua",
         "efecto": "Controla el agua.",
         "costo_mana": 5, "ejemplo": "Crear una pequeña corriente o purificar agua."},
        {"nombre": "Control de Aire", "tipo": "magia", "elemento": "aire",
         "efecto": "Controla el aire.",
         "costo_mana": 5, "ejemplo": "Generar una ráfaga para apagar velas."},
        {"nombre": "Control de Tierra", "tipo": "magia", "elemento": "tierra",
         "efecto": "Controla la tierra.",
         "costo_mana": 5, "ejemplo": "Mover piedras pequeñas o-enderezar una maceta."},
        {"nombre": "Desviar Estocada", "tipo": "espada",
         "efecto": "Desvía una estocada con la hoja.",
         "costo_mana": 0, "ejemplo": "Desviar un ataque directo con precisión."},
    ],
    Rareza.POCO_COMUN: [
        {"nombre": "Nube de Vapor", "tipo": "magia", "elemento": "agua+fuego",
         "efecto": "Combina agua y fuego para crear una nube de vapor.",
         "costo_mana": 12, "ejemplo": "Ocultar un pasillo o revelar enemigos invisible."},
        {"nombre": "Desvío Encadenado", "tipo": "espada",
         "efecto": "Encadena un desvío y una respuesta en el mismo movimiento.",
         "costo_mana": 0, "ejemplo": "Desviar y contraatacar sin perder el ritmo."},
    ],
    Rareza.RARO: [
        {"nombre": "Red de Hielo", "tipo": "magia", "elemento": "agua+aire",
         "efecto": "Convierte la niebla en una red de hielo que inmoviliza.",
         "costo_mana": 20, "ejemplo": "Inmovilizar a un grupo de enemigos."},
        {"nombre": "Corte de Aire", "tipo": "espada",
         "efecto": "Lanza un corte de aire a distancia.",
         "costo_mana": 0, "ejemplo": "Atacar a un enemigo lejos sin acercarse."},
    ],
    Rareza.EPICO: [
        {"nombre": "Tormenta Dirigida", "tipo": "magia", "elemento": "aire+agua",
         "efecto": "Invoca una tormenta y dirige cada rayo.",
         "costo_mana": 35, "ejemplo": "Castigar a múltiples enemigos con precisión."},
        {"nombre": "Corta Proyectiles", "tipo": "espada",
         "efecto": "Corta todos los proyectiles de una descarga.",
         "costo_mana": 0, "ejemplo": "Defenderse de una lluvia de flechas."},
    ],
    Rareza.LEGENDARIO: [
        {"nombre": "Clima Regional", "tipo": "magia", "elemento": "todos",
         "efecto": "Cambia el clima de una región durante una estación.",
         "costo_mana": 60, "ejemplo": "Terminar una sequía o provocar una nevada."},
        {"nombre": "Parte Barreras", "tipo": "espada",
         "efecto": "Parte la barrera mágica que protege una ciudad.",
         "costo_mana": 0, "ejemplo": "Abrir paso a través de un muro mágico."},
    ],
    Rareza.MITICO: [
        {"nombre": "Inversión de Gravedad", "tipo": "magia", "elemento": "realidad",
         "efecto": "Invierte la gravedad en un área.",
         "costo_mana": 80, "ejemplo": "Hacer caer a los enemigos al techo."},
        {"nombre": "Alteración Temporal", "tipo": "magia", "elemento": "tiempo",
         "efecto": "Altera el curso del tiempo localmente.",
         "costo_mana": 100, "ejemplo": "Repetir los últimos segundos de un combate."},
        {"nombre": "Plegar Espacio", "tipo": "espada",
         "efecto": "Pliega el espacio para que la hoja alcance un punto lejano.",
         "costo_mana": 0, "ejemplo": "Golpear a alguien al otro lado de una sala."},
    ],
}


def calcular_probabilidades(suerte: int) -> dict:
    """Calcula las probabilidades de rareza ajustadas por Suerte.

    La Suerte solo influye en el Despertar. Las probabilidades suman 100%.
    """
    probs = PROBABILIDADES_BASE.copy()

    # Ajuste por suerte: cada punto por encima de 10 desplaza 0.5% hacia rarezas mayores
    ajuste = max(0, (suerte - 10)) * AJUSTE_SUERTE_POR_PUNTO
    if ajuste > 0:
        # Quitar de común y dar a las mayores
        traspaso = min(ajuste, probs[Rareza.COMUN] * 0.5)
        probs[Rareza.COMUN] -= traspaso
        # Distribuir entre las 3 mayores
        for r in [Rareza.EPICO, Rareza.LEGENDARIO, Rareza.MITICO]:
            probs[r] += traspaso / 3

    # Asegurar que sumen 100
    total = sum(probs.values())
    for r in probs:
        probs[r] = probs[r] / total * 100

    return probs


def sortear_rareza(suerte: int, rng: random.Random) -> Rareza:
    """Sortea una rareza según las probabilidades ajustadas por Suerte."""
    probs = calcular_probabilidades(suerte)
    tirada = rng.uniform(0, 100)
    acumulado = 0.0
    for rareza, prob in probs.items():
        acumulado += prob
        if tirada <= acumulado:
            return rareza
    return Rareza.COMUN


def generar_despertar(despertar_id: str, fecha: str, contexto: str,
                      suerte: int, rng: Optional[random.Random] = None) -> Despertar:
    """Genera y guarda las 5 cartas de un Despertar.

    Se guardan ANTES de mostrarlas para que recargar no cambie el resultado.
    Cambiarse de anillo después de ver las opciones NO vuelve a sortearlas.
    """
    if rng is None:
        rng = random.Random()

    cartas = []
    usados = set()
    for i in range(5):
        rareza = sortear_rareza(suerte, rng)
        catalogo = CATALOGO_HABILIDADES.get(rareza, CATALOGO_HABILIDADES[Rareza.COMUN])

        # Evitar duplicados
        intentos = 0
        while intentos < 10:
            plantilla = rng.choice(catalogo)
            clave = plantilla["nombre"]
            if clave not in usados:
                usados.add(clave)
                break
            intentos += 1

        carta = CartaDespertar(
            id=f"{despertar_id}_carta_{i}",
            nombre=plantilla["nombre"],
            rareza=rareza,
            tipo=plantilla["tipo"],
            efecto=plantilla["efecto"],
            costo_mana=plantilla.get("costo_mana", 0),
            descripcion=plantilla["efecto"],
            ejemplo_dominio=plantilla.get("ejemplo", ""),
            afinidad_elemento=plantilla.get("elemento"),
        )
        cartas.append(carta)

    return Despertar(
        id=despertar_id,
        fecha_generacion=fecha,
        contexto=contexto,
        cartas=cartas,
    )


def elegir_carta(despertar: Despertar, carta_id: str, character) -> Optional[str]:
    """Registra la elección de una carta y la agrega al personaje.

    Retorna mensaje de confirmación o None si hay error.
    """
    if despertar.eleccion_realizada:
        return None

    carta = next((c for c in despertar.cartas if c.id == carta_id), None)
    if not carta:
        return None

    despertar.eleccion_realizada = True
    despertar.carta_elegida_id = carta_id

    # Agregar habilidad al personaje con su propio nivel de dominio
    from progression.domain import DominioHabilidad
    dominio = DominioHabilidad(
        habilidad_id=carta.id,
        nombre=carta.nombre,
        rareza=carta.rareza.value,
        tipo=carta.tipo,
        practica=0,
        nivel_dominio=0,
    )
    character.habilidades[carta.id] = dominio.to_dict()
    character.despertares_realizados += 1
    if not character.primer_despertar_realizado:
        character.primer_despertar_realizado = True

    # La afinidad de la carta orienta qué familiar puede vincularse
    if carta.afinidad_elemento and carta.tipo == "magia":
        current = character.afinidades_magicas.get(carta.afinidad_elemento, 0)
        character.afinidades_magicas[carta.afinidad_elemento] = max(current, 1)

    return f"✨ Elegiste «{carta.nombre}» ({NOMBRES_RAREZA[carta.rareza]}). ¡Comienza tu dominio!"
