#!/usr/bin/env python3
"""Servidor web de Valdeluz — Interfaz gráfica con Flask.

Envuelve el motor del juego (game.py) con una API REST y sirve
la interfaz web en http://localhost:5000
"""

import os
import sys
import json
import random
from flask import Flask, render_template, jsonify, request, session

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from game import Game
from character.races import listar_razas
from character.attributes import ATRIBUTOS, NOMBRES_ATRIBUTOS
from character.traits import TipoRasgo
from economy.currency import formatear_moneda, desglose
from inventory.items import ITEMS_INICIALES, obtener_item, NOMBRES_RAREZA_ITEM
from world.map import MAPA_INICIAL
from progression.awakening import NOMBRES_RAREZA

app = Flask(__name__,
            template_folder="web/templates",
            static_folder="web/static")
app.secret_key = "valdeluz-secret-key-cambiar-en-produccion"

# Instancia global del juego (en producción usaría sesión por usuario)
game = Game()


# === Utilidades ===

def char_to_json(char):
    """Convierte el personaje a JSON para el frontend."""
    if not char:
        return None
    raza = char.raza_actual()
    attrs = char.atributos.todos_efectivos()
    return {
        "nombre": char.nombre,
        "edad": char.edad,
        "edad_biologica": char.edad_biologica,
        "raza": raza.nombre if raza else "?",
        "raza_id": char.raza_actual_id,
        "clase_personaje": char.clase_personaje,
        "clase_social": char.clase_social,
        "nivel": char.nivel,
        "experiencia": char.experiencia,
        "experiencia_siguiente": char.experiencia_siguiente,
        "puntos_pendientes": char.atributos.puntos_nivel_pendientes,
        "vida": char.vida,
        "vida_max": char.vida_max,
        "mana": char.mana,
        "mana_max": char.mana_max,
        "energia": char.energia,
        "energia_max": char.energia_max,
        "saciedad": char.saciedad,
        "estados": char.estados,
        "dinero_efectivo": char.dinero_efectivo,
        "dinero_banco": char.dinero_banco,
        "dinero_texto": formatear_moneda(char.dinero_efectivo),
        "banco_texto": formatear_moneda(char.dinero_banco),
        "atributos": {a: {"valor": attrs[a], "mod": char.atributos.modificador(a),
                          "nombre": NOMBRES_ATRIBUTOS[a]} for a in ATRIBUTOS},
        "ubicacion": char.ubicacion_actual,
        "plano": game.state.plano_actual if game.state else "fisico",
        "lugares_conocidos": char.lugares_conocidos,
        "viva": char.viva,
        "rasgos": [
            {"nombre": r.nombre, "descripcion": r.descripcion,
             "tipo": r.tipo.value, "costo": r.costo}
            for r in char.rasgos.rasgos.values()
        ],
        "habilidades": [
            {"id": hid, "nombre": h["nombre"], "rareza": h["rareza"],
             "dominio": h.get("nivel_dominio", 0), "practica": h.get("practica", 0)}
            for hid, h in char.habilidades.items()
        ],
        "grimorio": [
            {"id": hid, "nombre": h["nombre"], "elemento": h["elemento"],
             "costo_mana": h["costo_mana"], "descripcion": h["descripcion"]}
            for hid, h in char.grimorio.items()
        ],
        "deudas": len(char.deudas),
        "companeros": char.companeros_activos,
    }


def state_to_json():
    """Estado completo del juego para el frontend."""
    if not game.state:
        return {"error": "No hay partida cargada"}
    char = game._get_char()
    return {
        "character": char_to_json(char),
        "clock": {
            "fecha": game.state.clock.fecha_str(),
            "fecha_corta": game.state.clock.fecha_corta(),
            "hora": game.state.clock.hora,
            "dia_semana": game.state.clock.dia_de_la_semana(),
            "estacion": game.state.clock.estacion(),
        },
        "terminada": game.state.terminada,
        "causa_muerte": game.state.causa_muerte,
        "plano_actual": game.state.plano_actual,
        "despertares_pendientes": len(game.state.despertares_pendientes),
        "viaje_en_curso": game.state.viaje_en_curso is not None,
        "npcs_presentes": get_npcs_presentes(),
    }


def get_npcs_presentes():
    """NPCs en la ubicación actual del personaje."""
    char = game._get_char()
    if not char or not game.state:
        return []
    from npc.relationships import DimensionRelacion
    presentes = []
    for npc_id, npc_data in game.state.npcs.items():
        from npc.npc import NPC
        npc = NPC.from_dict(npc_data)
        if npc.esta_vivo() and npc.ubicacion_actual_id == char.ubicacion_actual:
            confianza = npc.relacion_con_protagonista.valor(DimensionRelacion.CONFIANZA)
            es_companero = npc_id in char.companeros_activos
            presentes.append({
                "id": npc.id,
                "nombre": npc.nombre,
                "descripcion": npc.descripcion,
                "impresion": npc.impresion_textual(),
                "es_companero": es_companero,
                "puede_reclutar": confianza >= 15 and not es_companero and len(char.companeros_activos) < 4,
                "confianza_suficiente": confianza >= 15,
            })
    return presentes


# === Rutas ===

@app.route("/")
def index():
    """Página principal del juego."""
    return render_template("index.html")


@app.route("/api/state")
def api_state():
    """Estado actual del juego."""
    return jsonify(state_to_json())


@app.route("/api/saves")
def api_saves():
    """Lista de partidas guardadas."""
    return jsonify(game.lista_partidas())


@app.route("/api/new_game", methods=["POST"])
def api_new_game():
    """Crea una nueva partida."""
    data = request.json
    nombre = data.get("nombre", "partida")
    msg = game.nueva_partida(nombre)
    return jsonify({"mensaje": msg, "ok": "creada" in msg.lower()})


@app.route("/api/load_game", methods=["POST"])
def api_load_game():
    """Carga una partida existente."""
    data = request.json
    nombre = data.get("nombre", "")
    msg = game.cargar_partida(nombre)
    return jsonify({"mensaje": msg, "ok": "cargada" in msg.lower(), "state": state_to_json()})


@app.route("/api/create_character", methods=["POST"])
def api_create_character():
    """Crea el personaje."""
    datos = request.json
    msg = game.crear_personaje(datos)
    return jsonify({"mensaje": msg, "state": state_to_json()})


@app.route("/api/classes")
def api_classes():
    """Lista de clases disponibles con sus modificadores."""
    from character.classes import listar_clases
    return jsonify([c.to_dict() for c in listar_clases()])


@app.route("/api/preview_character", methods=["POST"])
def api_preview_character():
    """Preview de atributos y afinidades para una combinación raza+clase."""
    from character.classes import calcular_atributos, calcular_afinidades
    from character.attributes import NOMBRES_ATRIBUTOS
    data = request.json or {}
    raza_id = data.get("raza_id", "humano")
    clase_id = data.get("clase_id", "aventurero")

    attrs = calcular_atributos(raza_id, clase_id)
    afinidades = calcular_afinidades(raza_id, clase_id)

    return jsonify({
        "atributos": {
            a: {"valor": v, "nombre": NOMBRES_ATRIBUTOS.get(a, a)}
            for a, v in attrs.items()
        },
        "afinidades": afinidades,
    })


@app.route("/api/races")
def api_races():
    """Lista de razas disponibles."""
    razas = listar_razas()
    return jsonify([
        {
            "id": r.id,
            "nombre": r.nombre,
            "descripcion": r.descripcion,
            "capacidades": [{"nombre": c.nombre, "descripcion": c.descripcion} for c in r.capacidades],
            "desventajas": [{"nombre": d.nombre, "descripcion": d.descripcion} for d in r.desventajas],
            "esperanza_vida": r.esperanza_vida,
        }
        for r in razas
    ])


# === Acciones del juego ===

@app.route("/api/action/<accion>", methods=["POST"])
def api_action(accion):
    """Ejecuta una acción del juego."""
    data = request.json or {}
    char = game._get_char()
    if not char:
        return jsonify({"error": "No hay personaje"}), 400

    resultado = ""

    if accion == "explorar":
        resultado = game.accion_explorar()
    elif accion == "descansar":
        horas = data.get("horas", 1)
        resultado = game.accion_descansar(horas)
    elif accion == "dormir":
        horas = data.get("horas", 8)
        resultado = game.accion_dormir(horas)
    elif accion == "comer":
        resultado = game.accion_comer()
    elif accion == "ficha":
        resultado = game.accion_ver_ficha()
    elif accion == "inventario":
        resultado = game.accion_ver_inventario()
    elif accion == "mapa":
        resultado = game.accion_ver_mapa()
    elif accion == "mundo":
        resultado = game.accion_estado_mundo()
    elif accion == "hablar":
        npc_id = data.get("npc_id", "")
        mensaje = data.get("mensaje", "")
        resultado = game.accion_hablar(npc_id, mensaje)
    elif accion == "impresion":
        npc_id = data.get("npc_id", "")
        resultado = game.accion_ver_impresion(npc_id)
    elif accion == "viajar":
        destino = data.get("destino", "")
        medio = data.get("medio", "a_pie")
        resultado = game.accion_viajar(destino, medio)
    elif accion == "comprar":
        item_id = data.get("item_id", "")
        cantidad = data.get("cantidad", 1)
        resultado = game.accion_comprar(item_id, cantidad)
    elif accion == "despertar":
        resultado = game.accion_despertar()
    elif accion == "elegir_carta":
        indice = data.get("indice", 1)
        resultado = game.accion_elegir_carta(indice)
    elif accion == "lanzar_hechizo":
        hechizo_id = data.get("hechizo_id", "")
        resultado = game.accion_lanzar_hechizo(hechizo_id)
    elif accion == "crear_hechizo":
        nombre = data.get("nombre", "")
        descripcion = data.get("descripcion", "")
        elemento = data.get("elemento", "fuego")
        resultado = game.accion_crear_hechizo(nombre, descripcion, elemento)
    elif accion == "entrenar":
        dias = data.get("dias", 7)
        resultado = game.accion_descansar_largo(dias, "entrenar_esgrima")
    elif accion == "combatir":
        enemigos = data.get("enemigos")  # None = sortear según zona
        resultado = game.accion_combatir(enemigos)
    elif accion == "atacar":
        objetivo_id = data.get("objetivo_id", "")
        resultado = game.accion_combate_atacar(objetivo_id)
    elif accion == "turno_enemigo":
        resultado = game.accion_combate_turno_enemigo()
    elif accion == "combate_defender":
        resultado = game.accion_combate_defender()
    elif accion == "combate_magia":
        resultado = game.accion_combate_magia(
            data.get("hechizo_id", ""), data.get("objetivo_id", "")
        )
    elif accion == "combate_item":
        resultado = game.accion_combate_item(data.get("item_id", ""))
    elif accion == "combate_huir":
        resultado = game.accion_combate_huir()
    elif accion == "reclutar":
        resultado = game.accion_reclutar(data.get("npc_id", ""))
    elif accion == "despedir":
        resultado = game.accion_despedir(data.get("npc_id", ""))
    elif accion == "companeros":
        resultado = game.accion_companeros()
    elif accion == "resolver_evento":
        resultado = game.accion_resolver_evento(data.get("opcion", ""))
    elif accion == "guardar":
        game._guardar("manual_web", {}, {})
        resultado = "✅ Partida guardada."
    else:
        return jsonify({"error": f"Acción desconocida: {accion}"}), 400

    # Verificar muerte
    muerte = game.verificar_muerte()

    return jsonify({
        "resultado": resultado,
        "state": state_to_json(),
        "muerte": muerte,
    })


@app.route("/api/inventory")
def api_inventory():
    """Inventario detallado."""
    char = game._get_char()
    if not char:
        return jsonify({"error": "No hay personaje"}), 400

    # El inventario puede ser dict plano {item_id: cantidad} o formato Inventario {items: {...}}
    inv_data = char.inventario
    if isinstance(inv_data, dict) and "items" in inv_data:
        inv_items = inv_data["items"]
    else:
        inv_items = inv_data if isinstance(inv_data, dict) else {}

    items = []
    for item_id, cantidad in inv_items.items():
        item = obtener_item(item_id)
        if item:
            items.append({
                "id": item.id,
                "nombre": item.nombre,
                "tipo": item.tipo.value,
                "cantidad": cantidad,
                "peso": item.peso,
                "peso_total": round(item.peso * cantidad, 2),
                "valor": item.valor,
                "valor_texto": formatear_moneda(item.valor),
                "descripcion": item.descripcion,
                "rareza": item.rareza.value,
                "rareza_nombre": NOMBRES_RAREZA_ITEM.get(item.rareza, "Común"),
                "es_consumible": item.tipo.value == "consumible",
                "es_equipable": item.slot is not None,
                "slot": item.slot,
                "stats": item.stats,
            })

    peso_total = sum(i["peso_total"] for i in items)
    return jsonify({
        "items": items,
        "peso_actual": round(peso_total, 2),
        "peso_max": 20.0,
        "equipo_funcional": game.equipo.funcional if game.equipo else {},
        "equipo_estetico": game.equipo.estetico if game.equipo else {},
        "armario": game.equipo.armario if game.equipo else {},
    })


@app.route("/api/map")
def api_map():
    """Mapa con ubicaciones conocidas."""
    char = game._get_char()
    if not char:
        return jsonify({"error": "No hay personaje"}), 400

    ubicaciones = []
    for ubic_id in char.lugares_conocidos:
        ubic = MAPA_INICIAL.get(ubic_id)
        if ubic:
            ubicaciones.append({
                "id": ubic.id,
                "nombre": ubic.nombre,
                "tipo": ubic.tipo.value,
                "descripcion": ubic.descripcion,
                "es_actual": ubic.id == char.ubicacion_actual,
                "conexiones": ubic.conexiones,
                "nivel_peligro": ubic.nivel_peligro,
                "servicios": ubic.servicios,
                "icono": ubic.icono,
            })

    actual = MAPA_INICIAL.get(char.ubicacion_actual)
    # Conexiones directas con detalle (para viaje rápido)
    conexiones_detalle = []
    if actual:
        for conn_id in actual.conexiones:
            conn = MAPA_INICIAL.get(conn_id)
            if conn and conn_id in char.lugares_conocidos:
                conexiones_detalle.append({
                    "id": conn.id,
                    "nombre": conn.nombre,
                    "icono": conn.icono,
                    "nivel_peligro": conn.nivel_peligro,
                    "zona_segura": conn.zona_segura,
                })

    return jsonify({
        "ubicaciones": ubicaciones,
        "actual": {
            "id": char.ubicacion_actual,
            "nombre": actual.nombre if actual else "?",
            "descripcion": actual.descripcion if actual else "",
            "servicios": actual.servicios if actual else [],
            "conexiones": actual.conexiones if actual else [],
            "zona_segura": actual.zona_segura if actual else False,
            "nivel_peligro": actual.nivel_peligro if actual else 0,
            "tiene_enemigos": len(actual.enemigos) > 0 if actual else False,
            "icono": actual.icono if actual else "📍",
        } if actual else None,
        "conexiones_directas": conexiones_detalle,
    })


@app.route("/api/shop")
def api_shop():
    """Items disponibles para comprar."""
    char = game._get_char()
    if not char:
        return jsonify({"error": "No hay personaje"}), 400

    items = []
    for item_id, item in ITEMS_INICIALES.items():
        items.append({
            "id": item.id,
            "nombre": item.nombre,
            "tipo": item.tipo.value,
            "descripcion": item.descripcion,
            "valor": item.valor,
            "valor_texto": formatear_moneda(item.valor),
            "peso": item.peso,
            "rareza_nombre": NOMBRES_RAREZA_ITEM.get(item.rareza, "Común"),
        })
    return jsonify({"items": items, "dinero": char.dinero_efectivo,
                    "dinero_texto": formatear_moneda(char.dinero_efectivo)})


@app.route("/api/combat")
def api_combat():
    """Estado del combate actual."""
    if not game.combate_actual:
        return jsonify({"en_combate": False})

    cb = game.combate_actual
    combatientes = []
    for cid, c in cb.combatientes.items():
        combatientes.append({
            "id": c.id,
            "nombre": c.nombre,
            "es_protagonista": c.es_protagonista,
            "es_enemigo": c.es_enemigo,
            "vida": c.vida,
            "vida_max": c.vida_max,
            "mana": c.mana,
            "vivo": c.esta_vivo(),
            "velocidad": c.velocidad,
            "es_turno_actual": cb.combatiente_actual() and cb.combatiente_actual().id == c.id,
        })

    actual = cb.combatiente_actual()
    return jsonify({
        "en_combate": True,
        "combatientes": combatientes,
        "ronda": cb.ronda,
        "turno_actual": actual.nombre if actual else None,
        "es_turno_jugador": actual and actual.es_protagonista,
        "terminado": cb.terminado,
        "resultado": cb.resultado,
    })


@app.route("/api/combat/opciones")
def api_combat_opciones():
    """Opciones disponibles para el jugador en combate: hechizos e items."""
    char = game._get_char()
    if not char:
        return jsonify({"error": "No hay personaje"}), 400

    hechizos = [
        {
            "id": hid,
            "nombre": h["nombre"],
            "costo_mana": h["costo_mana"],
            "elemento": h["elemento"],
            "puede_usar": char.mana >= h["costo_mana"],
        }
        for hid, h in char.grimorio.items()
    ]

    from inventory.items import obtener_item, TipoItem
    items = []
    inv = char.inventario
    if isinstance(inv, dict) and "items" in inv:
        inv = inv["items"]
    for item_id, cantidad in (inv or {}).items():
        item = obtener_item(item_id)
        if item and item.tipo == TipoItem.CONSUMIBLE and ("vida" in item.efecto_consumible or "mana" in item.efecto_consumible):
            items.append({
                "id": item.id,
                "nombre": item.nombre,
                "cantidad": cantidad,
                "efecto": item.efecto_consumible,
            })

    return jsonify({"hechizos": hechizos, "items": items, "mana_actual": char.mana})


@app.route("/api/distribuir_punto", methods=["POST"])
def api_distribuir_punto():
    """Distribuye un punto de atributo pendiente."""
    char = game._get_char()
    if not char:
        return jsonify({"error": "No hay personaje"}), 400

    data = request.json or {}
    attr = data.get("atributo", "")

    from character.attributes import ATRIBUTOS
    if attr not in ATRIBUTOS:
        return jsonify({"error": "Atributo inválido"}), 400

    if char.atributos.puntos_nivel_pendientes <= 0:
        return jsonify({"error": "No tienes puntos pendientes"}), 400

    char.atributos.base[attr] = char.atributos.base.get(attr, 10) + 1
    char.atributos.puntos_nivel_pendientes -= 1
    game._sync_char(char)
    game._guardar("distribuir_punto", {"atributo": attr}, {})

    return jsonify({
        "ok": True,
        "mensaje": f"+1 {attr}. Quedan {char.atributos.puntos_nivel_pendientes} puntos.",
        "state": state_to_json(),
    })


@app.route("/api/despertar")
def api_despertar():
    """Cartas del Despertar pendiente."""
    if not game.state or not game.state.despertares_pendientes:
        return jsonify({"pendiente": False})

    from progression.awakening import Despertar
    desp = Despertar.from_dict(game.state.despertares_pendientes[0])
    return jsonify({
        "pendiente": True,
        "contexto": desp.contexto,
        "cartas": [
            {
                "id": c.id,
                "nombre": c.nombre,
                "rareza": c.rareza.value,
                "rareza_nombre": NOMBRES_RAREZA.get(c.rareza, c.rareza.value),
                "tipo": c.tipo,
                "efecto": c.efecto,
                "costo_mana": c.costo_mana,
                "ejemplo_dominio": c.ejemplo_dominio,
            }
            for c in desp.cartas
        ],
    })


@app.route("/api/npcs")
def api_npcs():
    """NPCs presentes en la ubicación actual."""
    return jsonify(get_npcs_presentes())


def run_server():
    """Inicia el servidor."""
    print("""
╔══════════════════════════════════════╗
║       VALDELUZ — Servidor Web        ║
║  Abrí http://localhost:5000 en tu    ║
║           navegador                  ║
╚══════════════════════════════════════╝
""")
    app.run(host="127.0.0.1", port=5000, debug=False)


if __name__ == "__main__":
    run_server()
