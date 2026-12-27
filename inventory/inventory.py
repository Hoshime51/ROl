"""Inventario tradicional con límite de peso.

- Lista de objetos por categorías, NO cuadrícula.
- Límite de peso (pendiente: si depende de Fuerza y mochila).
- El armario es obligatorio para usar una prenda como apariencia.
- Equipo estético separado del funcional.
"""

from dataclasses import dataclass, field
from typing import Optional
from inventory.items import Item, TipoItem, obtener_item


# Peso máximo base (pendiente de decidir si depende de Fuerza)
PESO_MAX_BASE = 20.0


@dataclass
class Inventario:
    """Inventario del personaje."""

    items: dict = field(default_factory=dict)  # item_id -> cantidad
    peso_max: float = PESO_MAX_BASE

    def peso_actual(self) -> float:
        total = 0.0
        for item_id, cantidad in self.items.items():
            item = obtener_item(item_id)
            if item:
                total += item.peso * cantidad
        return round(total, 2)

    def espacio_disponible(self) -> float:
        return round(self.peso_max - self.peso_actual(), 2)

    def puede_agregar(self, item_id: str, cantidad: int = 1) -> bool:
        item = obtener_item(item_id)
        if not item:
            return False
        return self.peso_actual() + item.peso * cantidad <= self.peso_max

    def agregar(self, item_id: str, cantidad: int = 1) -> bool:
        if not self.puede_agregar(item_id, cantidad):
            return False
        self.items[item_id] = self.items.get(item_id, 0) + cantidad
        return True

    def quitar(self, item_id: str, cantidad: int = 1) -> bool:
        if self.items.get(item_id, 0) < cantidad:
            return False
        self.items[item_id] -= cantidad
        if self.items[item_id] <= 0:
            del self.items[item_id]
        return True

    def cantidad(self, item_id: str) -> int:
        return self.items.get(item_id, 0)

    def listar_por_categoria(self) -> dict:
        """Agrupa los items por categoría."""
        categorias = {}
        for item_id, cantidad in self.items.items():
            item = obtener_item(item_id)
            if not item:
                continue
            cat = item.tipo.value
            if cat not in categorias:
                categorias[cat] = []
            categorias[cat].append({
                "item": item,
                "cantidad": cantidad,
                "peso_total": round(item.peso * cantidad, 2),
            })
        return categorias

    def to_dict(self) -> dict:
        return {"items": self.items, "peso_max": self.peso_max}

    @classmethod
    def from_dict(cls, d: dict) -> "Inventario":
        return cls(items=d.get("items", {}), peso_max=d.get("peso_max", PESO_MAX_BASE))


@dataclass
class Equipo:
    """Equipo funcional y estético separado.

    - Solo el equipo FUNCIONAL aporta bonificaciones, penalizaciones y pasivas.
    - La APARIENCIA elegida se guarda con la partida y se refleja en el retrato.
    - ARMARIO OBLIGATORIO: para usar una prenda como apariencia hay que
      conservar al menos una copia en el armario.
    """

    funcional: dict = field(default_factory=dict)  # slot -> item_id
    estetico: dict = field(default_factory=dict)   # slot -> item_id (debe estar en armario)
    armario: dict = field(default_factory=dict)    # item_id -> cantidad

    def equipar_funcional(self, item_id: str, character) -> dict:
        """Equipa una pieza funcional. Recalcula estadísticas."""
        item = obtener_item(item_id)
        if not item or not item.slot:
            return {"exito": False, "mensaje": "No se puede equipar ese objeto."}

        # Desequipar lo anterior en ese slot
        anterior_id = self.funcional.get(item.slot)
        if anterior_id:
            character.inventario[item_id] = character.inventario.get(item_id, 0) + 1

        # Quitar del inventario y equipar
        if not character.inventario.get(item_id, 0) > 0:
            return {"exito": False, "mensaje": "No tienes ese objeto."}

        # Verificar requisitos (ej: armario para estéticos no aplica acá)
        character.inventario[item_id] = character.inventario.get(item_id, 0) - 1
        if character.inventario[item_id] <= 0:
            del character.inventario[item_id]

        self.funcional[item.slot] = item_id
        self._recalcular_stats(character)

        return {
            "exito": True,
            "mensaje": f"Equipaste {item.nombre}.",
            "stats_cambiadas": item.stats,
        }

    def desequipar_funcional(self, slot: str, character) -> dict:
        item_id = self.funcional.pop(slot, None)
        if not item_id:
            return {"exito": False, "mensaje": "No hay nada equipado ahí."}

        # Devolver al inventario
        inv = character.inventario
        inv[item_id] = inv.get(item_id, 0) + 1
        self._recalcular_stats(character)

        item = obtener_item(item_id)
        return {"exito": True, "mensaje": f"Desequipaste {item.nombre if item else item_id}."}

    def elegir_apariencia(self, slot: str, item_id: str, character) -> dict:
        """Elige qué ropa se VE, independientemente del equipo funcional.

        ARMARIO OBLIGATORIO: debe haber al menos una copia en el armario.
        """
        if self.armario.get(item_id, 0) <= 0:
            return {
                "exito": False,
                "mensaje": "Debes conservar al menos una copia en el armario para usarla como apariencia.",
            }

        item = obtener_item(item_id)
        if not item:
            return {"exito": False, "mensaje": "Objeto no encontrado."}

        self.estetico[slot] = item_id
        return {
            "exito": True,
            "mensaje": f"Ahora se ve: {item.apariencia_descripcion or item.nombre}. "
                       f"Tus estadísticas no cambian (solo el equipo funcional afecta).",
        }

    def quitar_apariencia(self, slot: str) -> dict:
        """Quita la elección estética. Vuelve a verse la pieza funcional."""
        item_id = self.estetico.pop(slot, None)
        if not item_id:
            return {"exito": False, "mensaje": "No había apariencia personalizada ahí."}
        return {
            "exito": True,
            "mensaje": "Apariencia restablecida. Ahora se ve la pieza funcional.",
        }

    def guardar_en_armario(self, item_id: str, cantidad: int, character) -> dict:
        """Guarda ropa en el armario."""
        if character.inventario.get(item_id, 0) < cantidad:
            return {"exito": False, "mensaje": "No tienes esa cantidad."}

        character.inventario[item_id] -= cantidad
        if character.inventario[item_id] <= 0:
            del character.inventario[item_id]

        self.armario[item_id] = self.armario.get(item_id, 0) + cantidad
        item = obtener_item(item_id)
        return {"exito": True, "mensaje": f"Guardaste {item.nombre if item else item_id} en el armario."}

    def retirar_del_armario(self, item_id: str, cantidad: int, character) -> dict:
        """Retira del armario.

        Si se retira la última copia de una prenda que se está mostrando,
        deja de estar disponible y vuelve a verse la pieza funcional.
        """
        if self.armario.get(item_id, 0) < cantidad:
            return {"exito": False, "mensaje": "No hay esa cantidad en el armario."}

        # Advertir si se está mostrando
        en_uso = item_id in self.estetico.values()
        queda = self.armario[item_id] - cantidad

        self.armario[item_id] = queda
        if queda <= 0:
            del self.armario[item_id]
            # Si era la última copia y se está mostrando, se quita la apariencia
            if en_uso:
                for slot, iid in list(self.estetico.items()):
                    if iid == item_id:
                        del self.estetico[slot]

        # Devolver al inventario
        character.inventario[item_id] = character.inventario.get(item_id, 0) + cantidad

        msg = f"Retiraste del armario."
        if en_uso and queda <= 0:
            msg += " Era la última copia: la apariencia vuelve a la pieza funcional."
        return {"exito": True, "mensaje": msg}

    def _recalcular_stats(self, character) -> None:
        """Recalcula los valores efectivos al equipar/quitar.

        Guardar y cargar NO duplica los efectos.
        """
        bonus_total = {}
        for slot, item_id in self.funcional.items():
            item = obtener_item(item_id)
            if item:
                for attr, val in item.stats.items():
                    bonus_total[attr] = bonus_total.get(attr, 0) + val

        character.atributos.aplicar_equipo(bonus_total)

        # Aplicar penalizaciones de maná máximo (ej: anillo del azahar -5 maná)
        mana_max_base = 50
        for slot, item_id in self.funcional.items():
            item = obtener_item(item_id)
            if item and item.id == "anillo_azahar":
                mana_max_base -= 5
        character.mana_max = max(10, mana_max_base)
        character.mana = min(character.mana, character.mana_max)

    def apariencia_actual(self) -> dict:
        """Devuelve qué se ve en cada slot (estético si hay, si no funcional)."""
        resultado = {}
        todos_slots = set(self.funcional.keys()) | set(self.estetico.keys())
        for slot in todos_slots:
            if slot in self.estetico:
                item = obtener_item(self.estetico[slot])
                resultado[slot] = {
                    "item_id": self.estetico[slot],
                    "descripcion": item.apariencia_descripcion if item else "?",
                    "fuente": "estetico",
                }
            elif slot in self.funcional:
                item = obtener_item(self.funcional[slot])
                resultado[slot] = {
                    "item_id": self.funcional[slot],
                    "descripcion": item.nombre if item else "?",
                    "fuente": "funcional",
                }
        return resultado

    def to_dict(self) -> dict:
        return {
            "funcional": self.funcional,
            "estetico": self.estetico,
            "armario": self.armario,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Equipo":
        return cls(
            funcional=d.get("funcional", {}),
            estetico=d.get("estetico", {}),
            armario=d.get("armario", {}),
        )
