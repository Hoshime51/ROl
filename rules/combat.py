"""Combate por turnos estilo JRPG clásico.

- Orden de turnos: de mayor a menor Velocidad (DES), sin tirar iniciativa.
- Daño estilo JRPG: se calcula de estadísticas, SIN dados.
  Fórmula propuesta: (ataque + potencia - defensa) * factor_aleatorio(0.95-1.05)
- Las pruebas de habilidad conservan el d20.
- El resultado se guarda al resolver el golpe (recargar conserva el mismo daño).
- Menú: Atacar, Habilidades, Magia, Defender, Objetos, Huir.
- Muerte inmediata de la protagonista a 0 de vida.
"""

import random
from dataclasses import dataclass, field
from typing import Optional, List
from enum import Enum


class ComandoCombate(Enum):
    ATACAR = "atacar"
    HABILLIDADES = "habilidades"
    MAGIA = "magia"
    DEFENDER = "defender"
    OBJETOS = "objetos"
    HUIR = "huir"


@dataclass
class Combatiente:
    """Un participante en el combate (protagonista, aliado o enemigo)."""
    id: str
    nombre: str
    es_protagonista: bool = False
    es_enemigo: bool = False

    # Estadísticas
    vida: int = 100
    vida_max: int = 100
    mana: int = 50
    mana_max: int = 50
    energia: int = 100

    # Atributos efectivas
    ataque_fisico: int = 10
    defensa_fisica: int = 10
    ataque_magico: int = 10
    defensa_magica: int = 10
    velocidad: int = 10

    # Estado
    defendiendo: bool = False
    estados: list = field(default_factory=list)
    vivo: bool = True

    # IA para compañeros y enemigos
    personalidad_ia: str = "equilibrada"  # cautelosa, agresiva, solidaria, equilibradas
    indicacion_jugadora: Optional[str] = None  # ej: "reservá maná", "protegé a la maga"

    # Referencia al Character si es la protagonista
    character_ref: Optional[object] = None

    def esta_vivo(self) -> bool:
        return self.vivo and self.vida > 0

    def aplicar_dano(self, dano: int) -> bool:
        """Aplica daño. Retorna True si muere."""
        if self.defendiendo:
            dano = dano // 2
            self.defendiendo = False
        self.vida = max(0, self.vida - dano)
        if self.vida <= 0:
            self.vivo = False
            return True
        return False


@dataclass
class ResultadoGolpe:
    """Resultado de un golpe, guardado para persistencia."""
    atacante_id: str
    objetivo_id: str
    dano_base: int
    factor_aleatorio: float
    dano_final: int
    es_critico: bool = False
    efecto_adicional: Optional[str] = None
    timestamp: str = ""

    def to_dict(self) -> dict:
        return vars(self)


def calcular_dano(atacante: Combatiente, objetivo: Combatiente,
                  potencia: int, es_magico: bool = False,
                  rng: Optional[random.Random] = None) -> ResultadoGolpe:
    """Calcula el daño estilo JRPG.

    Fórmula: (ataque + potencia - defensa) * factor(0.95-1.05), mínimo 0.
    Sin dados. El resultado se guarda.
    """
    if rng is None:
        rng = random.Random()

    if es_magico:
        ataque = atacante.ataque_magico
        defensa = objetivo.defensa_magica
    else:
        ataque = atacante.ataque_fisico
        defensa = objetivo.defensa_fisica

    dano_base = max(0, ataque + potencia - defensa)
    factor = round(rng.uniform(0.95, 1.05), 4)
    dano_final = max(0, round(dano_base * factor))

    return ResultadoGolpe(
        atacante_id=atacante.id,
        objetivo_id=objetivo.id,
        dano_base=dano_base,
        factor_aleatorio=factor,
        dano_final=dano_final,
    )


@dataclass
class EstadoCombate:
    """Estado completo de un combate (para guardado Ironman)."""
    combatientes: dict = field(default_factory=dict)  # id -> Combatiente
    orden_turnos: list = field(default_factory=list)   # ids ordenados por velocidad
    turno_actual: int = 0
    ronda: int = 1
    terminado: bool = False
    resultado: Optional[str] = None  # "victoria", "derrota", "huida"
    registro: list = field(default_factory=list)  # Resultados de golpes
    menem_pendiente: Optional[dict] = None  # Si se cerró en medio de una elección

    def ordenar_turnos(self) -> None:
        """Ordena de mayor a menor Velocidad. Sin tirar iniciativa."""
        vivos = [c for c in self.combatientes.values() if c.esta_vivo()]
        vivos.sort(key=lambda c: c.velocidad, reverse=True)
        self.orden_turnos = [c.id for c in vivos]
        self.turno_actual = 0

    def combatiente_actual(self) -> Optional[Combatiente]:
        if self.terminado or not self.orden_turnos:
            return None
        if self.turno_actual >= len(self.orden_turnos):
            return None
        cid = self.orden_turnos[self.turno_actual]
        return self.combatientes.get(cid)

    def avanzar_turno(self) -> None:
        """Avanza al siguiente turno. Si termina la ronda, reordena."""
        self.turno_actual += 1
        if self.turno_actual >= len(self.orden_turnos):
            self.ronda += 1
            self.ordenar_turnos()

    def verificar_fin(self) -> Optional[str]:
        """Verifica si el combate terminó."""
        protagonists_vivos = any(
            c.esta_vivo() and not c.es_enemigo for c in self.combatientes.values()
        )
        enemigos_vivos = any(
            c.esta_vivo() and c.es_enemigo for c in self.combatientes.values()
        )
        if not enemigos_vivos:
            self.terminado = True
            self.resultado = "victoria"
            return "victoria"
        if not protagonists_vivos:
            self.terminado = True
            self.resultado = "derrota"
            return "derrota"
        return None

    def to_dict(self) -> dict:
        return {
            "combatientes": {
                cid: {
                    "id": c.id, "nombre": c.nombre,
                    "es_protagonista": c.es_protagonista, "es_enemigo": c.es_enemigo,
                    "vida": c.vida, "vida_max": c.vida_max,
                    "mana": c.mana, "mana_max": c.mana_max,
                    "energia": c.energia,
                    "ataque_fisico": c.ataque_fisico, "defensa_fisica": c.defensa_fisica,
                    "ataque_magico": c.ataque_magico, "defensa_magica": c.defensa_magica,
                    "velocidad": c.velocidad,
                    "defendiendo": c.defendiendo, "estados": c.estados,
                    "vivo": c.vivo,
                    "personalidad_ia": c.personalidad_ia,
                    "indicacion_jugadora": c.indicacion_jugadora,
                }
                for cid, c in self.combatientes.items()
            },
            "orden_turnos": self.orden_turnos,
            "turno_actual": self.turno_actual,
            "ronda": self.ronda,
            "terminado": self.terminado,
            "resultado": self.resultado,
            "registro": [r.to_dict() if hasattr(r, "to_dict") else r for r in self.registro],
            "menem_pendiente": self.menem_pendiente,
        }


def decidir_accion_companero(companero: Combatiente, estado: EstadoCombate,
                             rng: Optional[random.Random] = None) -> dict:
    """IA de compañero: decide según personalidad, lo que sabe y la indicación.

    Control mixto: por defecto deciden solos. La jugadora puede dar
    indicaciones generales que tienen en cuenta pero pueden apartarse.
    """
    if rng is None:
        rng = random.Random()

    aliados = [c for c in estado.combatientes.values()
               if c.esta_vivo() and not c.es_enemigo]
    enemigos = [c for c in estado.combatientes.values()
                if c.esta_vivo() and c.es_enemigo]

    if not enemigos:
        return {"comando": ComandoCombate.DEFENDER, "objetivo_id": None}

    # Indicación de la jugadora
    indicacion = (companero.indicacion_jugadora or "").lower()

    # Personalidad: sanadora prioriza curar
    herido_critico = any(a.vida / a.vida_max < 0.3 for a in aliados if a.id != companero.id)

    if "reservá maná" in indicacion and companero.mana < companero.mana_max * 0.3:
        return {"comando": ComandoCombate.ATACAR, "objetivo_id": enemigos[0].id}

    if "protegé" in indicacion and herido_critico:
        # Buscar skill de protección o defender al herido
        return {"comando": ComandoCombate.DEFENDER, "objetivo_id": None}

    if companero.personalidad_ia == "cautelosa" and companero.vida < companero.vida_max * 0.3:
        return {"comando": ComandoCombate.DEFENDER, "objetivo_id": None}

    if companero.personalidad_ia == "solidaria" and herido_critico:
        return {"comando": ComandoCombate.HABILLIDADES, "objetivo_id": None,
                "accion": "curar"}

    # Por defecto: atacar al enemigo más débil
    objetivo = min(enemigos, key=lambda e: e.vida)
    return {"comando": ComandoCombate.ATACAR, "objetivo_id": objetivo.id}
