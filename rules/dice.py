"""Sistema de dados inspirado en D&D.

- d20 cuando el resultado es incierto y hay algo en juego.
- Acciones cotidianas seguras se resuelven directamente (sin tirada).
- Ventaja: tirar 2 y conservar el mayor. Desventaja: conservar el menor.
- Si aplican ambas, se anulan. Varias ventajas del mismo tipo no agregan dados.
- Python calcula y guarda el resultado UNA SOLA VEZ.
- Recargar o regenerar la narración conserva la tirada.
"""

import random
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class TipoTirada(Enum):
    NORMAL = "normal"
    VENTAJA = "ventaja"
    DESVENTAJA = "desventaja"


@dataclass
class ResultadoTirada:
    """Resultado de una tirada, guardado para persistencia."""
    accion: str
    dificultad: int
    dados: list              # Los d20 tirados
    dado_elegido: int        # El que se usa (mayor o menor según tipo)
    modificadores: dict      # desglose: atributo, entrenamiento, rasgos, situación
    modificador_total: int
    total: int
    exito: bool
    tipo: TipoTirada
    riesgo_fallo: str = ""   # Qué se arriesga si falla (anunciado antes)
    detalles: list = field(default_factory=list)
    # Para persistencia: una vez guardado, no se re-calcula
    timestamp: str = ""

    def to_dict(self) -> dict:
        return {
            "accion": self.accion,
            "dificultad": self.dificultad,
            "dados": self.dados,
            "dado_elegido": self.dado_elegido,
            "modificadores": self.modificadores,
            "modificador_total": self.modificador_total,
            "total": self.total,
            "exito": self.exito,
            "tipo": self.tipo.value,
            "riesgo_fallo": self.riesgo_fallo,
            "detalles": self.detalles,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ResultadoTirada":
        d = d.copy()
        d["tipo"] = TipoTirada(d["tipo"])
        return cls(**d)

    def desglose_str(self) -> str:
        mods = " + ".join(f"{k} {v:+d}" for k, v in self.modificadores.items() if v)
        return (f"🎲 {self.accion} (Dificultad {self.dificultad})\n"
                f"   Dados: {self.dados} → usa {self.dado_elegido}\n"
                f"   Modificadores: {mods or 'ninguno'} (total {self.modificador_total:+d})\n"
                f"   Total: {self.dado_elegido} + {self.modificador_total} = {self.total} "
                f"→ {'✅ ÉXITO' if self.exito else '❌ FALLO'}")


def tirar_d20(tipo: TipoTirada = TipoTirada.NORMAL,
              modificadores: Optional[dict] = None,
              dificultad: int = 10,
              accion: str = "",
              riesgo_fallo: str = "",
              rng: Optional[random.Random] = None) -> ResultadoTirada:
    """Realiza una tirada de d20.

    Args:
        tipo: NORMAL, VENTAJA o DESVENTAJA.
        modificadores: dict con desglose (ej: {"FUE": 2, "rasgo": 1}).
        dificultad: valor a igualar o superar.
        accion: descripción de la acción.
        riesgo_fallo: qué se arriesga si falla.
        rng: generador aleatorio (para semillas reproducibles).
    """
    if rng is None:
        rng = random.Random()

    modificadores = modificadores or {}

    if tipo == TipoTirada.NORMAL:
        dados = [rng.randint(1, 20)]
        dado_elegido = dados[0]
    elif tipo == TipoTirada.VENTAJA:
        dados = [rng.randint(1, 20), rng.randint(1, 20)]
        dado_elegido = max(dados)
    else:  # DESVENTAJA
        dados = [rng.randint(1, 20), rng.randint(1, 20)]
        dado_elegido = min(dados)

    mod_total = sum(modificadores.values())
    total = dado_elegido + mod_total
    exito = total >= dificultad

    detalles = []
    if tipo == TipoTirada.VENTAJA and len(dados) == 2:
        detalles.append(f"Ventaja: se conserva el mayor ({dado_elegido})")
    elif tipo == TipoTirada.DESVENTAJA and len(dados) == 2:
        detalles.append(f"Desventaja: se conserva el menor ({dado_elegido})")

    return ResultadoTirada(
        accion=accion,
        dificultad=dificultad,
        dados=dados,
        dado_elegido=dado_elegido,
        modificadores=modificadores,
        modificador_total=mod_total,
        total=total,
        exito=exito,
        tipo=tipo,
        riesgo_fallo=riesgo_fallo,
        detalles=detalles,
    )


def tirada_con_rasgos(character, contexto: str, atributo: str,
                      dificultad: int, accion: str,
                      riesgo_fallo: str = "",
                      modificadores_extra: Optional[dict] = None,
                      rng: Optional[random.Random] = None) -> ResultadoTirada:
    """Tirada que integra atributos, rasgos y situación.

    No cuenta dos veces el mismo efecto.
    """
    from rules.dice import TipoTirada

    # Modificadores de atributo
    mods = {atributo: character.modificador(atributo)}

    # Modificadores de rasgos en este contexto
    mods_rasgos = character.rasgos.modificadores_para(contexto)
    if mods_rasgos["bonificador"]:
        mods["rasgos"] = mods_rasgos["bonificador"]

    # Extra (entrenamiento, situación, equipo)
    if modificadores_extra:
        mods.update(modificadores_extra)

    # Determinar tipo de tirada
    tipo = TipoTirada.NORMAL
    if mods_rasgos["ventaja"]:
        tipo = TipoTirada.VENTAJA
    elif mods_rasgos["desventaja"]:
        tipo = TipoTirada.DESVENTAJA

    resultado = tirar_d20(
        tipo=tipo,
        modificadores=mods,
        dificultad=dificultad,
        accion=accion,
        riesgo_fallo=riesgo_fallo,
        rng=rng,
    )
    resultado.detalles.extend(mods_rasgos["detalles"])
    return resultado


def accion_segura(accion: str) -> ResultadoTirada:
    """Acciones cotidianas seguras se resuelven directamente, sin tirada."""
    return ResultadoTirada(
        accion=accion,
        dificultad=0,
        dados=[],
        dado_elegido=0,
        modificadores={},
        modificador_total=0,
        total=0,
        exito=True,
        tipo=TipoTirada.NORMAL,
        detalles=["Acción cotidiana segura: no requiere tirada"],
    )
