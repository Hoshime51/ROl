"""Personaje principal yFicha de personaje.

La hoja de personaje determina el punto de partida.
Distinge raza de origen de raza actual (transformaciones).
Registra años vividos y edad biológica por separado (envejecimiento/longevidad).
"""

from dataclasses import dataclass, field
from typing import Optional
from character.attributes import Attributes, ATRIBUTOS
from character.traits import GestorRasgos
from character.races import Raza, HistorialTransformacion, obtener_raza


@dataclass
class Character:
    """Ficha completa del personaje."""

    # Identidad
    nombre: str = ""
    edad: int = 18
    edad_biologica: int = 18  # Puede diferir de edad por magia de longevidad
    apariencia: str = ""
    genero: str = ""

    # Origen
    raza_origen_id: str = "humano"
    raza_actual_id: str = "humano"
    familia: str = ""
    clase_social: str = "común"  # Independiente de la clase de personaje
    clase_personaje: str = "aventurero"  # Elección libre
    historia: str = ""

    # Atributos y rasgos
    atributos: Attributes = field(default_factory=Attributes)
    rasgos: GestorRasgos = field(default_factory=GestorRasgos)

    # Progresión
    nivel: int = 1
    experiencia: int = 0
    experiencia_siguiente: int = 100

    # Necesidades (0-100)
    vida: int = 100
    vida_max: int = 100
    mana: int = 50
    mana_max: int = 50
    energia: int = 100
    energia_max: int = 100
    saciedad: int = 100  # Hambre y sed combinadas

    # Estados ocasionales
    estados: list = field(default_factory=list)  # ej: ["embarrada", "herida_leve", "enfermedad"]

    # Economía (en cobres, enteros)
    dinero_efectivo: int = 0
    dinero_banco: int = 0
    deudas: list = field(default_factory=list)

    # Inventario y equipo
    inventario: dict = field(default_factory=dict)  # item_id -> cantidad
    equipo_funcional: dict = field(default_factory=dict)  # slot -> item_id
    equipo_estetico: dict = field(default_factory=dict)   # slot -> item_id (del armario)
    armario: dict = field(default_factory=dict)  # item_id -> cantidad (ropa guardada)

    # Magia
    afinidades_magicas: dict = field(default_factory=dict)  # elemento -> nivel (0-5)
    grimorio: dict = field(default_factory=dict)  # hechizo_id -> {nombre, dominio, ...}
    familiar_id: Optional[str] = None  # Único de por vida

    # Habilidades y dominio (por práctica)
    habilidades: dict = field(default_factory=dict)  # habilidad_id -> {dominio, rareza, ...}

    # Despertares
    despertares_realizados: int = 0
    primer_despertar_realizado: bool = False

    # Transformaciones raciales
    historial_transformaciones: list = field(default_factory=list)

    # Envejecimiento
    envejecimiento_detenido: bool = False  # Inmortalidad biológica
    envejecimiento_reducido: float = 1.0   # Factor de reducción (magia de longevidad)

    # Ubicación
    ubicacion_actual: str = ""
    lugares_conocidos: list = field(default_factory=list)

    # Relaciones (valores ocultos, solo pistas en palabras)
    relaciones: dict = field(default_factory=dict)  # npc_id -> datos internos

    # Reputación (por ciudad, reino, facción — separadas)
    reputacion: dict = field(default_factory=dict)  # {"ciudad:x": valor, "reino:y": valor, ...}

    # Gremio (solo uno a la vez)
    gremio_id: Optional[str] = None
    gremio_rango: int = 0

    # Política (camino opcional)
    cargo_politico: Optional[str] = None
    tesoro_publico: int = 0  # Separado del dinero personal

    # Vivienda
    vivienda_id: Optional[str] = None
    plano_vivienda: dict = field(default_factory=dict)

    # Companion
    companeros_activos: list = field(default_factory=list)  # npc_ids, máx 4 + protagonista = 5
    retaguardia: list = field(default_factory=list)

    # Muerte
    viva: bool = True

    def raza_actual(self) -> Optional[Raza]:
        return obtener_raza(self.raza_actual_id)

    def raza_origen(self) -> Optional[Raza]:
        return obtener_raza(self.raza_origen_id)

    def atributo_efectivo(self, attr: str) -> int:
        return self.atributos.efectivo(attr)

    def modificador(self, attr: str) -> int:
        return self.atributos.modificador(attr)

    def esta_viva(self) -> bool:
        return self.viva and self.vida > 0

    def aplicar_dano(self, dano: int) -> bool:
        """Aplica daño. Retorna True si el personaje muere (vida <= 0).

        Muerte permanente: a 0 de vida, muere de inmediato. Sin salvación.
        """
        self.vida = max(0, self.vida - dano)
        if self.vida <= 0:
            self.viva = False
            return True
        return False

    def curar(self, cantidad: int) -> None:
        self.vida = min(self.vida_max, self.vida + cantidad)

    def usar_mana(self, cantidad: int) -> bool:
        if self.mana < cantidad:
            return False
        self.mana -= cantidad
        return True

    def recuperar_mana(self, cantidad: int) -> None:
        # La raza puede afectar la regeneración (ej: dragonida lejos del calor)
        raza = self.raza_actual()
        factor = 1.0
        if raza:
            for desv in raza.desventajas:
                if desv.efecto.get("contexto") == "regen_mana_frio":
                    factor += desv.efecto.get("valor", 0)
        self.mana = min(self.mana_max, self.mana + int(cantidad * factor))

    def gastar_energia(self, cantidad: int) -> bool:
        # Con hambre, las acciones físicas cuestan más energía
        if self.saciedad < 30:
            cantidad = int(cantidad * 1.5)
        if self.energia < cantidad:
            return False
        self.energia -= cantidad
        return True

    def recuperar_energia(self, cantidad: int) -> None:
        self.energia = min(self.energia_max, self.energia + cantidad)

    def comer(self, nutrición: int) -> None:
        self.saciedad = min(100, self.saciedad + nutrición)

    def envejecer(self, anios: float) -> None:
        """Aplica envejecimiento según raza y magia de longevidad."""
        if self.envejecimiento_detenido:
            return  # Inmortalidad biológica: no envejece
        raza = self.raza_actual()
        ritmo = raza.ritmo_envejecimiento if raza else 1.0
        ritmo *= self.envejecimiento_reducido
        self.edad += anios  # Años vividos (historia)
        self.edad_biologica += anios * ritmo  # Edad biológica

    def puede_envejecer_morir(self) -> bool:
        """Verifica si muere de vejez."""
        if self.envejecimiento_detenido:
            return False
        raza = self.raza_actual()
        esperanza = raza.esperanza_vida if raza else 80
        return self.edad_biologica >= esperanza

    def transformar_raza(self, nueva_raza_id: str, razon: str, fecha: str,
                         capacidades_conservadas: list = None,
                         capacidades_perdidas: list = None,
                         capacidades_nuevas: list = None) -> None:
        """Transforma al personaje a otra raza.

        Se conservan historia personal, vínculos y técnicas aprendidas.
        """
        hist = HistorialTransformacion(
            fecha=fecha,
            raza_anterior=self.raza_actual_id,
            raza_nueva=nueva_raza_id,
            razon=razon,
            capacidades_conservadas=capacidades_conservadas or [],
            capacidades_perdidas=capacidades_perdidas or [],
            capacidades_nuevas=capacidades_nuevas or [],
        )
        self.historial_transformaciones.append(hist)
        self.raza_actual_id = nueva_raza_id

    def to_dict(self) -> dict:
        return {
            "nombre": self.nombre,
            "edad": self.edad,
            "edad_biologica": self.edad_biologica,
            "apariencia": self.apariencia,
            "genero": self.genero,
            "raza_origen_id": self.raza_origen_id,
            "raza_actual_id": self.raza_actual_id,
            "familia": self.familia,
            "clase_social": self.clase_social,
            "clase_personaje": self.clase_personaje,
            "historia": self.historia,
            "atributos": self.atributos.to_dict(),
            "rasgos": self.rasgos.to_dict(),
            "nivel": self.nivel,
            "experiencia": self.experiencia,
            "experiencia_siguiente": self.experiencia_siguiente,
            "vida": self.vida, "vida_max": self.vida_max,
            "mana": self.mana, "mana_max": self.mana_max,
            "energia": self.energia, "energia_max": self.energia_max,
            "saciedad": self.saciedad,
            "estados": self.estados,
            "dinero_efectivo": self.dinero_efectivo,
            "dinero_banco": self.dinero_banco,
            "deudas": self.deudas,
            "inventario": self.inventario,
            "equipo_funcional": self.equipo_funcional,
            "equipo_estetico": self.equipo_estetico,
            "armario": self.armario,
            "afinidades_magicas": self.afinidades_magicas,
            "grimorio": self.grimorio,
            "familiar_id": self.familiar_id,
            "habilidades": self.habilidades,
            "despertares_realizados": self.despertares_realizados,
            "primer_despertar_realizado": self.primer_despertar_realizado,
            "historial_transformaciones": [h.to_dict() for h in self.historial_transformaciones],
            "envejecimiento_detenido": self.envejecimiento_detenido,
            "envejecimiento_reducido": self.envejecimiento_reducido,
            "ubicacion_actual": self.ubicacion_actual,
            "lugares_conocidos": self.lugares_conocidos,
            "relaciones": self.relaciones,
            "reputacion": self.reputacion,
            "gremio_id": self.gremio_id,
            "gremio_rango": self.gremio_rango,
            "cargo_politico": self.cargo_politico,
            "tesoro_publico": self.tesoro_publico,
            "vivienda_id": self.vivienda_id,
            "plano_vivienda": self.plano_vivienda,
            "companeros_activos": self.companeros_activos,
            "retaguardia": self.retaguardia,
            "viva": self.viva,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Character":
        c = cls()
        for key, value in d.items():
            if key == "atributos":
                c.atributos = Attributes.from_dict(value)
            elif key == "rasgos":
                c.rasgos = GestorRasgos.from_dict(value)
            elif key == "historial_transformaciones":
                c.historial_transformaciones = [
                    HistorialTransformacion.from_dict(h) for h in value
                ]
            elif hasattr(c, key):
                setattr(c, key, value)
        return c
