"""Nivel general y puntos de atributo.

- Al subir de nivel se obtienen puntos para distribuir entre atributos.
- Se registran por SEPARADO de los puntos de rasgos usados al crear el personaje.
"""

from dataclasses import dataclass


# Puntos de atributo por nivel (pendiente de definir cantidad exacta)
PUNTOS_POR_NIVEL = 3


def experiencia_para_nivel(nivel: int) -> int:
    """Experiencia necesaria para alcanzar el siguiente nivel."""
    return 100 * nivel * (nivel + 1) // 2


def verificar_subida_nivel(character) -> bool:
    """Verifica si el personaje sube de nivel. Retorna True si subió."""
    subio = False
    while character.experiencia >= character.experiencia_siguiente:
        character.experiencia -= character.experiencia_siguiente
        character.nivel += 1
        character.atributos.puntos_nivel_pendientes += PUNTOS_POR_NIVEL
        character.experiencia_siguiente = experiencia_para_nivel(character.nivel)
        subio = True
    return subio


def ganar_experiencia(character, cantidad: int) -> list:
    """Otorga experiencia y verifica subidas de nivel.

    Retorna lista de mensajes de eventos (subidas de nivel).
    """
    mensajes = []
    character.experiencia += cantidad
    while character.experiencia >= character.experiencia_siguiente:
        character.experiencia -= character.experiencia_siguiente
        character.nivel += 1
        character.atributos.puntos_nivel_pendientes += PUNTOS_POR_NIVEL
        character.experiencia_siguiente = experiencia_para_nivel(character.nivel)
        mensajes.append(
            f"⬆️ ¡Subiste a nivel {character.nivel}! "
            f"Tienes {character.atributos.puntos_nivel_pendientes} puntos de atributo para distribuir."
        )
    return mensajes
