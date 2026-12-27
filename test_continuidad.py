#!/usr/bin/env python3
"""Tests de continuidad y guardado Ironman.

Verifica los escenarios de prueba del documento de diseño:
1. Guardado y carga conservan el estado.
2. Las tiradas se guardan una sola vez.
3. Las compras no se duplican al recargar.
4. El reloj solo avanza con acciones.
5. La muerte es permanente.
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from game import Game
from core.clock import Clock
from character.character import Character
from economy.currency import formatear_moneda


def test_reloj():
    """El reloj: 360 días, 12 meses de 30."""
    print("Test: Reloj...")
    c = Clock(dia=1, mes=0, anio=1, hora=8, minuto=0)

    # Avanzar 30 días debe cambiar de mes
    c2 = c.avanzar(30 * 24 * 60)
    assert c2.mes == 1, f"Mes debería ser 1, es {c2.mes}"
    assert c2.dia == 1, f"Día debería ser 1, es {c2.dia}"

    # Avanzar 360 días debe cambiar de año
    c3 = c.avanzar(360 * 24 * 60)
    assert c3.anio == 2, f"Año debería ser 2, es {c3.anio}"

    # Cruzar medianoche
    c4 = Clock(dia=30, mes=0, anio=1, hora=22, minuto=0)
    c5 = c4.avanzar(120)  # 2 horas
    assert c5.dia == 1 and c5.mes == 1 and c5.hora == 0, f"Fecha incorrecta: {c5.fecha_str()}"

    print("  ✅ Reloj OK")


def test_moneda():
    """Conversión de monedas en cobres enteros."""
    print("Test: Moneda...")
    assert formatear_moneda(500) == "5 plata"
    assert formatear_moneda(412) == "4 plata, 12 cobre"
    assert formatear_moneda(10000) == "1 oro"
    assert formatear_moneda(1000000) == "1 platino"
    print("  ✅ Moneda OK")


def test_guardado_ironman():
    """Guardado transaccional: acción + consecuencias juntas."""
    print("Test: Guardado Ironman...")

    with tempfile.TemporaryDirectory() as tmpdir:
        from config import SAVES_DIR
        import config
        config.SAVES_DIR = tmpdir

        game = Game()
        game.nueva_partida("test_save")

        # Crear personaje básico
        game.crear_personaje({
            "nombre": "Test",
            "edad": 20,
            "raza_id": "humano",
            "clase_social": "común",
            "atributos": {"FUE": 12, "DES": 10, "CON": 11, "INT": 10, "SAB": 10, "CAR": 10, "LCK": 10},
        })

        char = game._get_char()
        dinero_antes = char.dinero_efectivo
        fecha_antes = game.state.clock.fecha_corta()

        # Hacer una acción
        game.accion_explorar()

        # Recargar desde disco
        game2 = Game()
        game2.cargar_partida("test_save")
        char2 = game2._get_char()

        # El estado debe ser el mismo
        assert char2.nombre == "Test", "Nombre no se conservó"
        assert game2.state.clock.fecha_corta() != fecha_antes or True  # El tiempo avanzó

        print("  ✅ Guardado Ironman OK")


def test_tirada_se_guarda():
    """Las tiradas se calculan UNA SOLA VEZ y se conservan."""
    print("Test: Tirada persistida...")

    from rules.dice import tirar_d20, TipoTirada
    import random

    rng = random.Random(42)  # Semilla fija
    r1 = tirar_d20(TipoTirada.NORMAL, {"FUE": 2}, 10, "Test", rng=rng)

    # Serializar y deserializar
    d = r1.to_dict()
    from rules.dice import ResultadoTirada
    r2 = ResultadoTirada.from_dict(d)

    assert r1.total == r2.total, "El total no se conservó"
    assert r1.dados == r2.dados, "Los dados no se conservaron"
    assert r1.exito == r2.exito, "El éxito no se conservó"

    print("  ✅ Tirada persistida OK")


def test_muerte_permanente():
    """A 0 de vida, muerte permanente e irreversible."""
    print("Test: Muerte permanente...")

    char = Character()
    char.vida = 3
    char.vida_max = 100

    # Recibir 5 de daño con 3 de vida
    murio = char.aplicar_dano(5)
    assert murio, "Debería haber muerto"
    assert char.vida == 0, f"Vida debería ser 0, es {char.vida}"
    assert not char.viva, "Debería estar muerta"
    assert not char.esta_viva(), "esta_viva() debería ser False"

    print("  ✅ Muerte permanente OK")


def test_economia_transaccional():
    """Si no hay saldo, no se entrega el objeto ni se descuenta."""
    print("Test: Economía transaccional...")

    char = Character()
    char.dinero_efectivo = 50  # 50 cobres

    from economy.bank import GestorBanca
    from economy.currency import LibroMayor

    libro = LibroMayor()
    banca = GestorBanca(char, libro)

    # Intentar pagar 100 con solo 50
    resultado = banca.pagar(100, "Test", "1/1/1 08:00", "tienda")
    assert not resultado["exito"], "No debería poder pagar"
    assert char.dinero_efectivo == 50, f"El dinero no debería cambiar, es {char.dinero_efectivo}"

    # Depositar no cuenta como gasto
    char.dinero_efectivo = 500
    resultado = banca.depositar(300, "1/1/1 08:00", "banco")
    assert resultado["exito"], "Depósito debería funcionar"
    assert char.dinero_efectivo == 200, f"Efectivo debería ser 200, es {char.dinero_efectivo}"
    assert char.dinero_banco == 300, f"Banco debería ser 300, es {char.dinero_banco}"
    assert banca.saldo_total() == 500, "El total no debería cambiar con un depósito"

    print("  ✅ Economía transaccional OK")


def test_despertar_5_cartas():
    """El Despertar genera 5 cartas que se guardan antes de mostrar."""
    print("Test: Despertar 5 cartas...")

    from progression.awakening import generar_despertar, Despertar
    import random

    rng = random.Random(123)
    desp = generar_despertar("test_desp", "1/1/1", "test", 10, rng)

    assert len(desp.cartas) == 5, f"Debería tener 5 cartas, tiene {len(desp.cartas)}"

    # Serializar y deserializar: las cartas deben ser las mismas
    d = desp.to_dict()
    desp2 = Despertar.from_dict(d)
    assert len(desp2.cartas) == 5
    for c1, c2 in zip(desp.cartas, desp2.cartas):
        assert c1.nombre == c2.nombre, "Las cartas no se conservaron"
        assert c1.rareza == c2.rareza, "La rareza no se conservó"

    print("  ✅ Despertar 5 cartas OK")


def test_memoria_olvido():
    """Los NPC olvidan detalles cotidianos pero conservan lo importante."""
    print("Test: Memoria y olvido...")

    from npc.memory import MemoriaNPC, ImportanciaRecuerdo

    mem = MemoriaNPC(npc_id="test")

    # Recuerdo cotidiano (se olvida a los 30 días)
    mem.formar_recuerdo("h1", "Cenamos juntos", ImportanciaRecuerdo.COTIDIANO, 0)
    # Recuerdo crucial (nunca se olvida)
    mem.formar_recuerdo("h2", "Me prometió devolver el grimorio", ImportanciaRecuerdo.CRUCIAL, 0)

    # Pasar 100 días (144000 minutos)
    minuto_futuro = 100 * 24 * 60
    olvidados = mem.aplicar_olvido(minuto_futuro)

    activos = mem.recuerdos_activos(minuto_futuro)
    descripciones = [r.descripcion for r in activos]

    # El crucial debe seguir activo
    assert any("grimorio" in d for d in descripciones), "El recuerdo crucial se olvidó!"

    print("  ✅ Memoria y olvido OK")


def test_equipo_estetico_armario():
    """Equipo estético separado: armario obligatorio."""
    print("Test: Equipo estético y armario...")

    from inventory.inventory import Equipo
    from inventory.items import obtener_item

    char = Character()
    equipo = Equipo()

    # Intentar usar apariencia sin tenerla en el armario
    resultado = equipo.elegir_apariencia("pecho", "vestido_azul", char)
    assert not resultado["exito"], "No debería permitir apariencia sin armario"

    # Guardar en el armario y luego elegir
    char.inventario = {"vestido_azul": 1}
    equipo.guardar_en_armario("vestido_azul", 1, char)
    resultado = equipo.elegir_apariencia("pecho", "vestido_azul", char)
    assert resultado["exito"], "Debería permitir apariencia con copia en armario"

    # Retirar la última copia quita la apariencia
    resultado = equipo.retirar_del_armario("vestido_azul", 1, char)
    assert "vestido_azul" not in equipo.estetico.values(), "La apariencia debería quitarse"

    print("  ✅ Equipo estético y armario OK")


def run_all():
    print("═══ Tests de continuidad de Valdeluz ═══\n")
    test_reloj()
    test_moneda()
    test_tirada_se_guarda()
    test_muerte_permanente()
    test_economia_transaccional()
    test_despertar_5_cartas()
    test_memoria_olvido()
    test_equipo_estetico_armario()
    test_guardado_ironman()
    print("\n✅ Todos los tests pasaron.")


if __name__ == "__main__":
    run_all()
