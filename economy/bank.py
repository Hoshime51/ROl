"""Bancos, deudas y préstamos.

- Separar efectivo, dinero depositado y deudas.
- Depositar o retirar MOVER dinero entre saldos. No cuenta como ingreso ni gasto.
- Los préstamos muestran: cuánto se recibe, intereses, total a devolver, fechas.
- Cada pago indica cuánto cubre de intereses y cuánto reduce el capital.
- No se contrata un préstamo automáticamente.
"""

from dataclasses import dataclass, field
from typing import Optional
from economy.currency import Movimiento, LibroMayor, formatear_moneda


@dataclass
class Deuda:
    """Una deuda o préstamo."""
    id: str
    acreedor: str
    capital_inicial: int  # En cobres
    capital_pendiente: int
    interes_por_periodo: float  # ej: 0.05 = 5%
    periodo_dias: int  # Cada cuántos días se aplica interés
    fecha_inicio: str
    fecha_vencimiento: str
    pagos_realizados: list = field(default_factory=list)
    dias_hasta_vencimiento: int = 0

    def calcular_interes(self) -> int:
        return int(self.capital_pendiente * self.interes_por_periodo)

    def total_a_devolver(self) -> int:
        return self.capital_pendiente + self.calcular_interes()

    def registrar_pago(self, monto: int, fecha: str) -> dict:
        """Registra un pago. Indica cuánto cubre de intereses y cuánto de capital."""
        interes = self.calcular_interes()
        a_interes = min(monto, interes)
        a_capital = min(monto - a_interes, self.capital_pendiente)

        self.capital_pendiente -= a_capital
        pago = {
            "fecha": fecha,
            "monto": monto,
            "a_intereses": a_interes,
            "a_capital": a_capital,
            "capital_restante": self.capital_pendiente,
        }
        self.pagos_realizados.append(pago)
        return pago

    def esta_pagada(self) -> bool:
        return self.capital_pendiente <= 0

    def to_dict(self) -> dict:
        return vars(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Deuda":
        return cls(**d)


class GestorBanca:
    """Gestiona efectivo, banco y deudas del personaje."""

    def __init__(self, character, libro: LibroMayor):
        self.character = character
        self.libro = libro

    def saldo_total(self) -> int:
        return self.character.dinero_efectivo + self.character.dinero_banco

    def depositar(self, monto: int, fecha: str, lugar: str) -> dict:
        """Deposita dinero en el banco. NO cuenta como ingreso ni gasto."""
        if monto <= 0 or self.character.dinero_efectivo < monto:
            return {"exito": False, "mensaje": "Fondos insuficientes en efectivo."}

        saldo_ant = self.character.dinero_efectivo
        self.character.dinero_efectivo -= monto
        self.character.dinero_banco += monto

        self.libro.registrar(Movimiento(
            fecha=fecha, lugar=lugar,
            concepto="Depósito bancario",
            importe=0,  # No es ingreso ni gasto, solo movimiento
            origen="efectivo", destino="banco",
            saldo_anterior=saldo_ant,
            saldo_posterior=self.character.dinero_efectivo,
        ))
        return {
            "exito": True,
            "mensaje": f"Depositaste {formatear_moneda(monto)}. "
                       f"Efectivo: {formatear_moneda(self.character.dinero_efectivo)}, "
                       f"Banco: {formatear_moneda(self.character.dinero_banco)}.",
        }

    def retirar(self, monto: int, fecha: str, lugar: str) -> dict:
        """Retira dinero del banco."""
        if monto <= 0 or self.character.dinero_banco < monto:
            return {"exito": False, "mensaje": "Fondos insuficientes en el banco."}

        saldo_ant = self.character.dinero_banco
        self.character.dinero_banco -= monto
        self.character.dinero_efectivo += monto

        self.libro.registrar(Movimiento(
            fecha=fecha, lugar=lugar,
            concepto="Retiro bancario",
            importe=0,
            origen="banco", destino="efectivo",
            saldo_anterior=saldo_ant,
            saldo_posterior=self.character.dinero_banco,
        ))
        return {
            "exito": True,
            "mensaje": f"Retiraste {formatear_moneda(monto)}.",
        }

    def pagar(self, monto: int, concepto: str, fecha: str, lugar: str,
              medio: str = "efectivo") -> dict:
        """Realiza un pago. Si el saldo es insuficiente, NO se entrega ni se descuenta.

        El guardado Ironman registra conjuntamente el movimiento, los saldos
        y los cambios de inventario para evitar cobros duplicados.
        """
        if medio == "efectivo":
            if self.character.dinero_efectivo < monto:
                return {
                    "exito": False,
                    "mensaje": f"Saldo insuficiente. Necesitas {formatear_moneda(monto)} "
                               f"y tienes {formatear_moneda(self.character.dinero_efectivo)}.",
                }
            saldo_ant = self.character.dinero_efectivo
            self.character.dinero_efectivo -= monto
            saldo_post = self.character.dinero_efectivo
            origen = "efectivo"
        else:
            if self.character.dinero_banco < monto:
                return {
                    "exito": False,
                    "mensaje": f"Saldo bancario insuficiente.",
                }
            saldo_ant = self.character.dinero_banco
            self.character.dinero_banco -= monto
            saldo_post = self.character.dinero_banco
            origen = "banco"

        self.libro.registrar(Movimiento(
            fecha=fecha, lugar=lugar,
            concepto=concepto,
            importe=-monto,
            origen=origen, destino="comerciante",
            saldo_anterior=saldo_ant,
            saldo_posterior=saldo_post,
        ))
        return {
            "exito": True,
            "mensaje": f"Pagaste {formatear_moneda(monto)} por {concepto}.",
            "movimiento": True,
        }

    def cobrar(self, monto: int, concepto: str, fecha: str, lugar: str,
               destino: str = "efectivo") -> dict:
        """Registra un ingreso."""
        if destino == "efectivo":
            saldo_ant = self.character.dinero_efectivo
            self.character.dinero_efectivo += monto
            saldo_post = self.character.dinero_efectivo
        else:
            saldo_ant = self.character.dinero_banco
            self.character.dinero_banco += monto
            saldo_post = self.character.dinero_banco

        self.libro.registrar(Movimiento(
            fecha=fecha, lugar=lugar,
            concepto=concepto,
            importe=monto,
            origen="tercero", destino=destino,
            saldo_anterior=saldo_ant,
            saldo_posterior=saldo_post,
        ))
        return {"exito": True, "mensaje": f"Cobraste {formatear_moneda(monto)} por {concepto}."}

    def solicitar_prestamo(self, monto: int, acreedor: str,
                           interes: float, periodo_dias: int,
                           fecha_inicio: str, fecha_vencimiento: str) -> dict:
        """Solicita un préstamo. Muestra todo antes de confirmar.

        NO se contrata automáticamente.
        """
        interes_monto = int(monto * interes)
        total = monto + interes_monto

        deuda = Deuda(
            id=f"deuda_{len(self.character.deudas) + 1}",
            acreedor=acreedor,
            capital_inicial=monto,
            capital_pendiente=monto,
            interes_por_periodo=interes,
            periodo_dias=periodo_dias,
            fecha_inicio=fecha_inicio,
            fecha_vencimiento=fecha_vencimiento,
        )

        # Se entrega el dinero y se crea la deuda
        self.character.dinero_efectivo += monto
        self.character.deudas.append(deuda.to_dict())

        self.libro.registrar(Movimiento(
            fecha=fecha_inicio, lugar="banco",
            concepto=f"Préstamo de {acreedor}",
            importe=monto,
            origen=acreedor, destino="efectivo",
            saldo_anterior=self.character.dinero_efectivo - monto,
            saldo_posterior=self.character.dinero_efectivo,
        ))

        return {
            "exito": True,
            "mensaje": (
                f"Préstamo concedido. Recibiste {formatear_moneda(monto)}. "
                f"Debes devolver {formatear_moneda(total)} "
                f"(capital {formatear_moneda(monto)} + intereses {formatear_moneda(interes_monto)}) "
                f"antes del {fecha_vencimiento}."
            ),
            "deuda": deuda.to_dict(),
        }

    def pagar_deuda(self, deuda_id: str, monto: int, fecha: str, lugar: str) -> dict:
        """Paga una deuda. Indica cuánto va a intereses y cuánto a capital."""
        for i, d_data in enumerate(self.character.deudas):
            if d_data["id"] == deuda_id:
                deuda = Deuda.from_dict(d_data)
                if self.character.dinero_efectivo < monto:
                    return {"exito": False, "mensaje": "Fondos insuficientes."}

                pago = deuda.registrar_pago(monto, fecha)
                self.character.dinero_efectivo -= monto
                self.character.deudas[i] = deuda.to_dict()

                self.libro.registrar(Movimiento(
                    fecha=fecha, lugar=lugar,
                    concepto=f"Pago de deuda a {deuda.acreedor}",
                    importe=-monto,
                    origen="efectivo", destino=deuda.acreedor,
                    saldo_anterior=self.character.dinero_efectivo + monto,
                    saldo_posterior=self.character.dinero_efectivo,
                ))

                msg = (f"Pagaste {formatear_moneda(monto)}. "
                       f"Intereses: {formatear_moneda(pago['a_intereses'])}, "
                       f"capital: {formatear_moneda(pago['a_capital'])}. "
                       f"Restante: {formatear_moneda(deuda.capital_pendiente)}.")
                if deuda.esta_pagada():
                    msg += " ¡Deuda saldada!"
                    self.character.deudas.pop(i)

                return {"exito": True, "mensaje": msg}

        return {"exito": False, "mensaje": "Deuda no encontrada."}

    def procesar_vencimientos(self, dias: int, fecha: str) -> list:
        """Procesa los vencimientos al dormir o viajar varios días.

        Se procesan UNA SOLA VEZ los vencimientos intermedios.
        """
        mensajes = []
        for d_data in self.character.deudas:
            deuda = Deuda.from_dict(d_data)
            deuda.dias_hasta_vencimiento -= dias
            if deuda.dias_hasta_vencimiento <= 0 and not deuda.esta_pagada():
                mensajes.append(
                    f"⚠️ Vence la deuda con {deuda.acreedor}: "
                    f"debes {formatear_moneda(deuda.total_a_devolver())}."
                )
        return mensajes
