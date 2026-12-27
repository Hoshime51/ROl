"""Sistema monetario.

- 100 cobres = 1 plata, 100 platas = 1 oro, 100 oros = 1 platino.
- Python opera con cantidades ENTERAS de cobre para que las cuentas cierren.
- La interfaz muestra las denominaciones equivalentes.
"""

from dataclasses import dataclass


# Factores de conversión (en cobres)
COBRE = 1
PLATA = 100
ORO = 100 * PLATA       # 10_000 cobres
PLATINO = 100 * ORO     # 1_000_000 cobres


def formatear_moneda(cobres: int) -> str:
    """Convierte cobres a la denominación legible más alta."""
    if cobres < 0:
        return f"-{formatear_moneda(-cobres)}"

    partes = []
    resto = cobres

    if resto >= PLATINO:
        platino = resto // PLATINO
        partes.append(f"{platino} platino")
        resto %= PLATINO
    if resto >= ORO:
        oro = resto // ORO
        partes.append(f"{oro} oro")
        resto %= ORO
    if resto >= PLATA:
        plata = resto // PLATA
        partes.append(f"{plata} plata")
        resto %= PLATA
    if resto > 0 or not partes:
        partes.append(f"{resto} cobre")

    return ", ".join(partes)


def desglose(cobres: int) -> dict:
    """Desglosa en todas las denominaciones."""
    resto = cobres
    platino = resto // PLATINO
    resto %= PLATINO
    oro = resto // ORO
    resto %= ORO
    plata = resto // PLATA
    resto %= PLATA
    return {
        "platino": platino,
        "oro": oro,
        "plata": plata,
        "cobre": resto,
        "total_cobres": cobres,
    }


@dataclass
class Movimiento:
    """Un movimiento en el libro de contabilidad."""
    fecha: str
    lugar: str
    concepto: str
    importe: int  # En cobres, positivo=ingreso, negativo=gasto
    origen: str   # ej: "efectivo", "banco"
    destino: str  # ej: "comerciante", "banco"
    saldo_anterior: int
    saldo_posterior: int

    def to_dict(self) -> dict:
        return vars(self)


class LibroMayor:
    """Registro de todos los movimientos de dinero.

    Permite consultar fecha, lugar, concepto, importe, origen, destino,
    saldo anterior y posterior.
    """

    def __init__(self):
        self.movimientos: list = []

    def registrar(self, movimiento: Movimiento) -> None:
        self.movimientos.append(movimiento)

    def ultimos(self, n: int = 10) -> list:
        return self.movimientos[-n:]

    def resumen(self) -> dict:
        ingresos = sum(m.importe for m in self.movimientos if m.importe > 0)
        gastos = sum(-m.importe for m in self.movimientos if m.importe < 0)
        return {
            "total_ingresos": ingresos,
            "total_gastos": gastos,
            "balance": ingresos - gastos,
            "cantidad_movimientos": len(self.movimientos),
        }

    def to_dict(self) -> dict:
        return {"movimientos": [m.to_dict() for m in self.movimientos]}

    @classmethod
    def from_dict(cls, d: dict) -> "LibroMayor":
        inst = cls()
        inst.movimientos = [Movimiento(**m) for m in d.get("movimientos", [])]
        return inst
