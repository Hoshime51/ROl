"""NPC con autonomía, memoria, relaciones y muerte permanente.

- Tienen objetivos, rutinas y relaciones propias.
- Pueden iniciar conversaciones, invitar, cambiar de planes.
- Actúan incluso cuando el jugador no está presente.
- Pueden morir permanentemente, incluso lejos del jugador.
- Solo se conoce lo que la protagonista logra observar o averiguar.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum
from npc.memory import MemoriaNPC, ImportanciaRecuerdo
from npc.relationships import RelacionNPC


class EstadoNPC(Enum):
    VIVO = "vivo"
    MUERTO = "muerto"
    AUSENTE = "ausente"  # De viaje, ocupado, etc.


@dataclass
class Rutina:
    """Una rutina diaria de un NPC."""
    hora_inicio: int
    hora_fin: int
    ubicacion_id: str
    actividad: str


@dataclass
class NPC:
    """Un personaje no jugador."""
    id: str
    nombre: str
    descripcion: str
    raza_id: str = "humano"

    # Personalidad (afecta sus juicios y decisiones)
    personalidad: dict = field(default_factory=dict)  # ej: {"valiente": 0.8, "desconfiada": 0.6}
    valores_morales: dict = field(default_factory=dict)  # ej: {"honestidad": 0.9, "lealtad": 0.7}

    # Estado
    estado: EstadoNPC = EstadoNPC.VIVO
    fecha_muerte: Optional[str] = None
    causa_muerte: Optional[str] = None
    ubicacion_actual_id: str = ""

    # Rutina y автономía
    rutinas: list = field(default_factory=list)  # list[Rutina]
    objetivo_actual: str = ""
    planes: list = field(default_factory=list)

    # Memoria y relaciones
    memoria: MemoriaNPC = field(default_factory=lambda: MemoriaNPC(npc_id=""))
    relacion_con_protagonista: RelacionNPC = field(default_factory=lambda: RelacionNPC(npc_id=""))

    # Relaciones con OTROS NPCs (autonomía sentimental)
    relaciones_otros_npcs: dict = field(default_factory=dict)  # npc_id -> RelacionNPC

    # Economía propia (autonomía económica de compañeros)
    dinero: int = 0
    inventario: dict = field(default_factory=dict)

    # Progresión (los NPC también despiertan y progresan)
    nivel: int = 1
    habilidades: dict = field(default_factory=dict)
    despertares_realizados: int = 0

    # Familiar (único de por vida, como la protagonista)
    familiar_id: Optional[str] = None

    # Para compañeros: indicación general de la jugadora
    indicacion_general: Optional[str] = None

    # Diálogo
    dialogo_actual: Optional[dict] = None

    def __post_init__(self):
        if not self.memoria.npc_id:
            self.memoria.npc_id = self.id
        if not self.relacion_con_protagonista.npc_id:
            self.relacion_con_protagonista.npc_id = self.id

    def esta_vivo(self) -> bool:
        return self.estado == EstadoNPC.VIVO

    def morir(self, causa: str, fecha: str) -> None:
        """Muerte permanente. Se conserva en el guardado."""
        self.estado = EstadoNPC.MUERTO
        self.fecha_muerte = fecha
        self.causa_muerte = causa
        # Se interrumpen las rutinas
        self.rutinas = []
        self.objetivo_actual = ""

        # Si tiene familiar, el familiar desaparece para siempre
        if self.familiar_id:
            self.familiar_id = None

    def ubicacion_segun_hora(self, hora: int) -> str:
        """Devuelve la ubicación según la rutina y la hora."""
        if not self.esta_vivo():
            return ""
        for rutina in self.rutinas:
            if rutina.hora_inicio <= hora < rutina.hora_fin:
                return rutina.ubicacion_id
        return self.ubicacion_actual_id

    def registrar_hecho(self, hecho_id: str, descripcion: str,
                        importancia: ImportanciaRecuerdo,
                        minuto_actual: int,
                        contexto_emocional: str = "") -> None:
        """El NPC registra un hecho que PRESENCIA o de que se ENTERA.

        Si nunca se entera, el hecho no altera su opinión.
        """
        self.memoria.formar_recuerdo(
            hecho_id, descripcion, importancia, minuto_actual, contexto_emocional
        )

    def juzgar_hecho(self, hecho_id: str, valoracion: int, razon: str) -> None:
        """Juzga un hecho según SUS valores morales."""
        self.relacion_con_protagonista.juzgar_hecho(
            hecho_id, valoracion, razon, self.valores_morales
        )

    def impresion_textual(self) -> str:
        """La pista en palabras que ve la jugadora."""
        return self.relacion_con_protagonista.impresion_textual()

    def decidir_accion_autonoma(self, minuto_actual: int, rng) -> Optional[dict]:
        """El NPC decide qué hacer de forma autónoma.

        Puede iniciar una conversación, invitar, cambiar de planes, etc.
        """
        if not self.esta_vivo():
            return None

        # Simplificado: decisión aleatoria ponderada por personalidad
        if rng.random() < 0.1:  # 10% de probabilidad de acción autónoma por tick
            acciones = ["continuar_rutina", "iniciar_conversacion", "cambiar_planes"]
            pesos = [0.6, 0.2, 0.2]
            if self.personalidad.get("sociable", 0.5) > 0.7:
                pesos = [0.4, 0.4, 0.2]
            accion = rng.choices(acciones, weights=pesos)[0]
            return {"accion": accion, "npc_id": self.id}
        return None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "raza_id": self.raza_id,
            "personalidad": self.personalidad,
            "valores_morales": self.valores_morales,
            "estado": self.estado.value,
            "fecha_muerte": self.fecha_muerte,
            "causa_muerte": self.causa_muerte,
            "ubicacion_actual_id": self.ubicacion_actual_id,
            "rutinas": [vars(r) for r in self.rutinas],
            "objetivo_actual": self.objetivo_actual,
            "planes": self.planes,
            "memoria": self.memoria.to_dict(),
            "relacion_con_protagonista": self.relacion_con_protagonista.to_dict(),
            "relaciones_otros_npcs": {
                k: v.to_dict() for k, v in self.relaciones_otros_npcs.items()
            },
            "dinero": self.dinero,
            "inventario": self.inventario,
            "nivel": self.nivel,
            "habilidades": self.habilidades,
            "despertares_realizados": self.despertares_realizados,
            "familiar_id": self.familiar_id,
            "indicacion_general": self.indicacion_general,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "NPC":
        npc = cls(
            id=d["id"],
            nombre=d["nombre"],
            descripcion=d["descripcion"],
            raza_id=d.get("raza_id", "humano"),
            personalidad=d.get("personalidad", {}),
            valores_morales=d.get("valores_morales", {}),
            estado=EstadoNPC(d.get("estado", "vivo")),
            fecha_muerte=d.get("fecha_muerte"),
            causa_muerte=d.get("causa_muerte"),
            ubicacion_actual_id=d.get("ubicacion_actual_id", ""),
            objetivo_actual=d.get("objetivo_actual", ""),
            planes=d.get("planes", []),
            dinero=d.get("dinero", 0),
            inventario=d.get("inventario", {}),
            nivel=d.get("nivel", 1),
            habilidades=d.get("habilidades", {}),
            despertares_realizados=d.get("despertares_realizados", 0),
            familiar_id=d.get("familiar_id"),
            indicacion_general=d.get("indicacion_general"),
        )
        npc.rutinas = [Rutina(**r) for r in d.get("rutinas", [])]
        npc.memoria = MemoriaNPC.from_dict(d.get("memoria", {"npc_id": d["id"]}))
        npc.relacion_con_protagonista = RelacionNPC.from_dict(
            d.get("relacion_con_protagonista", {"npc_id": d["id"]})
        )
        npc.relaciones_otros_npcs = {
            k: RelacionNPC.from_dict(v)
            for k, v in d.get("relaciones_otros_npcs", {}).items()
        }
        return npc


# --- NPCs iniciales de ejemplo ---

def crear_iria() -> NPC:
    """Iria: compañera de academia, misterioso vínculo con los portales."""
    npc = NPC(
        id="iria",
        nombre="Iria",
        descripcion="Estudiante de la academia. Ojos grises, túnica azul, siempre con un libro.",
        raza_id="humano",
        personalidad={"sociable": 0.6, "reservada": 0.7, "inteligente": 0.9},
        valores_morales={"honestidad": 0.8, "conocimiento": 0.9, "lealtad": 0.6},
        ubicacion_actual_id="academia_valdeluz",
        nivel=3,
    )
    npc.rutinas = [
        Rutina(8, 12, "aula_academia", "Asistir a clases"),
        Rutina(12, 14, "posada_ciervo", "Almorzar"),
        Rutina(14, 18, "biblioteca_academia", "Estudiar"),
        Rutina(18, 22, "academia_valdeluz", "Práctica de magia"),
    ]
    return npc


def crear_panadera() -> NPC:
    """La panadera: observa todo lo que pasa en la ciudad."""
    npc = NPC(
        id="panadera",
        nombre="Marta",
        descripcion="La panadera de la plaza. Ancha, de manos enharinadas y memoria afilada.",
        raza_id="humano",
        personalidad={"sociable": 0.9, "chismosa": 0.8, "práctica": 0.7},
        valores_morales={"honestidad": 0.7, "comunidad": 0.9, "justicia": 0.6},
        ubicacion_actual_id="ciudad_valdeluz",
        dinero=500,
    )
    npc.rutinas = [
        Rutina(4, 12, "tienda_general", "Hornear pan"),
        Rutina(12, 14, "posada_ciervo", "Almorzar"),
        Rutina(14, 19, "tienda_general", "Atender la tienda"),
    ]
    return npc


def crear_herrero() -> NPC:
    """El herrero: vendor de armas y armaduras."""
    npc = NPC(
        id="herrero",
        nombre="Brand",
        descripcion="Herrero enano de barba rojiza y brazos como columnas.",
        raza_id="enano",
        personalidad={"sociable": 0.4, "orgulloso": 0.8, "justo": 0.7},
        valores_morales={"artesanía": 0.9, "honestidad": 0.8, "tradición": 0.7},
        ubicacion_actual_id="ciudad_valdeluz",
        dinero=2000,
    )
    npc.rutinas = [
        Rutina(7, 13, "tienda_general", "Forjar"),
        Rutina(14, 19, "tienda_general", "Atender la herrería"),
    ]
    return npc


def crear_capitan_guardia() -> NPC:
    """Capitán de la guardia: estricto pero justo, posible duelo en la ciudad."""
    npc = NPC(
        id="capitan",
        nombre="Capitán Roderik",
        descripcion="Capitán de la guardia municipal. Cicatriz en la ceja, armadura impecable.",
        raza_id="humano",
        personalidad={"sociable": 0.3, "estricto": 0.9, "justo": 0.8, "orgulloso": 0.7,
                       "ia_combate": "cautelosa"},
        valores_morales={"orden": 0.95, "justicia": 0.85, "deber": 0.9},
        ubicacion_actual_id="ciudad_valdeluz",
        nivel=5,
        dinero=800,
    )
    npc.rutinas = [
        Rutina(6, 12, "ciudad_valdeluz", "Patrullar la muralla"),
        Rutina(12, 13, "posada_ciervo", "Almorzar"),
        Rutina(13, 20, "ciudad_valdeluz", "Supervisar la guardia"),
    ]
    return npc


def crear_curandera() -> NPC:
    """Curandera del templo: amable, solidaria, buena para reclutar."""
    npc = NPC(
        id="curandera",
        nombre="Hermana Alma",
        descripcion="Curandera del templo de la Luz. Manos suaves, sonrisa serena.",
        raza_id="humano",
        personalidad={"sociable": 0.8, "solidaria": 0.95, "paciente": 0.9,
                       "ia_combate": "solidaria"},
        valores_morales={"compasión": 0.95, "honestidad": 0.8, "humildad": 0.85},
        ubicacion_actual_id="ciudad_valdeluz",
        nivel=4,
        dinero=200,
    )
    npc.rutinas = [
        Rutina(7, 12, "ciudad_valdeluz", "Atender en el templo"),
        Rutina(12, 13, "posada_ciervo", "Almorzar"),
        Rutina(13, 19, "ciudad_valdeluz", "Visitar enfermos"),
    ]
    return npc


def crear_comerciante() -> NPC:
    """Comerciante viajero: chismoso, siempre tiene noticias y bienes."""
    npc = NPC(
        id="comerciante",
        nombre="Ferro el Viajero",
        descripcion="Comerciante de roads. Carretón lleno de merkaderías y noticias de tierras lejanas.",
        raza_id="humano",
        personalidad={"sociable": 0.9, "chismoso": 0.85, "codicioso": 0.6,
                       "ia_combate": "cautelosa"},
        valores_morales={"negocio": 0.9, "lealtad": 0.5, "curiosidad": 0.8},
        ubicacion_actual_id="ciudad_valdeluz",
        nivel=3,
        dinero=3000,
    )
    npc.rutinas = [
        Rutina(8, 18, "ciudad_valdeluz", "Vender en la plaza"),
        Rutina(18, 22, "posada_ciervo", "Socializar en la posada"),
    ]
    return npc


def crear_exploradora() -> NPC:
    """Exploradora experimentada: posible compañera de aventuras."""
    npc = NPC(
        id="exploradora",
        nombre="Kira",
        descripcion="Exploradora de ojos verdes y botas gastadas. Conoce las rutas peligrosas.",
        raza_id="elfo",
        personalidad={"sociable": 0.5, "aventurera": 0.9, "independiente": 0.8,
                       "ia_combate": "agresiva"},
        valores_morales={"libertad": 0.9, "lealtad": 0.7, "supervivencia": 0.85},
        ubicacion_actual_id="ciudad_valdeluz",
        nivel=6,
        dinero=600,
    )
    npc.rutinas = [
        Rutina(6, 10, "posada_ciervo", "Desayunar y planar rutas"),
        Rutina(10, 18, "ruta_bosque", "Explorar el bosque"),
        Rutina(18, 22, "posada_ciervo", "Descansar y compartir historias"),
    ]
    return npc


NPCS_INICIALES = {
    "iria": crear_iria,
    "panadera": crear_panadera,
    "herrero": crear_herrero,
    "capitan": crear_capitan_guardia,
    "curandera": crear_curandera,
    "comerciante": crear_comerciante,
    "exploradora": crear_exploradora,
}


def crear_npcs_iniciales() -> dict:
    return {nid: creator() for nid, creator in NPCS_INICIALES.items()}
