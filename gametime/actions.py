"""Tiempo por acciones y saltos temporales voluntarios.

- El reloj SOLO avanza cuando se realiza una acción que consume tiempo.
- Pensar, leer, consultar el mapa: NO avanza el tiempo.
- No avanza mientras el juego está cerrado ni durante esperas de API/ComfyUI.
- Python aplica UNA SOLA VEZ la duración de cada acción.
- Saltos temporales: elegir actividad y duración (días a meses).
  Si ocurre algo importante, el salto se DETIENE para que el jugador decida.
"""

from dataclasses import dataclass, field
from typing import Optional, Callable


@dataclass
class AccionTiempo:
    """Una acción que consume tiempo de juego."""
    nombre: str
    minutos: int
    descripcion: str = ""
    costo_energia: int = 0
    costo_mana: int = 0

    # Callbacks para procesar lo que ocurre durante el intervalo
    al_completar: Optional[Callable] = None


# Acciones predefinidas
ACCIONES_COMUNES = {
    "explorar": AccionTiempo("Explorar la zona", 30, "Recorres los alrededores.", 5),
    "conversar": AccionTiempo("Conversar", 15, "Charlas con alguien.", 0),
    "entrenar": AccionTiempo("Entrenar", 120, "Prácticas una habilidad.", 20),
    "estudiar": AccionTiempo("Estudiar", 60, "Lees y estudias.", 5),
    "trabajar": AccionTiempo("Trabajar", 240, "Jornada laboral.", 30),
    "descansar": AccionTiempo("Descansar", 60, "Descansas un rato.", -10),
    "comer": AccionTiempo("Comer", 30, "Comes y bebes.", 0),
    "dormir": AccionTiempo("Dormir", 480, "Duermes toda la noche.", -100),
    "viajar_corto": AccionTiempo("Viajar (tramo corto)", 60, "Viajas a un lugar cercano.", 10),
    "meditar": AccionTiempo("Meditar", 30, "Meditas y recuperas maná.", 0),
    "esperar": AccionTiempo("Esperar", 60, "Esperas que algo suceda.", 0),
}


@dataclass
class SaltoTemporal:
    """Un salto temporal voluntario (días a meses)."""
    id: str
    actividad: str
    dias_totales: int
    dias_procesados: int = 0
    hora_inicio: str = ""
    fecha_fin_prevista: str = ""
    gastos_estimados: int = 0
    gastos_procesados: int = 0

    # Si se interrumpe
    interrumpido: bool = False
    razon_interrupcion: Optional[str] = None
    evento_interrupcion: Optional[dict] = None

    # Resumen al terminar
    resumen_progreso: list = field(default_factory=list)
    resumen_movimientos: list = field(default_factory=list)
    resumen_noticias: list = field(default_factory=list)

    def progreso(self) -> float:
        if self.dias_totales == 0:
            return 1.0
        return self.dias_procesados / self.dias_totales

    def dias_restantes(self) -> int:
        return self.dias_totales - self.dias_procesados

    def to_dict(self) -> dict:
        return vars(self)

    @classmethod
    def from_dict(cls, d: dict) -> "SaltoTemporal":
        return cls(**d)


def procesar_salto_temporal(salto: SaltoTemporal, character, estado,
                            rng, max_dias_por_tick: int = 1) -> dict:
    """Procesa un día del salto temporal.

    Procesa en orden: entrenamiento, descansos, ingresos, gastos, vencimientos.
    Si ocurre algo importante, se DETIENE.
    """
    from needs.needs import Necesidades
    from progression.domain import registrar_practica

    resultado = {
        "continuar": True,
        "interrumpido": False,
        "evento": None,
        "mensajes": [],
    }

    dias_a_procesar = min(max_dias_por_tick, salto.dias_restantes())

    for _ in range(dias_a_procesar):
        # 1. Avanzar el reloj un día
        estado.clock = estado.clock.avanzar(24 * 60)
        salto.dias_procesados += 1

        # 2. Procesar la actividad
        if salto.actividad == "entrenar_esgrima":
            msg = registrar_practica(character, "desviar_estocada")
            if msg:
                resultado["mensajes"].append(msg)
                salto.resumen_progreso.append(msg)

        elif salto.actividad == "trabajar":
            # Income diario
            salario = 100  # 1 plata por día (provisional)
            character.dinero_efectivo += salario
            salto.gastos_procesados -= salario  # Ingreso negativo en gastos
            salto.resumen_movimientos.append(f"Día {salto.dias_procesados}: +{salario} cobres (salario)")

        # 3. Necesidades diarias
        avisos = Necesidades.procesar_tiempo(character, 24 * 60)
        resultado["mensajes"].extend(avisos)

        # 4. Gastos diarios (comida, alojamiento)
        gasto_diario = 20  # provisional
        if character.dinero_efectivo >= gasto_diario:
            character.dinero_efectivo -= gasto_diario
            salto.gastos_procesados += gasto_diario
        else:
            resultado["mensajes"].append("⚠️ No tienes dinero para tus gastos básicos.")

        # 5. Verificar eventos importantes que interrumpen el salto
        # Ej: un Despertar se activa
        if (salto.actividad == "entrenar_esgrima"
                and salto.dias_procesados == 12
                and not character.primer_despertar_realizado):
            salto.interrumpido = True
            salto.razon_interrupcion = "¡Un Despertar se activa!"
            salto.evento_interrupcion = {"tipo": "despertar"}
            resultado["interrumpido"] = True
            resultado["evento"] = {"tipo": "despertar"}
            resultado["continuar"] = False
            break

        # Envejecimiento diario
        character.envejecer(1.0 / 360)  # 1 día = 1/360 de año

        if character.puede_envejecer_morir():
            salto.interrumpido = True
            salto.razon_interrupcion = "La vejez te alcanza..."
            resultado["interrumpido"] = True
            resultado["continuar"] = False
            break

        # Verificar si el salto terminó
        if salto.dias_procesados >= salto.dias_totales:
            resultado["continuar"] = False
            break

    return resultado
