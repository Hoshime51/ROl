"""Sistema de rasgos con presupuesto de puntos.

- Los rasgos favorables CUESTAN puntos.
- Los desfavorables DEVUELVEN puntos.
- Cada desventaja debe tener una consecuencia concreta durante la partida.
- Los rasgos pueden evolucionar durante la partida (atenuarse, agravarse, desaparecer).
- Al crear: presupuesto inicial (provisional: 2 puntos).
- Una vez iniciada la partida, los puntos de creación NO se suman a las tiradas.
  Solo se aplican los efectos de los rasgos elegidos.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class TipoRasgo(Enum):
    FAVORABLE = "favorable"
    DESFAVORABLE = "desfavorable"


class TipoEfecto(Enum):
    """Cómo afecta el rasgo a las tiradas."""
    VENTAJA = "ventaja"       # Tirar 2 d20, conservar el mayor
    DESVENTAJA = "desventaja"  # Tirar 2 d20, conservar el menor
    BONIFICADOR = "bonificador"  # Suma/resta plana (ej: +2, -2)
    ESPECIAL = "especial"     # Efecto condicional específico


@dataclass
class EfectoRasgo:
    """Un efecto concreto de un rasgo en una situación."""
    contexto: str           # ej: "detectar_sonido", "magia_hielo", "iniciar_conversacion"
    tipo: TipoEfecto
    valor: int = 0          # Para BONIFICADOR: +2, -2, etc.
    descripcion: str = ""


@dataclass
class Rasgo:
    """Definición de un rasgo."""
    id: str
    nombre: str
    tipo: TipoRasgo
    costo: int              # Positivo si cuesta puntos, negativo si devuelve
    descripcion: str
    efectos: list = field(default_factory=list)  # list[EfectoRasgo]

    # Para rasgos dinámicos: nivel actual del rasgo (puede cambiar)
    nivel_actual: int = 1
    historia_evolucion: list = field(default_factory=list)

    def efectos_en_contexto(self, contexto: str) -> list:
        """Devuelve los efectos aplicables en un contexto dado."""
        return [e for e in self.efectos if e.contexto == contexto or e.contexto == "*"]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "nombre": self.nombre,
            "tipo": self.tipo.value,
            "costo": self.costo,
            "descripcion": self.descripcion,
            "efectos": [
                {
                    "contexto": e.contexto,
                    "tipo": e.tipo.value,
                    "valor": e.valor,
                    "descripcion": e.descripcion,
                }
                for e in self.efectos
            ],
            "nivel_actual": self.nivel_actual,
            "historia_evolucion": self.historia_evolucion,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Rasgo":
        efectos = [
            EfectoRasgo(
                contexto=e["contexto"],
                tipo=TipoEfecto(e["tipo"]),
                valor=e.get("valor", 0),
                descripcion=e.get("descripcion", ""),
            )
            for e in d.get("efectos", [])
        ]
        return cls(
            id=d["id"],
            nombre=d["nombre"],
            tipo=TipoRasgo(d["tipo"]),
            costo=d["costo"],
            descripcion=d["descripcion"],
            efectos=efectos,
            nivel_actual=d.get("nivel_actual", 1),
            historia_evolucion=d.get("historia_evolucion", []),
        )


@dataclass
class GestorRasgos:
    """Gestiona los rasgos del personaje y el presupuesto de puntos."""

    presupuesto_inicial: int = 2  # Provisional, pendiente de equilibrar
    rasgos: dict = field(default_factory=dict)  # id -> Rasgo

    def saldo(self) -> int:
        """Puntos disponibles. Positivo = disponible, negativo = déficit."""
        gastado = sum(r.costo for r in self.rasgos.values())
        return self.presupuesto_inicial - gastado

    def puede_agregar(self, rasgo: Rasgo) -> bool:
        """Verifica si se puede agregar sin quedar en déficit (para confirmar)."""
        nuevo_saldo = self.saldo() - rasgo.costo
        return nuevo_saldo >= 0

    def agregar(self, rasgo: Rasgo, permitir_deficit: bool = False) -> bool:
        """Agrega un rasgo. Si no se permite déficit y quedaría negativo, falla."""
        if not permitir_deficit and not self.puede_agregar(rasgo):
            return False
        self.rasgos[rasgo.id] = rasgo
        return True

    def quitar(self, rasgo_id: str) -> Optional[Rasgo]:
        """Quita un rasgo. Si era desventaja, se descuentan los puntos que aportaba."""
        return self.rasgos.pop(rasgo_id, None)

    def modificar_efecto(self, rasgo_id: str, contexto: str, nuevo_valor: int,
                         razon: str, clock_fecha: str) -> bool:
        """Modifica un efecto de un rasgo (evolución dinámica).

        Registra qué ocurrió, por qué y cómo afecta las próximas tiradas.
        """
        rasgo = self.rasgos.get(rasgo_id)
        if not rasgo:
            return False
        for efecto in rasgo.efectos:
            if efecto.contexto == contexto:
                viejo_valor = efecto.valor
                efecto.valor = nuevo_valor
                rasgo.historia_evolucion.append({
                    "fecha": clock_fecha,
                    "contexto": contexto,
                    "cambio": f"{viejo_valor} → {nuevo_valor}",
                    "razon": razon,
                })
                return True
        return False

    def modificadores_para(self, contexto: str) -> dict:
        """Calcula los modificadores totales para un contexto.

        Retorna: {
            "ventaja": bool,
            "desventaja": bool,
            "bonificador": int,
            "detalles": list[str],
        }
        No cuenta dos veces el mismo efecto.
        """
        resultado = {
            "ventaja": False,
            "desventaja": False,
            "bonificador": 0,
            "detalles": [],
        }
        efectos_vistos = set()

        for rasgo in self.rasgos.values():
            for efecto in rasgo.efectos_en_contexto(contexto):
                clave = (efecto.contexto, efecto.tipo.value, efecto.valor)
                if clave in efectos_vistos:
                    continue
                efectos_vistos.add(clave)

                if efecto.tipo == TipoEfecto.VENTAJA:
                    resultado["ventaja"] = True
                    resultado["detalles"].append(f"{rasgo.nombre}: ventaja")
                elif efecto.tipo == TipoEfecto.DESVENTAJA:
                    resultado["desventaja"] = True
                    resultado["detalles"].append(f"{rasgo.nombre}: desventaja")
                elif efecto.tipo == TipoEfecto.BONIFICADOR:
                    resultado["bonificador"] += efecto.valor
                    signo = "+" if efecto.valor >= 0 else ""
                    resultado["detalles"].append(f"{rasgo.nombre}: {signo}{efecto.valor}")

        # Si aplican ambas, se anulan
        if resultado["ventaja"] and resultado["desventaja"]:
            resultado["ventaja"] = False
            resultado["desventaja"] = False
            resultado["detalles"].append("Ventaja y desventaja se anulan")

        return resultado

    def to_dict(self) -> dict:
        return {
            "presupuesto_inicial": self.presupuesto_inicial,
            "rasgos": {rid: r.to_dict() for rid, r in self.rasgos.items()},
        }

    @classmethod
    def from_dict(cls, d: dict) -> "GestorRasgos":
        inst = cls(presupuesto_inicial=d.get("presupuesto_inicial", 2))
        for rid, rd in d.get("rasgos", {}).items():
            inst.rasgos[rid] = Rasgo.from_dict(rd)
        return inst
