"""Motor principal de Valdeluz.

Coordina todos los sistemas: estado, personaje, mundo, NPCs, economía,
combate, progresión, magia, tiempo y persistencia Ironman.

Cada acción del jugador:
1. Se valida en Python.
2. Se calcula el resultado UNA SOLA VEZ.
3. Se guarda de forma TRANSACCIONAL (acción + consecuencias juntas).
4. Recién después se muestra el resultado.
"""

import os
import random
import uuid
from typing import Optional, List, Dict, Any

from config import SAVES_DIR
from core.state import GameState
from core.clock import Clock
from core.persistence import SaveGame, list_saves
from character.character import Character
from character.races import obtener_raza, listar_razas, RAZAS_INICIALES
from character.traits import Rasgo, GestorRasgos, TipoRasgo, TipoEfecto, EfectoRasgo
from character.attributes import Attributes, ATRIBUTOS, NOMBRES_ATRIBUTOS
from rules.dice import tirar_d20, tirada_con_rasgos, TipoTirada, accion_segura
from rules.combat import EstadoCombate, Combatiente, calcular_dano, ComandoCombate, decidir_accion_companero
from progression.levels import ganar_experiencia, verificar_subida_nivel
from progression.domain import registrar_practica, DominioHabilidad
from progression.awakening import generar_despertar, elegir_carta, Despertar, NOMBRES_RAREZA
from magic.spells import evaluar_creacion_hechizo, crear_hechizo, lancer_hechizo, HECHIZOS_EJEMPLO
from economy.currency import formatear_moneda, LibroMayor, desglose
from economy.bank import GestorBanca
from inventory.items import obtener_item, ITEMS_INICIALES, TipoItem
from inventory.inventory import Inventario, Equipo
from world.map import MAPA_INICIAL, obtener_ubicacion, ubicaciones_conocidas_por_origen, Plano
from world.travel import crear_viaje, avanzar_viaje, resolver_interrupcion, MedioTransporte, Viaje
from world.planes import cruzar_plano, verificar_regreso_disponible, CONEXIONES_PLANOS
from world.events import GestorEventos, crear_evento_guerra_grano
from npc.npc import NPC, crear_npcs_iniciales, EstadoNPC
from npc.memory import ImportanciaRecuerdo
from npc.relationships import DimensionRelacion
from needs.needs import Necesidades
from gametime.actions import ACCIONES_COMUNES, SaltoTemporal, procesar_salto_temporal
from services.mistral import MistralService


class Game:
    """Motor principal del juego."""

    def __init__(self):
        self.state: Optional[GameState] = None
        self.save: Optional[SaveGame] = None
        self.rng = random.Random()
        self.mistral = MistralService()
        self.libro: Optional[LibroMayor] = None
        self.banca: Optional[GestorBanca] = None
        self.inventario: Optional[Inventario] = None
        self.equipo: Optional[Equipo] = None
        self.eventos: Optional[GestorEventos] = None
        self.combate_actual: Optional[EstadoCombate] = None

    # === Gestión de partidas ===

    def lista_partidas(self) -> list:
        return list_saves(SAVES_DIR)

    def nueva_partida(self, nombre_partida: str) -> str:
        """Crea una nueva partida."""
        save_filename = f"{nombre_partida.lower().replace(' ', '_')}.db"
        save_path = os.path.join(SAVES_DIR, save_filename)

        if os.path.exists(save_path):
            return f"Ya existe una partida con ese nombre."

        self.state = GameState()
        self.state.clock = Clock(dia=1, mes=0, anio=1, hora=8, minuto=0)
        self.save = SaveGame(save_path)
        self.libro = LibroMayor()
        self.eventos = GestorEventos()
        self.inventario = Inventario()
        self.equipo = Equipo()

        return f"Partida '{nombre_partida}' creada. Ahora crea tu personaje."

    def cargar_partida(self, nombre_partida: str) -> str:
        """Carga una partida existente."""
        save_filename = f"{nombre_partida.lower().replace(' ', '_')}.db"
        save_path = os.path.join(SAVES_DIR, save_filename)

        if not os.path.exists(save_path):
            return "No existe esa partida."

        self.save = SaveGame(save_path)
        data = self.save.load_state()
        if not data:
            return "El guardado está corrupto o vacío."

        self.state = GameState.from_dict(data)

        # Reconstruir sistemas desde el estado
        self.libro = LibroMayor.from_dict(self.state.mundo.get("libro_mayor", {}))
        self.eventos = GestorEventos.from_dict(self.state.mundo.get("eventos", {}))

        if self.state.character:
            char = Character.from_dict(self.state.character)
            # Normalizar inventario: puede venir como dict plano o formato Inventario
            inv_data = char.inventario
            if isinstance(inv_data, dict) and "items" in inv_data:
                inv_items = inv_data["items"]
                peso_max = inv_data.get("peso_max", 20.0)
            else:
                inv_items = inv_data if isinstance(inv_data, dict) else {}
                peso_max = 20.0
            self.inventario = Inventario(items=dict(inv_items), peso_max=peso_max)
            self.equipo = Equipo.from_dict({
                "funcional": char.equipo_funcional,
                "estetico": char.equipo_estetico,
                "armario": char.armario,
            })
            self.banca = GestorBanca(char, self.libro)

        if self.state.terminada:
            return f"Esta partida terminó ({self.state.causa_muerte}). No se puede reanudar."

        return f"Partida cargada. {self.state.character.get('nombre', '?')} — {self.state.clock.fecha_str()}"

    def _guardar(self, action_type: str = "", action_data: dict = None,
                 result_data: dict = None) -> bool:
        """Guarda el estado de forma transaccional."""
        if not self.save or not self.state:
            return False

        # Sincronizar sistemas al estado
        if self.state.character:
            char = Character.from_dict(self.state.character)
            # Mantener inventario como dict plano {item_id: cantidad}
            if self.inventario:
                char.inventario = dict(self.inventario.items)
            if self.equipo:
                char.equipo_funcional = self.equipo.funcional
                char.equipo_estetico = self.equipo.estetico
                char.armario = self.equipo.armario
            self.state.character = char.to_dict()

        self.state.mundo["libro_mayor"] = self.libro.to_dict() if self.libro else {}
        self.state.mundo["eventos"] = self.eventos.to_dict() if self.eventos else {}

        if self.combate_actual:
            self.state.flags["combate_en_curso"] = self.combate_actual.to_dict()

        try:
            self.save.save_state(
                self.state.to_dict(),
                action_type=action_type,
                action_data=action_data,
                result_data=result_data,
            )
            return True
        except Exception as e:
            print(f"❌ Error al guardar: {e}. Reintentando...")
            return False

    # === Creación de personaje ===

    def crear_personaje(self, datos: dict) -> str:
        """Crea el personaje a partir de la hoja de personaje.

        La hoja determina el punto de partida.
        """
        char = Character()

        char.nombre = datos.get("nombre", "Sin nombre")
        char.edad = datos.get("edad", 18)
        char.edad_biologica = char.edad
        char.apariencia = datos.get("apariencia", "")
        char.genero = datos.get("genero", "")
        char.raza_origen_id = datos.get("raza_id", "humano")
        char.raza_actual_id = char.raza_origen_id
        char.familia = datos.get("familia", "")
        char.clase_social = datos.get("clase_social", "común")
        char.clase_personaje = datos.get("clase_personaje", "aventurero")
        char.historia = datos.get("historia", "")

        # Atributos: automáticos según raza + clase (o manuales si se proveen)
        from character.classes import calcular_atributos, calcular_afinidades, obtener_clase
        if datos.get("atributos"):
            # Modo manual (legacy / avanzado)
            attrs_base = datos["atributos"]
            for attr in ATRIBUTOS:
                char.atributos.base[attr] = attrs_base.get(attr, 10)
        else:
            # Modo automático: base 8 + racial + clase
            char.atributos.base = calcular_atributos(char.raza_actual_id, char.clase_personaje)

        # Rasgos
        rasgos_ids = datos.get("rasgos", [])
        for rasgo_data in rasgos_ids:
            if isinstance(rasgo_data, dict):
                rasgo = Rasgo.from_dict(rasgo_data)
                char.rasgos.agregar(rasgo, permitir_deficit=True)

        # Afinidades mágicas: automáticas según raza + clase (o manuales)
        if datos.get("afinidades"):
            char.afinidades_magicas = datos["afinidades"]
        else:
            char.afinidades_magicas = calcular_afinidades(char.raza_actual_id, char.clase_personaje)

        # Dinero inicial según clase social (provisional)
        dinero_inicial = {
            "pobre": 50,
            "común": 200,
            "acomodada": 1000,
            "noble": 5000,
        }.get(char.clase_social, 200)
        char.dinero_efectivo = dinero_inicial

        # Equipo inicial según clase + básicos
        clase = obtener_clase(char.clase_personaje)
        char.inventario = {"pan": 2, "antorcha": 1}
        if clase:
            for item_id, cantidad in clase.equipo_inicial.items():
                char.inventario[item_id] = char.inventario.get(item_id, 0) + cantidad

        # Lugares conocidos por origen
        char.lugares_conocidos = ubicaciones_conocidas_por_origen(
            char.raza_origen_id, char.historia, char.clase_social
        )
        char.ubicacion_actual = "ciudad_valdeluz"

        # Vida y maná según raza, atributos y bonuses de clase
        raza = obtener_raza(char.raza_actual_id)
        bonus_vida = clase.bonus_vida if clase else 0
        bonus_mana = clase.bonus_mana if clase else 0
        char.vida_max = 80 + char.atributos.efectivo("CON") * 2 + bonus_vida
        char.vida = char.vida_max
        char.mana_max = 30 + char.atributos.efectivo("INT") * 2 + char.atributos.efectivo("SAB") + bonus_mana
        char.mana = char.mana_max

        self.state.character = char.to_dict()
        self.inventario = Inventario(items=dict(char.inventario))
        self.equipo = Equipo()
        self.banca = GestorBanca(char, self.libro)

        # Crear NPCs iniciales
        self.state.npcs = {
            nid: npc.to_dict() for nid, npc in crear_npcs_iniciales().items()
        }

        # Guardar la creación
        self._guardar("crear_personaje", datos, {"personaje": char.nombre})

        return (f"✅ Personaje creado: {char.nombre}, {char.edad} años, "
                f"{raza.nombre if raza else 'Humano'}. "
                f"Comienzas en {char.ubicacion_actual}. "
                f"Dinero: {formatear_moneda(char.dinero_efectivo)}.")

    # === Acciones de juego ===

    def _get_char(self) -> Optional[Character]:
        if not self.state or not self.state.character:
            return None
        return Character.from_dict(self.state.character)

    def _sync_char(self, char: Character) -> None:
        # Normalizar inventario a dict plano
        inv = char.inventario
        if isinstance(inv, dict) and "items" in inv:
            char.inventario = inv["items"]
        self.state.character = char.to_dict()
        if self.inventario:
            self.inventario.items = dict(char.inventario)

    def accion_explorar(self) -> str:
        """Explora la zona actual."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        accion = ACCIONES_COMUNES["explorar"]
        if not char.gastar_energia(accion.costo_energia):
            return "Estás demasiado agotado para explorar."

        # Avanzar tiempo
        self.state.clock = self.state.clock.avanzar(accion.minutos)

        # Procesar necesidades
        avisos = Necesidades.procesar_tiempo(char, accion.minutos)

        # Tirada de percepción para descubrir algo
        resultado = tirada_con_rasgos(
            char, "exploracion", "SAB", 12,
            "Explorar la zona", "Podrías perderte o alertar a alguien.",
            rng=self.rng,
        )

        mensaje = resultado.desglose_str()

        if resultado.exito:
            # Descubrir algo
            ubicacion = obtener_ubicacion(char.ubicacion_actual, self.state.mundo)
            if ubicacion and ubicacion.conexiones:
                nueva = self.rng.choice(ubicacion.conexiones)
                if nueva not in char.lugares_conocidos:
                    char.lugares_conocidos.append(nueva)
                    ubicacion_nueva = MAPA_INICIAL.get(nueva)
                    nombre = ubicacion_nueva.nombre if ubicacion_nueva else nueva
                    mensaje += f"\n🔍 ¡Descubriste: {nombre}!"
            mensaje += "\nNo encuentras nada inusual, pero conheces mejor la zona."
        else:
            mensaje += "\nNo encuentras nada de interés."

        for aviso in avisos:
            mensaje += f"\n{aviso}"

        self._sync_char(char)
        self._guardar("explorar", {"accion": "explorar"}, {"resultado": resultado.to_dict()})

        # Narrar con Mistral si está disponible
        if self.mistral.disponible:
            narracion = self.mistral.narrar_resultado(
                "Explorar la zona", {"exito": resultado.exito}, {"lugar": char.ubicacion_actual}
            )
            mensaje += f"\n\n{narracion}"

        return mensaje

    def accion_descansar(self, horas: int = 1) -> str:
        """Descansa para recuperar energía."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        minutos = horas * 60
        self.state.clock = self.state.clock.avanzar(minutos)
        char.recuperar_energia(horas * 10)
        avisos = Necesidades.procesar_tiempo(char, minutos)

        self._sync_char(char)
        self._guardar("descansar", {"horas": horas}, {})

        msg = f"Descansas {horas} hora(s). Energía: {char.energia}/{char.energia_max}."
        for aviso in avisos:
            msg += f"\n{aviso}"
        return msg

    def accion_dormir(self, horas: int = 8) -> str:
        """Duerme en una posada o al aire libre."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        # Verificar si está en una posada
        ubicacion = obtener_ubicacion(char.ubicacion_actual, self.state.mundo)
        en_posada = ubicacion and "posada" in ubicacion.servicios

        costo = 0
        if en_posada:
            costo = 80  # 80 cobres por noche (provisional)
            if char.dinero_efectivo < costo:
                return f"No tienes dinero para la posada. Necesitas {formatear_moneda(costo)}."
            char.dinero_efectivo -= costo

        self.state.clock = self.state.clock.avanzar(horas * 60)
        resultado = Necesidades.dormir(char, horas)

        # Procesar vencimientos de deudas
        if self.banca:
            mensajes_deuda = self.banca.procesar_vencimientos(horas // 24, self.state.clock.fecha_corta())
            for m in mensajes_deuda:
                resultado["avisos"].append(m)

        self._sync_char(char)
        self._guardar("dormir", {"horas": horas, "costo": costo}, resultado)

        msg = resultado["mensaje"]
        if costo:
            msg += f" Pagaste {formatear_moneda(costo)}."
        for aviso in resultado["avisos"]:
            msg += f"\n{aviso}"
        msg += f"\n\n📅 {self.state.clock.fecha_str()}"
        return msg

    def accion_comer(self) -> str:
        """Come algo del inventario."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        # Buscar comida en el inventario
        comida = None
        for item_id in char.inventario:
            item = obtener_item(item_id)
            if item and item.tipo == TipoItem.CONSUMIBLE and "saciedad" in item.efecto_consumible:
                comida = item
                break

        if not comida:
            return "No tienes comida. Compra algo en una tienda."

        # Consumir
        char.inventario[comida.id] -= 1
        if char.inventario[comida.id] <= 0:
            del char.inventario[comida.id]

        self.state.clock = self.state.clock.avanzar(30)
        resultado = Necesidades.comer(char, comida.efecto_consumible.get("saciedad", 20))

        self._sync_char(char)
        self._guardar("comer", {"item": comida.id}, resultado)

        return resultado["mensaje"]

    def accion_hablar(self, npc_id: str, mensaje: str) -> str:
        """Habla con un NPC."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        npc_data = self.state.npcs.get(npc_id)
        if not npc_data:
            return "No hay nadie así aquí."

        npc = NPC.from_dict(npc_data)
        if not npc.esta_vivo():
            return f"{npc.nombre} ya no está."

        # Avanzar tiempo
        self.state.clock = self.state.clock.avanzar(15)

        # Obtener recuerdos relevantes
        minuto_actual = self.state.clock.total_minutos()
        recuerdos = npc.memoria.recuerdos_relevantes_para(mensaje, minuto_actual)

        # Generar diálogo con Mistral
        dialogo = self.mistral.generar_dialogo_npc(
            npc.to_dict(),
            [r.to_dict() for r in recuerdos],
            mensaje,
            {"ubicacion": char.ubicacion_actual},
        )

        # Registrar el hecho en la memoria del NPC
        hecho_id = f"conv_{uuid.uuid4().hex[:8]}"
        self.state.registrar_hecho({
            "id": hecho_id,
            "tipo": "conversacion",
            "descripcion": f"Conversación con {char.nombre}: '{mensaje}'",
            "participantes": [npc_id],
        })
        npc.registrar_hecho(
            hecho_id,
            f"{char.nombre} me dijo: '{mensaje}'",
            ImportanciaRecuerdo.COTIDIANO,
            minuto_actual,
        )

        # La relación puede cambiar ligeramente por interactuar
        npc.relacion_con_protagonista.modificar(DimensionRelacion.CONFIANZA, 1)

        # Guardar NPC actualizado
        self.state.npcs[npc_id] = npc.to_dict()
        self._sync_char(char)
        self._guardar("hablar", {"npc": npc_id, "mensaje": mensaje}, dialogo)

        return (f"💬 {npc.nombre} ({dialogo.get('expresion', 'neutral')}):\n"
                f"\"{dialogo.get('dialogo', '...')}\"\n"
                f"   *{dialogo.get('pose', '')}, mirada {dialogo.get('mirada', '')}*")

    def accion_ver_ficha(self) -> str:
        """Muestra la ficha del personaje."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        raza = char.raza_actual()
        attrs = char.atributos.todos_efectivos()

        lineas = [
            f"═══ {char.nombre} ═══",
            f"{char.edad} años ({char.edad_biologica} biológicos) — {raza.nombre if raza else '?'}",
            f"{char.clase_personaje} / Clase social: {char.clase_social}",
            f"Nivel {char.nivel} — EXP: {char.experiencia}/{char.experiencia_siguiente}",
            "",
            "── Atributos ──",
        ]
        for attr in ATRIBUTOS:
            valor = attrs[attr]
            mod = char.atributos.modificador(attr)
            lineas.append(f"  {NOMBRES_ATRIBUTOS[attr]:12s} {valor:3d} ({mod:+d})")

        lineas += [
            "",
            "── Estado ──",
            f"  ❤️ Vida:   {char.vida}/{char.vida_max}",
            f"  🔮 Maná:   {char.mana}/{char.mana_max}",
            f"  ⚡ Energía: {char.energia}/{char.energia_max}",
            f"  🍞 Saciedad: {char.saciedad}/100",
        ]

        if char.estados:
            lineas.append(f"  Estados: {', '.join(char.estados)}")

        lineas += [
            "",
            "── Economía ──",
            f"  Efectivo: {formatear_moneda(char.dinero_efectivo)}",
            f"  Banco:    {formatear_moneda(char.dinero_banco)}",
        ]

        if char.deudas:
            lineas.append(f"  Deudas: {len(char.deudas)} pendiente(s)")

        if char.rasgos.rasgos:
            lineas += ["", "── Rasgos ──"]
            for rasgo in char.rasgos.rasgos.values():
                signo = "+" if rasgo.tipo == TipoRasgo.FAVORABLE else "-"
                lineas.append(f"  {signo} {rasgo.nombre}: {rasgo.descripcion}")

        if char.habilidades:
            lineas += ["", "── Habilidades ──"]
            for hab_id, hab_data in char.habilidades.items():
                dom = DominioHabilidad.from_dict(hab_data)
                rareza = NOMBRES_RAREZA.get(
                    __import__("progression.awakening", fromlist=["Rareza"]).Rareza(dom.rareza),
                    dom.rareza
                )
                lineas.append(f"  {dom.nombre} ({rareza}) — Dominio: {dom.nombre_nivel()}")

        if char.grimorio:
            lineas += ["", "── Grimorio ──"]
            for hb_id, hb_data in char.grimorio.items():
                lineas.append(f"  {hb_data['nombre']} ({hb_data['elemento']}, {hb_data['costo_mana']} maná)")

        lineas += [
            "",
            f"📍 {char.ubicacion_actual} — {self.state.clock.fecha_str()}",
            f"Plano: {self.state.plano_actual}",
        ]

        return "\n".join(lineas)

    def accion_ver_inventario(self) -> str:
        """Muestra el inventario."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        if self.inventario:
            self.inventario.items = char.inventario

        inv = self.inventario or Inventario.from_dict({"items": char.inventario})
        peso = inv.peso_actual()

        lineas = [
            f"═══ Inventario ({peso}/{inv.peso_max} kg) ═══",
        ]

        if not char.inventario:
            lineas.append("  (vacío)")
        else:
            categorias = inv.listar_por_categoria()
            for cat, items in categorias.items():
                lineas.append(f"\n── {cat.capitalize()} ──")
                for entry in items:
                    item = entry["item"]
                    lineas.append(
                        f"  {item.nombre} x{entry['cantidad']} "
                        f"({entry['peso_total']} kg) — {formatear_moneda(item.valor)} c/u"
                    )

        # Equipo
        if self.equipo and self.equipo.funcional:
            lineas += ["", "── Equipado (funcional) ──"]
            for slot, item_id in self.equipo.funcional.items():
                item = obtener_item(item_id)
                lineas.append(f"  [{slot}] {item.nombre if item else item_id}")

        if self.equipo and self.equipo.estetico:
            lineas += ["", "── Apariencia (estético) ──"]
            for slot, item_id in self.equipo.estetico.items():
                item = obtener_item(item_id)
                lineas.append(f"  [{slot}] {item.nombre if item else item_id} (solo apariencia)")

        return "\n".join(lineas)

    def accion_ver_mapa(self) -> str:
        """Muestra el mapa y los lugares conocidos."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        lineas = ["═══ Mapa ═══", f"Estás en: {char.ubicacion_actual}", ""]

        conocidas = char.lugares_conocidos
        if conocidas:
            lineas.append("Lugares conocidos:")
            for ubic_id in conocidas:
                ubic = MAPA_INICIAL.get(ubic_id)
                if ubic:
                    actual = " 📍" if ubic_id == char.ubicacion_actual else ""
                    lineas.append(f"  • {ubic.nombre} ({ubic.tipo.value}){actual}")
        else:
            lineas.append("No conoces ningún lugar todavía. Explora para descubrir.")

        return "\n".join(lineas)

    def accion_viajar(self, destino_id: str, medio: str = "a_pie") -> str:
        """Viaja a otro lugar."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        if destino_id not in char.lugares_conocidos:
            return "No conoces ese lugar. Explora o pregunta para descubrirlo."

        # Encontrar ruta (simplificado: conexión directa)
        actual = obtener_ubicacion(char.ubicacion_actual, self.state.mundo)
        if not actual or destino_id not in actual.conexiones:
            return "No hay una ruta directa. Debes pasar por otros lugares."

        try:
            medio_enum = MedioTransporte(medio)
        except ValueError:
            medio_enum = MedioTransporte.A_PIE

        ruta = [char.ubicacion_actual, destino_id]
        viaje = crear_viaje(f"viaje_{uuid.uuid4().hex[:8]}", ruta, medio_enum)

        # Pagar el costo del viaje
        tramo = viaje.tramos[0]
        if tramo.costo_total > 0:
            if char.dinero_efectivo < tramo.costo_total:
                return f"No tienes dinero para el viaje. Necesitas {formatear_moneda(tramo.costo_total)}."
            char.dinero_efectivo -= tramo.costo_total
            tramo.costo_pagado = True

        # Avanzar el viaje
        resultado = avanzar_viaje(viaje, tramo.minutos_totales, self.rng)

        # Avanzar el reloj
        self.state.clock = self.state.clock.avanzar(resultado["minutos_consumidos"])

        # Procesar necesidades
        avisos = Necesidades.procesar_tiempo(char, resultado["minutos_consumidos"])

        mensaje = ""
        if resultado["llegó"]:
            char.ubicacion_actual = destino_id
            destino = MAPA_INICIAL.get(destino_id)
            mensaje = f"✅ Llegaste a {destino.nombre if destino else destino_id}."
            self.state.viaje_en_curso = None
        elif resultado["interrumpido"]:
            self.state.viaje_en_curso = viaje.to_dict()
            evento = resultado["evento"]
            mensaje = f"⚠️ ¡Interrupción en el viaje!\n{evento['descripcion']}\nOpciones: {', '.join(evento['opciones'])}"
        else:
            self.state.viaje_en_curso = viaje.to_dict()
            mensaje = "El viaje continúa..."

        for aviso in avisos:
            mensaje += f"\n{aviso}"

        mensaje += f"\n📅 {self.state.clock.fecha_str()}"

        self._sync_char(char)
        self._guardar("viajar", {"destino": destino_id, "medio": medio}, {"resultado": resultado})

        return mensaje

    def accion_comprar(self, item_id: str, cantidad: int = 1) -> str:
        """Compra un objeto en una tienda."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        item = obtener_item(item_id)
        if not item:
            return "Ese objeto no existe."

        # Verificar que está en una tienda
        ubicacion = obtener_ubicacion(char.ubicacion_actual, self.state.mundo)
        if not ubicacion or "comprar" not in ubicacion.servicios and "tienda" not in ubicacion.servicios:
            return "Aquí no se vende eso. Busca una tienda."

        # Verificar horario
        hora = self.state.clock.hora
        horario = ubicacion.horarios.get("tienda", {"abre": 0, "cierra": 24})
        if not (horario["abre"] <= hora < horario["cierra"]):
            return f"La tienda está cerrada. Abre de {horario['abre']} a {horario['cierra']} h."

        costo_total = item.valor * cantidad

        # Tirada de regateo (Carisma)
        resultado_regateo = tirada_con_rasgos(
            char, "regateo", "CAR", 12,
            f"Regatear el precio de {item.nombre}",
            "El vendedor podría ofenderse y subir el precio.",
            rng=self.rng,
        )

        precio_final = costo_total
        if resultado_regateo.exito:
            descuento = int(costo_total * 0.1)  # 10% de descuento
            precio_final = max(1, costo_total - descuento)

        if char.dinero_efectivo < precio_final:
            return (f"No tienes suficiente dinero. "
                    f"Necesitas {formatear_moneda(precio_final)} y tienes {formatear_moneda(char.dinero_efectivo)}.")

        # Realizar la compra (transaccional)
        char.dinero_efectivo -= precio_final
        char.inventario[item_id] = char.inventario.get(item_id, 0) + cantidad

        # Registrar en el libro mayor
        if self.banca:
            self.banca.libro.registrar(
                __import__("economy.currency", fromlist=["Movimiento"]).Movimiento(
                    fecha=self.state.clock.fecha_corta(),
                    lugar=char.ubicacion_actual,
                    concepto=f"Compra de {item.nombre} x{cantidad}",
                    importe=-precio_final,
                    origen="efectivo",
                    destino="comerciante",
                    saldo_anterior=char.dinero_efectivo + precio_final,
                    saldo_posterior=char.dinero_efectivo,
                )
            )

        self.state.clock = self.state.clock.avanzar(10)  # 10 minutos de transacción

        self._sync_char(char)
        self._guardar("comprar", {"item": item_id, "cantidad": cantidad},
                      {"precio": precio_final, "regateo": resultado_regateo.to_dict()})

        msg = f"✅ Compraste {item.nombre} x{cantidad} por {formatear_moneda(precio_final)}."
        if resultado_regateo.exito:
            msg += " ¡Buen regateo! Conseguiste descuento."
        return msg

    def accion_descansar_largo(self, dias: int, actividad: str) -> str:
        """Salto temporal voluntario."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        salto = SaltoTemporal(
            id=f"salto_{uuid.uuid4().hex[:8]}",
            actividad=actividad,
            dias_totales=dias,
            hora_inicio=self.state.clock.fecha_str(),
        )

        mensajes = []
        while salto.dias_restantes() > 0 and not salto.interrumpido:
            resultado = procesar_salto_temporal(salto, char, self.state, self.rng)
            mensajes.extend(resultado["mensajes"])

            if resultado["interrumpido"]:
                self.state.salto_temporal = salto.to_dict()
                mensajes.append(f"\n⚠️ ¡Salto interrumpido! {salto.razon_interrupcion}")

                if resultado["evento"] and resultado["evento"].get("tipo") == "despertar":
                    mensajes.append("✨ ¡Un Despertar se activa! Usa la opción de Despertar para ver tus cartas.")
                    # Generar el Despertar
                    despertar = generar_despertar(
                        f"desp_{uuid.uuid4().hex[:8]}",
                        self.state.clock.fecha_corta(),
                        "entrenamiento_intensivo",
                        char.atributos.efectivo("LCK"),
                        self.rng,
                    )
                    self.state.despertares_pendientes.append(despertar.to_dict())
                break

            if not resultado["continuar"]:
                break

        self._sync_char(char)
        self._guardar("salto_temporal", {"dias": dias, "actividad": actividad},
                      {"procesados": salto.dias_procesados})

        resumen = f"⏩ Salto temporal: {salto.dias_procesados}/{salto.dias_totales} días de {actividad}."
        if mensajes:
            resumen += "\n" + "\n".join(mensajes[-10:])  # Últimos 10 mensajes
        resumen += f"\n📅 {self.state.clock.fecha_str()}"

        return resumen

    def accion_despertar(self) -> str:
        """Muestra las cartas de un Despertar pendiente."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        if not self.state.despertares_pendientes:
            return "No tienes ningún Despertar pendiente."

        desp_data = self.state.despertares_pendientes[0]
        despertar = Despertar.from_dict(desp_data)

        if despertar.eleccion_realizada:
            self.state.despertares_pendientes.pop(0)
            return "Ese Despertar ya fue resuelto."

        lineas = [
            "✨ ═══ EL DESPERTAR ═══ ✨",
            f"Contexto: {despertar.contexto}",
            "",
            "Elige UNA de estas cinco cartas:",
            "",
        ]

        for i, carta in enumerate(despertar.cartas, 1):
            rareza_nombre = NOMBRES_RAREZA.get(carta.rareza, carta.rareza.value)
            lineas.append(f"  [{i}] {carta.nombre}")
            lineas.append(f"      Rareza: {rareza_nombre} | Tipo: {carta.tipo}")
            lineas.append(f"      {carta.efecto}")
            lineas.append(f"      Costo: {carta.costo_mana} maná")
            lineas.append(f"      Al dominarla: {carta.ejemplo_dominio}")
            lineas.append("")

        lineas.append("Usa: elegir_carta <número>")

        return "\n".join(lineas)

    def accion_elegir_carta(self, indice: int) -> str:
        """Elige una carta del Despertar."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        if not self.state.despertares_pendientes:
            return "No hay Despertar pendiente."

        desp_data = self.state.despertares_pendientes[0]
        despertar = Despertar.from_dict(desp_data)

        if despertar.eleccion_realizada:
            return "Ya elegiste una carta en este Despertar."

        if indice < 1 or indice > len(despertar.cartas):
            return f"Elige un número entre 1 y {len(despertar.cartas)}."

        carta = despertar.cartas[indice - 1]
        mensaje = elegir_carta(despertar, carta.id, char)

        # Actualizar el estado
        self.state.despertares_pendientes[0] = despertar.to_dict()
        self._sync_char(char)
        self._guardar("elegir_carta", {"despertar": despertar.id, "carta": carta.id},
                      {"elegida": carta.nombre})

        # Remover el Despertar resuelto
        self.state.despertares_pendientes.pop(0)

        return mensaje or "Error al elegir la carta."

    def accion_lanzar_hechizo(self, hechizo_id: str) -> str:
        """Lanza un hechizo del grimorio."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        resultado = lancer_hechizo(char, hechizo_id, self.rng)

        self.state.clock = self.state.clock.avanzar(5)  # 5 minutos por hechizo
        self._sync_char(char)
        self._guardar("lanzar_hechizo", {"hechizo": hechizo_id}, resultado)

        msg = resultado.get("mensaje", "")
        if resultado.get("dominio"):
            msg += f"\n{resultado['dominio']}"
        return msg

    def accion_crear_hechizo(self, nombre: str, descripcion: str, elemento: str) -> str:
        """Crea un hechizo nuevo (creación libre)."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        evaluacion = evaluar_creacion_hechizo(char, descripcion, elemento)

        if not evaluacion["posible"]:
            msg = f"❌ {evaluacion['razon']}"
            if "sugerencia" in evaluacion:
                msg += f"\n💡 {evaluacion['sugerencia']}"
            return msg

        hechizo = crear_hechizo(char, nombre, descripcion, elemento, evaluacion)
        if not hechizo:
            return "No se pudo crear el hechizo."

        self._sync_char(char)
        self._guardar("crear_hechizo", {"nombre": nombre, "elemento": elemento},
                      {"hechizo_id": hechizo.id})

        return (f"✨ ¡Hechizo creado: {hechizo.nombre}!\n"
                f"   Elemento: {elemento} | Costo: {hechizo.costo_mana} maná | "
                f"Dificultad: {hechizo.dificultad_base}\n"
                f"   {hechizo.efecto}\n"
                f"   Guardado en tu grimorio.")

    def accion_combatir(self, enemigos: list = None) -> str:
        """Inicia un combate. Si no se especifican enemigos, se sortean
        según la zona actual del personaje."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        # Si no se especifican enemigos, sortear según la zona
        if not enemigos:
            from world.map import obtener_enemigos_aleatorios
            enemigos = obtener_enemigos_aleatorios(char.ubicacion_actual, self.rng, self.state.mundo)

            if not enemigos:
                from world.map import MAPA_INICIAL
                ubic = MAPA_INICIAL.get(char.ubicacion_actual)
                nombre_zona = ubic.nombre if ubic else char.ubicacion_actual
                return (f"🕊️ {nombre_zona} es una zona segura. No hay enemigos aquí­. "
                        f"Si querés pelear, andá a una zona peligrosa como el camino del bosque o las ruinas.")

        self.combate_actual = EstadoCombate()

        # Agregar protagonista
        prog = Combatiente(
            id="protagonista",
            nombre=char.nombre,
            es_protagonista=True,
            vida=char.vida,
            vida_max=char.vida_max,
            mana=char.mana,
            mana_max=char.mana_max,
            ataque_fisico=char.atributos.efectivo("FUE"),
            defensa_fisica=char.atributos.efectivo("CON"),
            ataque_magico=char.atributos.efectivo("INT"),
            defensa_magica=char.atributos.efectivo("SAB"),
            velocidad=char.atributos.efectivo("DES"),
            character_ref=char,
        )
        self.combate_actual.combatientes["protagonista"] = prog

        # Agregar compañeros activos al combate
        from npc.npc import NPC
        for comp_id in char.companeros_activos:
            npc_data = self.state.npcs.get(comp_id)
            if not npc_data:
                continue
            npc = NPC.from_dict(npc_data)
            if not npc.esta_vivo():
                continue
            # Stats del compañero basados en su nivel
            nivel = npc.get("nivel", 1) if hasattr(npc, "get") else npc.nivel
            comp = Combatiente(
                id=f"comp_{comp_id}",
                nombre=npc.nombre,
                es_protagonista=False,
                es_enemigo=False,
                vida=40 + nivel * 10,
                vida_max=40 + nivel * 10,
                mana=20 + nivel * 5,
                mana_max=20 + nivel * 5,
                ataque_fisico=8 + nivel * 2,
                defensa_fisica=6 + nivel,
                ataque_magico=8 + nivel * 2,
                defensa_magica=6 + nivel,
                velocidad=8 + nivel,
                personalidad_ia=npc.personalidad.get("ia_combate", "equilibrada"),
                indicacion_jugadora=npc.indicacion_general,
            )
            self.combate_actual.combatientes[comp.id] = comp

        # Estadísticas base por tipo de enemigo
        ENEMY_STATS = {
            "lobo":          {"vida": 35, "ataque": 8,  "defensa": 4, "velocidad": 12, "exp": 30},
            "bandido":       {"vida": 45, "ataque": 10, "defensa": 6, "velocidad": 10, "exp": 45},
            "guardia":       {"vida": 60, "ataque": 12, "defensa": 10, "velocidad": 8, "exp": 40},
            "troll":         {"vida": 80, "ataque": 16, "defensa": 8, "velocidad": 5, "exp": 80},
            "harpía":        {"vida": 40, "ataque": 11, "defensa": 5, "velocidad": 16, "exp": 55},
            "esqueleto":     {"vida": 30, "ataque": 9,  "defensa": 7, "velocidad": 7, "exp": 35},
            "espectro":      {"vida": 35, "ataque": 13, "defensa": 4, "velocidad": 11, "exp": 50},
            "espíritu_del_bosque": {"vida": 55, "ataque": 12, "defensa": 6, "velocidad": 13, "exp": 65},
        }

        # Agregar enemigos
        for i, enum_id in enumerate(enemigos):
            stats = ENEMY_STATS.get(enum_id, {"vida": 40, "ataque": 8, "defensa": 5, "velocidad": 8, "exp": 30})
            variacion_vida = self.rng.randint(-5, 10)
            vida = max(10, stats["vida"] + variacion_vida)
            enemy = Combatiente(
                id=f"enemigo_{i}",
                nombre=enum_id.capitalize(),
                es_enemigo=True,
                vida=vida,
                vida_max=vida,
                ataque_fisico=stats["ataque"] + self.rng.randint(-1, 2),
                defensa_fisica=stats["defensa"] + self.rng.randint(-1, 1),
                ataque_magico=stats["ataque"] // 2,
                defensa_magica=stats["defensa"] // 2,
                velocidad=stats["velocidad"] + self.rng.randint(-2, 2),
            )
            self.combate_actual.combatientes[enemy.id] = enemy

        self.combate_actual.ordenar_turnos()

        lineas = [
            "⚔️ ═══ ¡COMBATE! ═══ ⚔️",
            "",
            "Orden de turnos (por Velocidad):",
        ]
        for cid in self.combate_actual.orden_turnos:
            c = self.combate_actual.combatientes[cid]
            lineas.append(f"  {c.nombre} (VEL {c.velocidad}) — HP: {c.vida}/{c.vida_max}")

        actual = self.combate_actual.combatiente_actual()
        if actual:
            lineas.append(f"\n▶ Turno de: {actual.nombre}")

        self._guardar("iniciar_combate", {"enemigos": enemigos}, {})

        return "\n".join(lineas)

    def accion_combate_atacar(self, objetivo_id: str) -> str:
        """Ataca en combate."""
        if not self.combate_actual:
            return "No hay combate en curso."

        char = self._get_char()
        actual = self.combate_actual.combatiente_actual()
        if not actual or not actual.es_protagonista:
            return "No es tu turno."

        objetivo = self.combate_actual.combatientes.get(objetivo_id)
        if not objetivo or not objetivo.esta_vivo():
            return "Objetivo no válido."

        # Calcular daño (sin dados, estilo JRPG)
        potencia = 8  # Daño base del arma (provisional)
        golpe = calcular_dano(actual, objetivo, potencia, es_magico=False, rng=self.rng)
        objetivo.aplicar_dano(golpe.dano_final)

        self.combate_actual.registro.append(golpe)

        msg = (f"🗡️ {actual.nombre} ataca a {objetivo.nombre}.\n"
               f"   Daño: {golpe.dano_base} × {golpe.factor_aleatorio} = {golpe.dano_final}\n"
               f"   {objetivo.nombre}: {objetivo.vida}/{objetivo.vida_max} HP")

        if not objetivo.esta_vivo():
            msg += f"\n💀 {objetivo.nombre} ha sido derrotado!"

        # Verificar fin de combate
        fin = self.combate_actual.verificar_fin()
        if fin:
            msg += f"\n\n🏆 ¡Combate terminado: {fin}!"
            if fin == "victoria":
                exp = 50 * len([c for c in self.combate_actual.combatientes.values() if c.es_enemigo])
                mensajes_exp = ganar_experiencia(char, exp)
                for m in mensajes_exp:
                    msg += f"\n{m}"
                self._sync_char(char)
            self.combate_actual = None
        else:
            self.combate_actual.avanzar_turno()
            sig = self.combate_actual.combatiente_actual()
            if sig:
                msg += f"\n\n▶ Turno de: {sig.nombre}"

        self._guardar("combate_atacar", {"objetivo": objetivo_id}, {"golpe": golpe.to_dict()})

        return msg

    def accion_combate_defender(self) -> str:
        """El protagonista se pone en guardia: reduce el daño a la mitad hasta su próximo turno."""
        if not self.combate_actual:
            return "No hay combate en curso."

        actual = self.combate_actual.combatiente_actual()
        if not actual or not actual.es_protagonista:
            return "No es tu turno."

        actual.defendiendo = True
        msg = f"🛡️ {actual.nombre} se pone en guardia. El próximo daño recibido se reduce a la mitad."

        self.combate_actual.avanzar_turno()
        fin = self.combate_actual.verificar_fin()
        sig = self.combate_actual.combatiente_actual()
        if sig and not fin:
            msg += f"\n\n▶ Turno de: {sig.nombre}"

        self._guardar("combate_defender", {}, {})
        return msg

    def accion_combate_magia(self, hechizo_id: str, objetivo_id: str) -> str:
        """Lanza un hechizo en combate."""
        if not self.combate_actual:
            return "No hay combate en curso."

        char = self._get_char()
        actual = self.combate_actual.combatiente_actual()
        if not actual or not actual.es_protagonista:
            return "No es tu turno."

        hb_data = char.grimorio.get(hechizo_id)
        if not hb_data:
            return "No conoces ese hechizo."

        from magic.spells import Hechizo
        hechizo = Hechizo.from_dict(hb_data)

        if char.mana < hechizo.costo_mana:
            return f"No tienes suficiente maná. Necesitas {hechizo.costo_mana} y tienes {char.mana}."

        objetivo = self.combate_actual.combatientes.get(objetivo_id)
        if not objetivo or not objetivo.esta_vivo():
            return "Objetivo no válido."

        # Consumir maná
        char.usar_mana(hechizo.costo_mana)
        actual.mana = char.mana

        # Tirada de magia
        from rules.dice import tirada_con_rasgos
        resultado = tirada_con_rasgos(
            char, f"magia_{hechizo.elemento}", "INT",
            hechizo.dificultad_base,
            f"Lanzar {hechizo.nombre}", hechizo.riesgo,
            rng=self.rng,
        )

        msg = resultado.desglose_str()

        if resultado.exito:
            # Daño mágico
            potencia = 10 + hb_data.get("dominio", 0) // 5
            golpe = calcular_dano(actual, objetivo, potencia, es_magico=True, rng=self.rng)
            objetivo.aplicar_dano(golpe.dano_final)
            self.combate_actual.registro.append(golpe)
            msg += (f"\n✨ {hechizo.nombre} impacta en {objetivo.nombre}.\n"
                    f"   Daño mágico: {golpe.dano_final}\n"
                    f"   {objetivo.nombre}: {objetivo.vida}/{objetivo.vida_max} HP")
            if not objetivo.esta_vivo():
                msg += f"\n💀 {objetivo.nombre} ha sido derrotado!"
            # Registrar práctica
            from progression.domain import registrar_practica
            msg_dominio = registrar_practica(char, hechizo_id)
            if msg_dominio:
                msg += f"\n{msg_dominio}"
        else:
            msg += f"\n❌ El hechizo falla. {hechizo.riesgo}"

        self._sync_char(char)

        # Avanzar turno
        self.combate_actual.avanzar_turno()
        fin = self.combate_actual.verificar_fin()
        if fin:
            msg += f"\n\n🏆 ¡Combate terminado: {fin}!"
            if fin == "victoria":
                exp = sum(30 for c in self.combate_actual.combatientes.values() if c.es_enemigo)
                for m in ganar_experiencia(char, exp):
                    msg += f"\n{m}"
                self._sync_char(char)
            self.combate_actual = None
        else:
            sig = self.combate_actual.combatiente_actual()
            if sig:
                msg += f"\n\n▶ Turno de: {sig.nombre}"

        self._guardar("combate_magia", {"hechizo": hechizo_id, "objetivo": objetivo_id},
                      {"exito": resultado.exito})
        return msg

    def accion_combate_item(self, item_id: str) -> str:
        """Usa un item consumible en combate."""
        if not self.combate_actual:
            return "No hay combate en curso."

        char = self._get_char()
        actual = self.combate_actual.combatiente_actual()
        if not actual or not actual.es_protagonista:
            return "No es tu turno."

        from inventory.items import obtener_item, TipoItem
        item = obtener_item(item_id)
        if not item or item.tipo != TipoItem.CONSUMIBLE:
            return "Ese item no se puede usar en combate."

        if char.inventario.get(item_id, 0) <= 0:
            return "No tienes ese item."

        # Consumir item
        char.inventario[item_id] -= 1
        if char.inventario[item_id] <= 0:
            del char.inventario[item_id]

        # Aplicar efecto
        efecto = item.efecto_consumible
        partes = []
        if "vida" in efecto:
            char.curar(efecto["vida"])
            actual.vida = char.vida
            partes.append(f"+{efecto['vida']} HP")
        if "mana" in efecto:
            char.recuperar_mana(efecto["mana"])
            actual.mana = char.mana
            partes.append(f"+{efecto['mana']} maná")
        if "saciedad" in efecto:
            char.comer(efecto["saciedad"])
            partes.append(f"+{efecto['saciedad']} saciedad")

        msg = f"🧪 Usaste {item.nombre}. {' '.join(partes)}"
        self._sync_char(char)

        # Avanzar turno
        self.combate_actual.avanzar_turno()
        sig = self.combate_actual.combatiente_actual()
        if sig:
            msg += f"\n\n▶ Turno de: {sig.nombre}"

        self._guardar("combate_item", {"item": item_id}, {})
        return msg

    def accion_combate_huir(self) -> str:
        """Intenta huir del combate. Tirada de Destreza."""
        if not self.combate_actual:
            return "No hay combate en curso."

        char = self._get_char()
        actual = self.combate_actual.combatiente_actual()
        if not actual or not actual.es_protagonista:
            return "No es tu turno."

        from rules.dice import tirada_con_rasgos
        # Dificultad basada en la velocidad promedio de los enemigos
        enemigos = [c for c in self.combate_actual.combatientes.values() if c.es_enemigo and c.esta_vivo()]
        vel_promedio = sum(c.velocidad for c in enemigos) / max(1, len(enemigos))
        dificultad = max(8, int(10 + vel_promedio - char.atributos.efectivo("DES")))

        resultado = tirada_con_rasgos(
            char, "huir", "DES", dificultad,
            "Intentar huir del combate", "Los enemigos podrían atraparte y atacar.",
            rng=self.rng,
        )

        msg = resultado.desglose_str()

        if resultado.exito:
            msg += "\n\n🏃 ¡Logras escapar del combate!"
            self.combate_actual = None
        else:
            msg += "\n\n❌ No logras escapar. ¡Los enemigos te bloquean el paso!"
            self.combate_actual.avanzar_turno()
            sig = self.combate_actual.combatiente_actual()
            if sig:
                msg += f"\n▶ Turno de: {sig.nombre}"

        self._guardar("combate_huir", {}, {"exito": resultado.exito})
        return msg

    def accion_combate_turno_enemigo(self) -> str:
        """Procesa el turno de un enemigo o compañero autónomo."""
        if not self.combate_actual:
            return "No hay combate en curso."

        char = self._get_char()
        actual = self.combate_actual.combatiente_actual()
        if not actual:
            return "No hay turno actual."

        if actual.es_protagonista:
            return "Es tu turno."

        msg = ""

        if actual.es_enemigo:
            # El enemigo ataca a un objetivo aleatorio (protagonista o aliados)
            objetivos = [c for c in self.combate_actual.combatientes.values()
                         if c.esta_vivo() and not c.es_enemigo]
            if not objetivos:
                return "No hay objetivos válidos."

            objetivo = self.rng.choice(objetivos)
            potencia = 6 + self.rng.randint(0, 4)
            golpe = calcular_dano(actual, objetivo, potencia, es_magico=False, rng=self.rng)
            murio = objetivo.aplicar_dano(golpe.dano_final)

            self.combate_actual.registro.append(golpe)

            msg = (f"👹 {actual.nombre} ataca a {objetivo.nombre}.\n"
                   f"   Daño: {golpe.dano_base} × {golpe.factor_aleatorio} = {golpe.dano_final}\n"
                   f"   {objetivo.nombre}: {objetivo.vida}/{objetivo.vida_max} HP")

            if murio:
                msg += f"\n💀 {objetivo.nombre} ha caído!"
                # Si era el protagonista, sincronizar vida con el Character
                if objetivo.es_protagonista and char:
                    char.vida = 0
                    char.viva = False
                    self._sync_char(char)
            elif objetivo.es_protagonista and char:
                # Sincronizar vida del protagonista con el Character
                char.vida = objetivo.vida
                self._sync_char(char)

        else:
            # Compañero autónomo: decide su acción
            from rules.combat import decidir_accion_companero, ComandoCombate
            decision = decidir_accion_companero(actual, self.combate_actual, self.rng)
            comando = decision.get("comando")

            if comando == ComandoCombate.ATACAR:
                objetivo_id = decision.get("objetivo_id")
                objetivo = self.combate_actual.combatientes.get(objetivo_id)
                if objetivo and objetivo.esta_vivo():
                    golpe = calcular_dano(actual, objetivo, 6, rng=self.rng)
                    objetivo.aplicar_dano(golpe.dano_final)
                    self.combate_actual.registro.append(golpe)
                    msg = (f"🗡️ {actual.nombre} ataca a {objetivo.nombre}. "
                           f"Daño: {golpe.dano_final}. "
                           f"{objetivo.nombre}: {objetivo.vida}/{objetivo.vida_max} HP")
            elif comando == ComandoCombate.DEFENDER:
                actual.defendiendo = True
                msg = f"🛡️ {actual.nombre} se pone en guardia."
            else:
                msg = f"{actual.nombre} duda qué hacer..."

        # Verificar fin de combate
        fin = self.combate_actual.verificar_fin()
        if fin:
            msg += f"\n\n🏆 ¡Combate terminado: {fin}!"
            if fin == "victoria" and char:
                exp = 50 * len([c for c in self.combate_actual.combatientes.values() if c.es_enemigo])
                mensajes_exp = ganar_experiencia(char, exp)
                for m in mensajes_exp:
                    msg += f"\n{m}"
                self._sync_char(char)
            self.combate_actual = None
        else:
            self.combate_actual.avanzar_turno()
            sig = self.combate_actual.combatiente_actual()
            if sig:
                msg += f"\n\n▶ Turno de: {sig.nombre}"

        self._guardar("combate_turno_enemigo", {}, {"resultado": msg[:200]})
        return msg

    def accion_resolver_evento(self, opcion: str) -> str:
        """Resuelve la decisión pendiente de una interrupción de viaje."""
        from world.travel import Viaje, resolver_interrupcion

        if not self.state or not self.state.viaje_en_curso:
            return "No hay ningún evento pendiente."

        viaje = Viaje.from_dict(self.state.viaje_en_curso)
        resultado = resolver_interrupcion(viaje, opcion)

        char = self._get_char()
        msg = resultado.get("mensaje", f"Decidiste: {opcion}.")

        # Procesar la opción según el tipo de evento
        evento = resultado.get("evento_resuelto", {})
        tipo = evento.get("tipo", "")

        if tipo == "emboscada" and opcion == "Luchar":
            # Las emboscadas en caminos son bandidos o criaturas de la ruta
            enemigos = self.rng.choice([
                ["bandido"],
                ["bandido", "bandido"],
                ["lobo", "lobo"],
                ["bandido", "lobo"],
            ])
            self.state.viaje_en_curso = None
            combate_msg = self.accion_combatir(enemigos)
            msg += f"\n\n{combate_msg}"
        elif tipo == "emboscada" and opcion == "Intentar huir":
            from rules.dice import tirada_con_rasgos
            tirada = tirada_con_rasgos(char, "huir", "DES", 12, "Huir de la emboscada", rng=self.rng)
            msg += f"\n{tirada.desglose_str()}"
            if tirada.exito:
                msg += "\n🏃 ¡Logras escapar! El viaje continúa."
                self.state.viaje_en_curso = viaje.to_dict()
            else:
                msg += "\n❌ Te atrapan. ¡No queda otra que luchar!"
                self.state.viaje_en_curso = None
                combate_msg = self.accion_combatir(["bandido", "bandido"])
                msg += f"\n\n{combate_msg}"
        elif tipo == "emboscada" and opcion == "Negociar":
            from rules.dice import tirada_con_rasgos
            tirada = tirada_con_rasgos(char, "negociacion", "CAR", 14, "Negociar con los bandidos", rng=self.rng)
            msg += f"\n{tirada.desglose_str()}"
            if tirada.exito:
                costo = self.rng.randint(20, 80)
                if char.dinero_efectivo >= costo:
                    char.dinero_efectivo -= costo
                    msg += f"\n🤝 Pagas {costo} cobres y te dejan pasar."
                else:
                    msg += "\n🤝 Te dejan pasar gratis, esta vez."
                self._sync_char(char)
                self.state.viaje_en_curso = viaje.to_dict()
            else:
                msg += "\n❌ La negociación falla. ¡Atacan!"
                self.state.viaje_en_curso = None
                combate_msg = self.accion_combatir(["bandido"])
                msg += f"\n\n{combate_msg}"
        else:
            # Otras opciones: el viaje continúa
            self.state.viaje_en_curso = viaje.to_dict()
            msg += "\n🚶 El viaje continúa."

        self._guardar("resolver_evento", {"opcion": opcion}, {"tipo": tipo})
        return msg

    def accion_reclutar(self, npc_id: str) -> str:
        """Intenta reclutar un NPC como compañero.

        Requiere una relación de confianza mínima. Máximo 4 compañeros
        activos (5 en total con el protagonista).
        """
        char = self._get_char()
        if not char:
            return "No hay personaje."

        npc_data = self.state.npcs.get(npc_id)
        if not npc_data:
            return "No hay nadie así­."

        from npc.npc import NPC
        npc = NPC.from_dict(npc_data)

        if not npc.esta_vivo():
            return f"{npc.nombre} ya no está."

        if npc_id in char.companeros_activos:
            return f"{npc.nombre} ya es tu compañero."

        if len(char.companeros_activos) >= 4:
            return "Tu grupo está completo (máximo 4 compañeros + vos = 5)."

        # Verificar que está en la misma ubicación
        if npc.ubicacion_actual_id != char.ubicacion_actual:
            return f"{npc.nombre} no está aquí­."

        # Verificar confianza mínima
        from npc.relationships import DimensionRelacion
        confianza = npc.relacion_con_protagonista.valor(DimensionRelacion.CONFIANZA)
        if confianza < 15:
            return (f"{npc.nombre} todavía no confía lo suficiente en vos para unirse. "
                    f"Hablá con ella/él, ayudala/lo, ganate su confianza.")

        # Reclutar
        char.companeros_activos.append(npc_id)
        npc.objetivo_actual = f"Acompañar a {char.nombre}"
        self.state.npcs[npc_id] = npc.to_dict()
        self._sync_char(char)
        self._guardar("reclutar", {"npc": npc_id}, {})

        return (f"🤝 ¡{npc.nombre} se une a tu grupo! "
                f"Ahora luchará a tu lado con su propio criterio. "
                f"Grupo: {len(char.companeros_activos) + 1}/5.")

    def accion_despedir(self, npc_id: str) -> str:
        """Despide a un compañero del grupo."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        if npc_id not in char.companeros_activos:
            return "Esa persona no es tu compañera."

        char.companeros_activos.remove(npc_id)

        npc_data = self.state.npcs.get(npc_id)
        if npc_data:
            from npc.npc import NPC
            npc = NPC.from_dict(npc_data)
            npc.objetivo_actual = ""
            # La relación baja un poco por despedirla/lo
            from npc.relationships import DimensionRelacion
            npc.relacion_con_protagonista.modificar(DimensionRelacion.CONFIANZA, -5)
            self.state.npcs[npc_id] = npc.to_dict()

        self._sync_char(char)
        self._guardar("despedir", {"npc": npc_id}, {})

        npc_nombre = npc_data.get("nombre", npc_id) if npc_data else npc_id
        return f"{npc_nombre} deja el grupo. Los caminos se separan por ahora."

    def accion_companeros(self) -> str:
        """Lista los compañeros activos."""
        char = self._get_char()
        if not char:
            return "No hay personaje."

        if not char.companeros_activos:
            return "No tienes compañeros. Ganate la confianza de alguien y reclutralo."

        lineas = [f"═══ Grupo ({len(char.companeros_activos) + 1}/5) ═══", f"  ⭐ {char.nombre} (vos)"]
        for npc_id in char.companeros_activos:
            npc_data = self.state.npcs.get(npc_id)
            if npc_data:
                lineas.append(f"  🤝 {npc_data['nombre']} — Nivel {npc_data.get('nivel', 1)}")
        return "\n".join(lineas)

    def accion_ver_impresion(self, npc_id: str) -> str:
        """Muestra la impresión textual de un NPC (sin valores numéricos)."""
        npc_data = self.state.npcs.get(npc_id)
        if not npc_data:
            return "No conoces a nadie así."

        npc = NPC.from_dict(npc_data)
        impresion = npc.impresion_textual()

        return f"── Mi impresión de {npc.nombre} ──\n{impresion}"

    def accion_estado_mundo(self) -> str:
        """Muestra el estado del mundo y eventos conocidos."""
        lineas = [
            f"═══ Estado del mundo ═══",
            f"📅 {self.state.clock.fecha_str()} ({self.state.clock.dia_de_la_semana()})",
            f"🌍 Plano actual: {self.state.plano_actual}",
            "",
        ]

        # Eventos conocidos
        if self.eventos:
            conocidos = self.eventos.eventos_conocidos()
            if conocidos:
                lineas.append("── Noticias que conoces ──")
                for ev in conocidos:
                    lineas.append(f"  📰 {ev.nombre}: {ev.descripcion}")
            else:
                lineas.append("No has escuchado noticias recientemente.")

        # Verificar regreso de plano
        if self.state.plano_actual != "fisico":
            regreso = verificar_regreso_disponible(self.state.__dict__)
            lineas.append(f"\n🚪 {regreso['mensaje']}")

        return "\n".join(lineas)

    def verificar_muerte(self) -> Optional[str]:
        """Verifica si el personaje murió."""
        char = self._get_char()
        if not char:
            return None

        if char.vida <= 0 and char.viva:
            char.viva = False
            self.state.terminada = True
            self.state.causa_muerte = "Heridas sufridas en combate"
            self._sync_char(char)
            self._guardar("muerte", {}, {"causa": self.state.causa_muerte})
            return (f"💀 {char.nombre} ha muerto. "
                    f"La partida termina aquí­. No hay retorno.")

        if char.puede_envejecer_morir() and char.viva:
            char.viva = False
            self.state.terminada = True
            self.state.causa_muerte = "Vejez"
            self._sync_char(char)
            self._guardar("muerte", {}, {"causa": "vejez"})
            return f"💀 {char.nombre} muere de vejez a los {char.edad_biologica} años."

        return None
