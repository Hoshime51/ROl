"""Mapa prediseñado del mundo físico.

- Tres continentes, entre 15 y 25 reinos (cantidad exacta por definir).
- Cada partida arranca con los MISMOS continentes, reinos, ciudades, pueblos,
  rutas, ruinas y mazmorras en los MISMOS lugares.
- Los habitantes y las historias pueden variar.
- Los cambios durante la aventura quedan guardados EN ESA PARTIDA.
  (Ej: si una guerra destruye un puente, el camino queda cortado hasta que se repare.
  Al empezar otra partida, el puente vuelve a estar intacto.)
- Descubrimiento progresivo: al comenzar, el mapa muestra lo que el personaje
  conoce por su origen, educación y experiencia.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class TipoLocation(Enum):
    CONTINENTE = "continente"
    REINO = "reino"
    CIUDAD = "ciudad"
    PUEBLO = "pueblo"
    RUTA = "ruta"
    RUINA = "ruina"
    MAZMORRA = "mazmorra"
    INTERIOR = "interior"  # Interior de un edificio
    PORTAL = "portal"      # Conexión entre planos


class Plano(Enum):
    FISICO = "fisico"
    CELESTIAL = "celestial"
    DEMONIACO = "demoniaco"
    ESPIRITUAL = "espiritual"


@dataclass
class Ubicacion:
    """Una ubicación en el mundo."""
    id: str
    nombre: str
    tipo: TipoLocation
    descripcion: str
    plano: Plano = Plano.FISICO

    # Jerarquía
    padre_id: Optional[str] = None  # ej: una ciudad dentro de un reino
    continente_id: Optional[str] = None
    reino_id: Optional[str] = None

    # Conexiones (rutas)
    conexiones: list = field(default_factory=list)  # ids de ubicaciones conectadas

    # Interiores (para exploración por zonas)
    interiores: list = field(default_factory=list)  # ids de ubicaciones interior

    # Estado dinámico de la partida
    descubierta: bool = False
    cambios_partida: dict = field(default_factory=dict)  # ej: {"puente_destruido": True}

    # Peligro (dificultad propia del mundo, NO escala con el nivel)
    nivel_peligro: int = 1
    enemigos: list = field(default_factory=list)
    zona_segura: bool = False  # True = no hay combates aleatorios (ciudades, interiores)

    # Servicios disponibles
    servicios: list = field(default_factory=list)  # ej: ["posada", "tienda", "banco", "gremio"]

    # Horario de comercios (hora apertura, hora cierre)
    horarios: dict = field(default_factory=dict)  # ej: {"tienda": {"abre": 8, "cierra": 18}}

    def to_dict(self) -> dict:
        return {
            "id": self.id, "nombre": self.nombre, "tipo": self.tipo.value,
            "descripcion": self.descripcion, "plano": self.plano.value,
            "padre_id": self.padre_id, "continente_id": self.continente_id,
            "reino_id": self.reino_id, "conexiones": self.conexiones,
            "interiores": self.interiores, "descubierta": self.descubierta,
            "cambios_partida": self.cambios_partida,
            "nivel_peligro": self.nivel_peligro, "enemigos": self.enemigos,
            "zona_segura": self.zona_segura,
            "servicios": self.servicios, "horarios": self.horarios,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Ubicacion":
        d = d.copy()
        d["tipo"] = TipoLocation(d["tipo"])
        d["plano"] = Plano(d.get("plano", "fisico"))
        return cls(**d)


# --- Mapa inicial (provisional: una región pequeña para probar) ---
# El mapa completo de 3 continentes y 15-25 reinos se diseña aparte.

MAPA_INICIAL = {
    # Continente
    "continente_aurelia": Ubicacion(
        id="continente_aurelia",
        nombre="Aurelia",
        tipo=TipoLocation.CONTINENTE,
        descripcion="El continente central, cuna de los reinos más antiguos.",
        descubierta=True,
    ),
    # Reino
    "reino_valdeluz": Ubicacion(
        id="reino_valdeluz",
        nombre="Valdeluz",
        tipo=TipoLocation.REINO,
        descripcion="Reino de luz y magia, gobernado desde la ciudad homónima.",
        padre_id="continente_aurelia",
        continente_id="continente_aurelia",
        descubierta=True,
    ),
    # Ciudad principal
    "ciudad_valdeluz": Ubicacion(
        id="ciudad_valdeluz",
        nombre="Valdeluz (ciudad)",
        tipo=TipoLocation.CIUDAD,
        descripcion="Capital del reino. Torres de mármol y bancos de niebla.",
        padre_id="reino_valdeluz",
        continente_id="continente_aurelia",
        reino_id="reino_valdeluz",
        descubierta=True,
        servicios=["posada", "tienda", "banco", "gremio", "academia", "templo"],
        horarios={
            "tienda": {"abre": 8, "cierra": 18},
            "banco": {"abre": 9, "cierra": 16},
            "posada": {"abre": 0, "cierra": 24},
            "academia": {"abre": 7, "cierra": 20},
        },
        interiores=["academia_valdeluz", "posada_ciervo", "tienda_general", "banco_valdeluz"],
        conexiones=["ruta_bosque", "ruta_montana", "puerto_valdeluz", "camino_real"],
        # En la ciudad solo podés pelear en duelos/entrenamiento con guardias
        enemigos=["guardia"],  # Duelo de entrenamiento, no a muerte
        zona_segura=True,
    ),
    # Interiores de la ciudad
    "academia_valdeluz": Ubicacion(
        id="academia_valdeluz",
        nombre="Academia de Magia de Valdeluz",
        tipo=TipoLocation.INTERIOR,
        descripcion="Donde se estudian las artes arcanas.",
        padre_id="ciudad_valdeluz",
        reino_id="reino_valdeluz",
        descubierta=False,
        servicios=["biblioteca", "aula", "observatorio"],
        interiores=["biblioteca_academia", "aula_academia", "observatorio_academia"],
        enemigos=[],
        zona_segura=True,
    ),
    "biblioteca_academia": Ubicacion(
        id="biblioteca_academia",
        nombre="Biblioteca de la Academia",
        tipo=TipoLocation.INTERIOR,
        descripcion="Miles de tomos sobre magia, historia y planes.",
        padre_id="academia_valdeluz",
        descubierta=False,
        enemigos=[],
        zona_segura=True,
    ),
    "aula_academia": Ubicacion(
        id="aula_academia",
        nombre="Aula de la Academia",
        tipo=TipoLocation.INTERIOR,
        descripcion="Un aula con ventanas altas y pupitres de madera.",
        padre_id="academia_valdeluz",
        descubierta=False,
        enemigos=[],
        zona_segura=True,
    ),
    "observatorio_academia": Ubicacion(
        id="observatorio_academia",
        nombre="Observatorio de la Academia",
        tipo=TipoLocation.INTERIOR,
        descripcion="Torre alta para observar los astros y los planes.",
        padre_id="academia_valdeluz",
        descubierta=False,
        enemigos=[],
        zona_segura=True,
    ),
    "posada_ciervo": Ubicacion(
        id="posada_ciervo",
        nombre="Posada del Ciervo Dorado",
        tipo=TipoLocation.INTERIOR,
        descripcion="Posada cálida con buena comida y cama limpia.",
        padre_id="ciudad_valdeluz",
        descubierta=False,
        servicios=["comida", "bebida", "habitacion", "baño"],
        enemigos=[],
        zona_segura=True,
    ),
    "tienda_general": Ubicacion(
        id="tienda_general",
        nombre="Tienda de Provisiones",
        tipo=TipoLocation.INTERIOR,
        descripcion="Todo lo necesario para el viajero.",
        padre_id="ciudad_valdeluz",
        descubierta=False,
        servicios=["comprar", "vender"],
        enemigos=[],
        zona_segura=True,
    ),
    "banco_valdeluz": Ubicacion(
        id="banco_valdeluz",
        nombre="Banco de Valdeluz",
        tipo=TipoLocation.INTERIOR,
        descripcion="Institución financiera del reino.",
        padre_id="ciudad_valdeluz",
        descubierta=False,
        servicios=["depositar", "retirar", "prestamo"],
        enemigos=[],
        zona_segura=True,
    ),
    # Rutas
    "ruta_bosque": Ubicacion(
        id="ruta_bosque",
        nombre="Camino del Bosque",
        tipo=TipoLocation.RUTA,
        descripcion="Sendero que atraviesa el bosque hacia el norte.",
        padre_id="reino_valdeluz",
        reino_id="reino_valdeluz",
        descubierta=True,
        conexiones=["ciudad_valdeluz", "bosque_ancestral", "pantano_niebla", "ruinas_antiguas"],
        nivel_peligro=3,
        enemigos=["lobo", "bandido"],
    ),
    "ruta_montana": Ubicacion(
        id="ruta_montana",
        nombre="Paso de la Montaña",
        tipo=TipoLocation.RUTA,
        descripcion="Paso estrecho entre picos nevados.",
        padre_id="reino_valdeluz",
        reino_id="reino_valdeluz",
        descubierta=False,
        conexiones=["ciudad_valdeluz", "montanas", "torre_mago"],
        nivel_peligro=5,
        enemigos=["troll", "lobo"],
    ),
    "puerto_valdeluz": Ubicacion(
        id="puerto_valdeluz",
        nombre="Puerto de Valdeluz",
        tipo=TipoLocation.CIUDAD,
        descripcion="Puerto fluvial con barcos que surcan el río.",
        padre_id="reino_valdeluz",
        reino_id="reino_valdeluz",
        descubierta=False,
        conexiones=["ciudad_valdeluz", "aldea_pescadora"],
        servicios=["barco", "tienda"],
        enemigos=[],
        zona_segura=True,
    ),
    # Lugares lejanos
    "bosque_ancestral": Ubicacion(
        id="bosque_ancestral",
        nombre="Bosque Ancestral",
        tipo=TipoLocation.RUINA,
        descripcion="Bosque primordial, hogar de los elfos.",
        padre_id="continente_aurelia",
        continente_id="continente_aurelia",
        descubierta=False,
        conexiones=["ruta_bosque"],
        nivel_peligro=4,
        enemigos=["espíritu_del_bosque", "lobo"],
    ),
    "montanas": Ubicacion(
        id="montanas",
        nombre="Montañas del Norte",
        tipo=TipoLocation.RUINA,
        descripcion="Picos nevados, hogar de los enanos.",
        padre_id="continente_aurelia",
        continente_id="continente_aurelia",
        descubierta=False,
        conexiones=["ruta_montana"],
        nivel_peligro=6,
        enemigos=["troll", "harpía"],
    ),
    "ruinas_antiguas": Ubicacion(
        id="ruinas_antiguas",
        nombre="Ruinas de la Torre Caída",
        tipo=TipoLocation.RUINA,
        descripcion="Restos de una torre mágica en ruinas.",
        padre_id="reino_valdeluz",
        reino_id="reino_valdeluz",
        descubierta=False,
        conexiones=["ruta_bosque"],
        nivel_peligro=7,
        enemigos=["esqueleto", "espectro"],
    ),
    # Portal entre planos (ejemplo)
    "portal_espiritual": Ubicacion(
        id="portal_espiritual",
        nombre="Portal del Velo",
        tipo=TipoLocation.PORTAL,
        descripcion="Un arco de luz que conecta con el plano espiritual.",
        padre_id="bosque_ancestral",
        plano=Plano.FISICO,
        descubierta=False,
        conexiones=["plano_espiritual_entrada"],
    ),
    # --- Nuevas zonas ---
    "pantano_niebla": Ubicacion(
        id="pantano_niebla",
        nombre="Pantano de la Niebla",
        tipo=TipoLocation.RUINA,
        descripcion="Tierras pantanosas cubiertas por una niebla perpetua. Se escuchan voces.",
        padre_id="reino_valdeluz",
        reino_id="reino_valdeluz",
        descubierta=False,
        conexiones=["ruta_bosque"],
        nivel_peligro=6,
        enemigos=["espectro", "lobo", "espíritu_del_bosque"],
    ),
    "cueva_ecos": Ubicacion(
        id="cueva_ecos",
        nombre="Cueva de los Ecos",
        tipo=TipoLocation.MAZMORRA,
        descripcion="Cueva profunda donde los sonidos se multiplican. Hogar de criaturas ciegas.",
        padre_id="montanas",
        descubierta=False,
        conexiones=["montanas"],
        nivel_peligro=8,
        enemigos=["troll", "esqueleto"],
    ),
    "torre_mago": Ubicacion(
        id="torre_mago",
        nombre="Torre del Mago Errado",
        tipo=TipoLocation.RUINA,
        descripcion="Torre de piedra negra que desafía la gravedad. Nadie sabe quién la construyó.",
        padre_id="reino_valdeluz",
        reino_id="reino_valdeluz",
        descubierta=False,
        conexiones=["ruta_montana"],
        nivel_peligro=9,
        enemigos=["espectro", "esqueleto", "troll"],
    ),
    "aldea_pescadora": Ubicacion(
        id="aldea_pescadora",
        nombre="Aldea de los Pescadores",
        tipo=TipoLocation.PUEBLO,
        descripcion="Pequeña aldea costera de casas de madera y redes de pesca.",
        padre_id="reino_valdeluz",
        reino_id="reino_valdeluz",
        descubierta=False,
        conexiones=["puerto_valdeluz"],
        servicios=["posada", "tienda"],
        zona_segura=True,
        enemigos=[],
        nivel_peligro=1,
    ),
    "camino_real": Ubicacion(
        id="camino_real",
        nombre="Camino Real",
        tipo=TipoLocation.RUTA,
        descripcion="La ruta principal del reino, patrullada por la guardia. Aun así­ peligrosa de noche.",
        padre_id="reino_valdeluz",
        reino_id="reino_valdeluz",
        descubierta=True,
        conexiones=["ciudad_valdeluz", "aldea_pescadora"],
        nivel_peligro=3,
        enemigos=["bandido", "lobo"],
    ),
    # Entrada al plano espiritual
    "plano_espiritual_entrada": Ubicacion(
        id="plano_espiritual_entrada",
        nombre="Umbral del Espírito",
        tipo=TipoLocation.RUINA,
        descripcion="La entrada al plano espiritual. El aire aquí­ se siente distinto.",
        plano=Plano.ESPIRITUAL,
        descubierta=False,
        conexiones=["portal_espiritual"],  # Siempre hay forma de volver
    ),
}


def obtener_enemigos_aleatorios(ubicacion_id: str, rng, estado_mundo: dict = None) -> list:
    """Devuelve una lista de enemigos aleatoria según la zona.

    - Zonas seguras sin enemigos: lista vacía (no se puede combatir).
    - Ciudad: solo guardias (duelo de entrenamiento).
    - Zonas peligrosas: 1-3 enemigos de la lista de la zona.
    """
    ubic = MAPA_INICIAL.get(ubicacion_id)
    if not ubic:
        return []

    if ubic.zona_segura and not ubic.enemigos:
        return []  # Zona completamente segura

    if not ubic.enemigos:
        return []

    # En zona segura con enemigos (ciudad): solo 1 guardia (duelo)
    if ubic.zona_segura:
        return [rng.choice(ubic.enemigos)]

    # Zona peligrosa: 1 a 3 enemigos
    cantidad = rng.randint(1, min(3, len(ubic.enemigos) + 1))
    return [rng.choice(ubic.enemigos) for _ in range(cantidad)]


def obtener_ubicacion(ubicacion_id: str, estado_mundo: dict) -> Optional[Ubicacion]:
    """Obtiene una ubicación aplicando los cambios de la partida."""
    base = MAPA_INICIAL.get(ubicacion_id)
    if not base:
        return None

    # Aplicar cambios guardados en la partida
    cambios = estado_mundo.get("cambios_ubicaciones", {}).get(ubicacion_id, {})
    if cambios:
        base.cambios_partida.update(cambios)

    # Aplicar descubrimiento
    descubiertas = estado_mundo.get("descubiertas", [])
    base.descubierta = ubicacion_id in descubiertas or base.descubierta

    return base


def ubicaciones_conocidas_por_origen(raza_id: str, historia: str,
                                     clase_social: str) -> list:
    """Determina qué lugares conoce el personaje al comenzar.

    Basado en origen, educación y experiencia (no en lo recorrido en partida).
    """
    conocidas = ["ciudad_valdeluz"]  # Todos conocen la capital

    if raza_id == "elfo":
        conocidas.append("bosque_ancestral")
        conocidas.append("ruta_bosque")
    elif raza_id == "enano":
        conocidas.append("montanas")
        conocidas.append("ruta_montana")
    elif raza_id == "dragonida":
        conocidas.append("montanas")  # Calderas volcánicas

    if "academia" in historia.lower() or "estudiante" in historia.lower():
        conocidas.append("academia_valdeluz")
        conocidas.append("biblioteca_academia")

    if clase_social in ("noble", "acomodada"):
        conocidas.append("banco_valdeluz")

    return list(set(conocidas))
