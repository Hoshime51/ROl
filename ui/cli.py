"""Interfaz de línea de comandos para Valdeluz.

Interfaz de texto por ahora. Las imágenes (ComfyUI) se agregan después
como módulo independiente.
"""

import sys
import os

# Agregar el directorio raíz al path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import Game
from character.races import listar_razas
from character.attributes import ATRIBUTOS, NOMBRES_ATRIBUTOS
from economy.currency import formatear_moneda


HELP = """
═══ Valdeluz — Comandos ═══

📋 Ficha y estado:
  ficha              Ver hoja de personaje
  inventario         Ver mochila y equipo
  mapa               Ver lugares conocidos
  mundo              Ver estado del mundo y noticias
  impresion <npc>    Ver "Mi impresión" de un NPC

⚡ Acciones (consumen tiempo):
  explorar           Explorar la zona actual
  descansar [horas]  Descansar (default 1h)
  dormir [horas]     Dormir (default 8h)
  comer              Comer del inventario
  hablar <npc> <msg> Hablar con un NPC
  viajar <destino>   Viajar a un lugar conocido

💰 Economía:
  comprar <item> [cant]  Comprar en una tienda
  estado                 Ver dinero y deudas

✨ Magia y progresión:
  despertar          Ver cartas del Despertar pendiente
  elegir <n>         Elegir carta del Despertar
  hechizos           Ver grimorio
  lanzar <hechizo>   Lanzar un hechizo
  crear_hechizo      Crear un hechizo nuevo (guiado)
  entrenar <días>    Salto temporal de entrenamiento

⚔️ Combate:
  combatir <enemigos>  Iniciar combate (ej: combatir lobo lobo)
  atacar <objetivo>    Atacar en combate

💾 Partida:
  guardar           Forzar guardado (el juego guarda solo automáticamente)
  salir             Guardar y salir

❓ ayuda             Mostrar esta ayuda
"""


def crear_personaje_interactivo(game: Game) -> str:
    """Guía la creación de personaje paso a paso."""
    print("\n═══ Creación de personaje ═══\n")

    datos = {}

    datos["nombre"] = input("Nombre: ").strip() or "Aventurero"

    edad_str = input("Edad [18]: ").strip()
    datos["edad"] = int(edad_str) if edad_str.isdigit() else 18

    datos["genero"] = input("Género: ").strip() or "indefinido"
    datos["apariencia"] = input("Apariencia (descripción breve): ").strip()

    # Raza
    print("\n── Razas disponibles ──")
    razas = listar_razas()
    for i, raza in enumerate(razas, 1):
        print(f"  [{i}] {raza.nombre} — {raza.descripcion}")
        if raza.capacidades:
            for cap in raza.capacidades:
                print(f"      + {cap.nombre}: {cap.descripcion}")
        if raza.desventajas:
            for desv in raza.desventajas:
                print(f"      - {desv.nombre}: {desv.descripcion}")

    raza_idx = input("Elige raza [1]: ").strip()
    try:
        datos["raza_id"] = razas[int(raza_idx) - 1].id if raza_idx else "humano"
    except (ValueError, IndexError):
        datos["raza_id"] = "humano"

    datos["familia"] = input("Familia / origen familiar: ").strip() or "Desconocida"

    print("\n── Clase social ──")
    print("  [1] Pobre  [2] Común  [3] Acomodada  [4] Noble")
    cs = input("Elige [2]: ").strip()
    datos["clase_social"] = {"1": "pobre", "2": "común", "3": "acomodada", "4": "noble"}.get(cs, "común")

    datos["clase_personaje"] = input("Clase de personaje (guerrero, mago, explorador, etc.) [aventurero]: ").strip() or "aventurero"
    datos["historia"] = input("Historia / trasfondo: ").strip()

    # Atributos
    print("\n── Atributos ──")
    print("Reparte 50 puntos entre los 7 atributos (base 8 cada uno, mín 3, máx 18).")
    attrs = {a: 8 for a in ATRIBUTOS}
    puntos_restantes = 50 - 7 * 8  # 50 - 56 = -6, ajustar
    puntos_restantes = 14  # 7 attrs × 8 = 56, queremos repartir 14 puntos extra

    for attr in ATRIBUTOS:
        while True:
            val_str = input(f"  {NOMBRES_ATRIBUTOS[attr]} ({attr}) [{attrs[attr]}] (quedan {puntos_restantes}): ").strip()
            if not val_str:
                break
            try:
                val = int(val_str)
                delta = val - attrs[attr]
                if delta < 0:
                    print("    No puedes bajar del base.")
                    continue
                if delta > puntos_restantes:
                    print(f"    Solo quedan {puntos_restantes} puntos.")
                    continue
                if val > 18:
                    print("    Máximo 18.")
                    continue
                attrs[attr] = val
                puntos_restantes -= delta
                break
            except ValueError:
                print("    Número inválido.")
        if puntos_restantes <= 0:
            print("  (Sin puntos restantes)")
            # Poner el resto en 8
            for a in ATRIBUTOS:
                if a not in attrs:
                    attrs[a] = 8
            break

    datos["atributos"] = attrs

    # Afinidades mágicas
    print("\n── Afinidades mágicas ──")
    print("Elementos: fuego, agua, aire, tierra, luz, sombra")
    afinidades = {}
    for elem in ["fuego", "agua", "aire", "tierra", "luz", "sombra"]:
        val = input(f"  {elem.capitalize()} (0-3) [0]: ").strip()
        try:
            v = int(val) if val else 0
            if 0 <= v <= 3:
                afinidades[elem] = v
        except ValueError:
            pass
    datos["afinidades"] = afinidades

    return game.crear_personaje(datos)


def main():
    game = Game()

    print("""
╔══════════════════════════════════════╗
║       VALDELUZ — RPG de fantasía     ║
║       Mundo medieval con magia       ║
╚══════════════════════════════════════╝
""")

    # Menú principal
    while True:
        print("\n── Menú principal ──")
        print("  [1] Nueva partida")
        print("  [2] Cargar partida")
        print("  [3] Salir")

        opcion = input("> ").strip()

        if opcion == "1":
            nombre = input("Nombre de la partida: ").strip()
            if not nombre:
                print("Debes poner un nombre.")
                continue
            msg = game.nueva_partida(nombre)
            print(msg)
            if "creada" in msg.lower():
                # Crear personaje
                msg = crear_personaje_interactivo(game)
                print(f"\n{msg}")
                break

        elif opcion == "2":
            partidas = game.lista_partidas()
            if not partidas:
                print("No hay partidas guardadas.")
                continue
            print("\n── Partidas guardadas ──")
            for i, p in enumerate(partidas, 1):
                estado = "💀 TERMINADA" if p["terminada"] else "▶ Activa"
                print(f"  [{i}] {p['character']} — {estado}")
            sel = input("Elige número: ").strip()
            try:
                idx = int(sel) - 1
                nombre_archivo = partidas[idx]["filename"].replace(".db", "")
                msg = game.cargar_partida(nombre_archivo)
                print(msg)
                if "cargada" in msg.lower():
                    break
            except (ValueError, IndexError):
                print("Selección inválida.")

        elif opcion == "3":
            print("¡Hasta pronto!")
            return
        else:
            print("Opción inválida.")

    # Loop principal del juego
    print("\n" + HELP)
    print(f"\n📅 {game.state.clock.fecha_str()}")
    print(f"📍 {game.state.character.get('ubicacion_actual', '?')}")

    while True:
        # Verificar muerte
        muerte = game.verificar_muerte()
        if muerte:
            print(f"\n{muerte}")
            print("\nLa partida ha terminado. ¡Gracias por jugar!")
            break

        try:
            entrada = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\nGuardando y saliendo...")
            game._guardar("salir", {}, {})
            break

        if not entrada:
            continue

        partes = entrada.split()
        comando = partes[0].lower()
        args = partes[1:]

        respuesta = ""

        if comando in ("ayuda", "help", "?"):
            print(HELP)
            continue

        elif comando == "salir":
            game._guardar("salir", {}, {})
            print("Partida guardada. ¡Hasta pronto!")
            break

        elif comando == "ficha":
            respuesta = game.accion_ver_ficha()

        elif comando == "inventario" or comando == "inv":
            respuesta = game.accion_ver_inventario()

        elif comando == "mapa":
            respuesta = game.accion_ver_mapa()

        elif comando == "mundo":
            respuesta = game.accion_estado_mundo()

        elif comando == "explorar":
            respuesta = game.accion_explorar()

        elif comando == "descansar":
            horas = int(args[0]) if args and args[0].isdigit() else 1
            respuesta = game.accion_descansar(horas)

        elif comando == "dormir":
            horas = int(args[0]) if args and args[0].isdigit() else 8
            respuesta = game.accion_dormir(horas)

        elif comando == "comer":
            respuesta = game.accion_comer()

        elif comando == "hablar":
            if len(args) < 2:
                respuesta = "Uso: hablar <npc> <mensaje>"
            else:
                npc_id = args[0]
                mensaje = " ".join(args[1:])
                respuesta = game.accion_hablar(npc_id, mensaje)

        elif comando == "impresion":
            if not args:
                respuesta = "Uso: impresion <npc>"
            else:
                respuesta = game.accion_ver_impresion(args[0])

        elif comando == "viajar":
            if not args:
                respuesta = "Uso: viajar <destino> [medio]"
            else:
                destino = args[0]
                medio = args[1] if len(args) > 1 else "a_pie"
                respuesta = game.accion_viajar(destino, medio)

        elif comando == "comprar":
            if not args:
                respuesta = "Uso: comprar <item> [cantidad]"
            else:
                item_id = args[0]
                cantidad = int(args[1]) if len(args) > 1 and args[1].isdigit() else 1
                respuesta = game.accion_comprar(item_id, cantidad)

        elif comando == "despertar":
            respuesta = game.accion_despertar()

        elif comando == "elegir":
            if not args or not args[0].isdigit():
                respuesta = "Uso: elegir <número de carta>"
            else:
                respuesta = game.accion_elegir_carta(int(args[0]))

        elif comando == "hechizos":
            char = game._get_char()
            if char and char.grimorio:
                lineas = ["── Grimorio ──"]
                for hb_id, hb in char.grimorio.items():
                    lineas.append(f"  {hb['nombre']} ({hb['elemento']}, {hb['costo_mana']} maná) — ID: {hb_id}")
                respuesta = "\n".join(lineas)
            else:
                respuesta = "Tu grimorio está vacío. Usa 'crear_hechizo' para crear uno."

        elif comando == "lanzar":
            if not args:
                respuesta = "Uso: lanzar <hechizo_id>"
            else:
                respuesta = game.accion_lanzar_hechizo(args[0])

        elif comando == "crear_hechizo":
            print("\n── Creación libre de hechizos ──")
            nombre = input("Nombre del hechizo: ").strip()
            elem = input("Elemento (fuego/agua/aire/tierra/luz/sombra): ").strip()
            desc = input("¿Qué quieres conseguir? Describe el efecto: ").strip()
            if nombre and elem and desc:
                respuesta = game.accion_crear_hechizo(nombre, desc, elem)
            else:
                respuesta = "Faltan datos."

        elif comando == "entrenar":
            if not args or not args[0].isdigit():
                respuesta = "Uso: entrenar <días>"
            else:
                dias = int(args[0])
                respuesta = game.accion_descansar_largo(dias, "entrenar_esgrima")

        elif comando == "combatir":
            if not args:
                respuesta = "Uso: combatir <enemigo1> [enemigo2] ..."
            else:
                respuesta = game.accion_combatir(args)

        elif comando == "atacar":
            if not args:
                respuesta = "Uso: atacar <objetivo_id>"
            else:
                respuesta = game.accion_combate_atacar(args[0])

        elif comando == "estado":
            char = game._get_char()
            if char:
                respuesta = (f"💰 Efectivo: {formatear_moneda(char.dinero_efectivo)}\n"
                             f"🏦 Banco: {formatear_moneda(char.dinero_banco)}\n"
                             f"📋 Deudas: {len(char.deudas)}")

        elif comando == "guardar":
            game._guardar("manual", {}, {})
            respuesta = "✅ Partida guardada."

        else:
            # Acción libre: dejar que Mistral la interprete
            char = game._get_char()
            if char and game.mistral.disponible:
                interpretacion = game.mistral.interpretar_accion_libre(
                    entrada,
                    {"ubicacion": char.ubicacion_actual, "hora": game.state.clock.hora},
                )
                respuesta = (f"🤖 Interpreté tu acción como: {interpretacion.get('accion', entrada)}\n"
                             f"   (Tipo: {interpretacion.get('tipo', '?')})\n"
                             f"   Usa los comandos del menú para acciones precisas. Escribe 'ayuda'.")
            else:
                respuesta = f"Comando desconocido: '{comando}'. Escribe 'ayuda' para ver los comandos."

        if respuesta:
            print(f"\n{respuesta}")

        # Mostrar fecha actual después de cada acción
        print(f"\n📅 {game.state.clock.fecha_str()}")


if __name__ == "__main__":
    main()
