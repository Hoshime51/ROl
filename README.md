# Valdeluz

RPG de fantasía medieval con magia. Mundo persistente, vida autónoma de NPCs,
economía completa, combate por turnos y muerte permanente (Ironman).

## Requisitos

- Python 3.10+
- `pip install requests` (solo para la integración con Mistral, opcional)

## Cómo jugar

**Windows:** Doble clic en `iniciar_valdeluz.bat`

**Línea de comandos:**
```bash
python main.py
```

**Tests de continuidad:**
```bash
python test_continuidad.py
```

## Configuración de Mistral (opcional)

Para narración y diálogos generados por IA, creá un archivo `clave.txt` en la
raíz del proyecto con tu API key de Mistral. Sin ella, el juego funciona igual
con narración local de fallback.

## Estructura del proyecto

```
valdeluz/
├── main.py              # Entry point
├── game.py              # Motor principal (coordina todos los sistemas)
├── config.py            # Configuración
├── core/                # Núcleo: estado, reloj, persistencia Ironman
├── character/           # Personaje: atributos, rasgos, razas, ficha
├── rules/               # Dados d20 y combate por turnos
├── progression/         # Niveles, dominio por práctica, Despertar
├── magic/               # Afinidades, hechizos, creación libre, familiares
├── economy/             # Monedas, bancos, deudas, libro mayor
├── inventory/           # Items, inventario con peso, equipo estético
├── world/               # Mapa, viajes, planos, eventos del mundo
├── npc/                 # NPCs: memoria con olvido, relaciones, autonomía
├── needs/               # Vida, maná, energía, saciedad
├── gametime/            # Acciones con tiempo, saltos temporales
├── services/            # Integración con API de Mistral
├── ui/                  # Interfaz CLI
├── data/                # Datos del juego (calendario, rasgos)
└── saves/               # Partidas guardadas (SQLite, una por partida)
```

## Sistemas implementados

| Sistema | Estado | Detalles |
|---|---|---|
| Reloj de 360 días | ✅ | 12 meses × 30 días, solo avanza con acciones |
| Guardado Ironman | ✅ | Transaccional (SQLite), una partida = un guardado |
| Creación de personaje | ✅ | Atributos, razas, clase social, afinidades |
| Sistema de rasgos | ✅ | Presupuesto de puntos, efectos en tiradas, evolución |
| Tiradas d20 | ✅ | Ventaja/desventaja, modificadores, resultado persistido |
| Razas | ✅ | 5 razas con capacidades y desventajas, transformaciones |
| Progresión | ✅ | Niveles, puntos de atributo, dominio por práctica |
| Despertar | ✅ | 5 cartas, 6 rarezas, suerte influye, opciones guardadas |
| Magia | ✅ | Afinidades, grimorio, creación libre de hechizos |
| Economía | ✅ | Cobre/plata/oro/platino, bancos, deudas, libro mayor |
| Inventario | ✅ | Peso límite, categorías, equipo funcional/estético |
| Armario | ✅ | Obligatorio para apariencias, separado del equipo |
| Combate | ✅ | Turnos por velocidad, daño JRPG sin dados |
| Mapa y viajes | ✅ | Ubicaciones, discovery, viajes con interrupciones |
| Planos | ✅ | 4 planos, mismo reloj, regreso garantizado |
| NPCs | ✅ | Memoria con olvido, relaciones ocultas, autonomía |
| Reputación | ✅ | Por ciudad/reino/facción, separadas |
| Necesidades | ✅ | Vida, maná, energía, saciedad, estados |
| Saltos temporales | ✅ | Días a meses, con interrupción por eventos |
| Muerte permanente | ✅ | A 0 HP o por vejez, irreversible |
| Eventos del mundo | ✅ | Guerras, consecuencias persistentes |
| Narración Mistral | ✅ | Con fallback local si no hay API key |

## Pendiente (fases futuras)

- Interfaz gráfica (HTML/CSS/JS) en lugar de CLI
- Imágenes con ComfyUI (retratos, fondos, HUD lateral)
- Mapa completo de 3 continentes y 15-25 reinos
- Más contenido: razas, rasgos, objetos, hechizos, NPCs
- Sistema de vivienda y decoración
- Gremios y encargos
- Política y gobierno
- Matrimonio y familias
- Combat IA para turnos de enemigos y compañeros
