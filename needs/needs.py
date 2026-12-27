"""Necesidades cotidianas simplificadas.

- Tres barras visibles: Vida, Maná, Energía (0-100).
- Hambre y sed en UN solo indicador de saciedad.
- Higiene como estado ocasional (no barra).
- Heridas, enfermedades y efectos solo cuando están activos.
- Ánimo en manos de la jugadora y la narración (sin barra).
- Las necesidades solo cambian al realizar acciones o avanzar el tiempo.
"""

from dataclasses import dataclass


@dataclass
class Necesidades:
    """Gestiona las necesidades del personaje."""

    @staticmethod
    def procesar_tiempo(character, minutos: int) -> list:
        """Procesa el paso del tiempo sobre las necesidades.

        Retorna lista de avisos (ej: hambre, cansancio).
        """
        avisos = []
        horas = minutos / 60

        # Saciedad baja con el tiempo
        reducir_saciedad = int(horas * 2)  # 2 puntos por hora
        character.saciedad = max(0, character.saciedad - reducir_saciedad)

        if character.saciedad < 20:
            avisos.append("⚠️ Tienes mucha hambre y sed. Las acciones físicas cuestan más energía.")
        elif character.saciedad < 40:
            avisos.append("💭 Empiezas a sentir hambre.")

        # Energía baja con el tiempo (más rápido si hay hambre)
        factor_hambre = 1.5 if character.saciedad < 30 else 1.0
        reducir_energia = int(horas * 3 * factor_hambre)
        character.energia = max(0, character.energia - reducir_energia)

        if character.energia < 15:
            avisos.append("😴 Estás agotado. Deberías dormir.")
        elif character.energia < 30:
            avisos.append("🥱 Empiezas a sentir cansancio.")

        # Regeneración de maná (lenta, afecta por raza)
        character.recuperar_mana(int(horas * 2))

        return avisos

    @staticmethod
    def dormir(character, horas: int = 8) -> dict:
        """Dormir recupera energía y avanza el reloj."""
        energia_recuperada = horas * 12
        character.recuperar_energia(energia_recuperada)
        character.recuperar_mana(horas * 3)

        # Procesar el tiempo que pasa
        avisos = Necesidades.procesar_tiempo(character, horas * 60)

        return {
            "energia_recuperada": energia_recuperada,
            "avisos": avisos,
            "mensaje": f"Dormiste {horas} horas. Energía: {character.energia}/{character.energia_max}.",
        }

    @staticmethod
    def comer(character, nutrición: int = 30) -> dict:
        """Comer recupera saciedad."""
        character.comer(nutrición)
        return {
            "mensaje": f"Comes y bebes. Saciedad: {character.saciedad}/100.",
        }

    @staticmethod
    def asearse(character) -> dict:
        """Asearse elimina estados de higiene."""
        estados_higiene = ["embarrada", "sudada", "desaliñada"]
        eliminados = [e for e in character.estados if e in estados_higiene]
        character.estados = [e for e in character.estados if e not in estados_higiene]
        return {
            "mensaje": "Te aseas y cambias de ropa." if eliminados else "Ya estabas limpio/a.",
            "estados_eliminados": eliminados,
        }

    @staticmethod
    def accion_compuesta_posada(character, precio: int) -> dict:
        """'Cenar, asearme y dormir' en una sola acción.

        Muestra el precio total y la hora de despertar antes de confirmar.
        Python comprueba el saldo y aplica todo UNA SOLA VEZ.
        """
        from economy.currency import formatear_moneda

        if character.dinero_efectivo < precio:
            return {
                "exito": False,
                "mensaje": f"No tienes suficiente dinero. Necesitas {formatear_moneda(precio)}.",
            }

        character.dinero_efectivo -= precio
        Necesidades.comer(character, 40)
        Necesidades.asearse(character)
        resultado_sueno = Necesidades.dormir(character, 8)

        return {
            "exito": True,
            "mensaje": f"Cenaste, te aseaste y dormiste. "
                       f"Pagaste {formatear_moneda(precio)}. "
                       f"{resultado_sueno['mensaje']}",
            "avisos": resultado_sueno["avisos"],
        }
