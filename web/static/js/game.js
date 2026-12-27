/* ═══ Valdeluz — Frontend JavaScript ═══ */

const API = "/api";
let gameState = null;
let currentDialogueNpc = null;
let attributePoints = 14;
const baseAttributes = { FUE: 8, DES: 8, CON: 8, INT: 8, SAB: 8, CAR: 8, LCK: 8 };
let currentAttributes = { ...baseAttributes };

// ═══ Utilidades ═══

async function api(path, options = {}) {
    const url = API + path;
    const config = {
        headers: { "Content-Type": "application/json" },
        ...options,
    };
    if (options.body && typeof options.body === "object") {
        config.body = JSON.stringify(options.body);
    }
    const res = await fetch(url, config);
    return res.json();
}

function showScreen(name) {
    document.querySelectorAll(".screen").forEach(s => s.classList.remove("active"));
    document.getElementById(`screen-${name}`).classList.add("active");
    if (name === "game") {
        refreshState();
    }
}

function addNarrative(text, type = "") {
    const log = document.getElementById("narrative-log");
    const entry = document.createElement("div");
    entry.className = `narrative-entry ${type}`;
    entry.textContent = text;
    log.appendChild(entry);
    log.scrollTop = log.scrollHeight;
}

function clearNarrative() {
    document.getElementById("narrative-log").innerHTML = "";
}

// ═══ Menú principal ═══

function showNewGame() {
    const nombre = prompt("Nombre de la partida:", "mi_partida");
    if (!nombre) return;
    api("/new_game", { method: "POST", body: { nombre } }).then(data => {
        if (data.ok) {
            loadCreationScreen();
            showScreen("creation");
        } else {
            alert(data.mensaje);
        }
    });
}

function showLoadGame() {
    api("/saves").then(saves => {
        const list = document.getElementById("load-game-list");
        list.innerHTML = "";
        if (saves.length === 0) {
            list.innerHTML = '<p class="empty-msg">No hay partidas guardadas.</p>';
        } else {
            saves.forEach(save => {
                const div = document.createElement("div");
                div.className = `load-item ${save.terminada ? "dead" : ""}`;
                const fecha = save.fecha ? `${save.fecha.dia}/${save.fecha.mes + 1}/${save.fecha.anio}` : "?";
                div.innerHTML = `
                    <span>${save.character}</span>
                    <span>${save.terminada ? "💀" : "▶"} ${fecha}</span>
                `;
                if (!save.terminada) {
                    div.onclick = () => loadGame(save.filename.replace(".db", ""));
                }
                list.appendChild(div);
            });
        }
        list.classList.remove("hidden");
    });
}

function loadGame(nombre) {
    api("/load_game", { method: "POST", body: { nombre } }).then(data => {
        if (data.ok) {
            gameState = data.state;
            showScreen("game");
            addNarrative(`Partida cargada. ${data.mensaje}`, "system");
        } else {
            alert(data.mensaje);
        }
    });
}

// ═══ Creación de personaje ═══

function loadCreationScreen() {
    // Cargar razas
    api("/races").then(races => {
        const container = document.getElementById("races-list");
        container.innerHTML = "";
        races.forEach(raza => {
            const card = document.createElement("div");
            card.className = `race-card ${raza.id === "humano" ? "selected" : ""}`;
            card.dataset.razaId = raza.id;
            const pros = raza.capacidades.map(c => `<div class="pro">+ ${c.nombre}</div>`).join("");
            const cons = raza.desventajas.map(d => `<div class="con">- ${d.nombre}</div>`).join("");
            card.innerHTML = `
                <h4>${raza.nombre}</h4>
                <p>${raza.descripcion}</p>
                <div class="race-traits">${pros}${cons}</div>
            `;
            card.onclick = () => {
                document.querySelectorAll("#races-list .race-card").forEach(c => c.classList.remove("selected"));
                card.classList.add("selected");
                document.getElementById("char-raza").value = raza.id;
                updateAttributePreview();
            };
            container.appendChild(card);
        });
    });

    // Cargar clases
    api("/classes").then(clases => {
        const container = document.getElementById("classes-list");
        container.innerHTML = "";
        clases.forEach(clase => {
            const card = document.createElement("div");
            card.className = `race-card ${clase.id === "aventurero" ? "selected" : ""}`;
            card.dataset.claseId = clase.id;
            const pros = clase.ventajas.map(v => `<div class="pro">+ ${v}</div>`).join("");
            const cons = clase.desventajas.map(d => `<div class="con">- ${d}</div>`).join("");
            card.innerHTML = `
                <h4>${clase.nombre}</h4>
                <p>${clase.descripcion}</p>
                <div class="race-traits">${pros}${cons}</div>
            `;
            card.onclick = () => {
                document.querySelectorAll("#classes-list .race-card").forEach(c => c.classList.remove("selected"));
                card.classList.add("selected");
                document.getElementById("char-clase").value = clase.id;
                updateAttributePreview();
            };
            container.appendChild(card);
        });
        // Preview inicial
        updateAttributePreview();
    });

    // Form submit
    document.getElementById("character-form").onsubmit = submitCharacter;
}

async function updateAttributePreview() {
    const razaId = document.getElementById("char-raza").value;
    const claseId = document.getElementById("char-clase").value;

    const data = await api("/preview_character", {
        method: "POST",
        body: { raza_id: razaId, clase_id: claseId },
    });

    // Atributos
    const attrsContainer = document.getElementById("attributes-preview");
    attrsContainer.innerHTML = "";
    Object.entries(data.atributos).forEach(([key, attr]) => {
        const div = document.createElement("div");
        div.className = "attr-item";
        const mod = attr.valor - 10;
        const modStr = mod >= 0 ? `+${mod}` : `${mod}`;
        const modColor = mod > 0 ? "var(--green-bright)" : mod < 0 ? "var(--red-bright)" : "var(--text-dim)";
        div.innerHTML = `
            <label>${attr.nombre}</label>
            <div class="attr-controls" style="justify-content: center;">
                <span class="attr-value">${attr.valor}</span>
                <span style="color: ${modColor}; font-size: 0.8rem;">(${modStr})</span>
            </div>
        `;
        attrsContainer.appendChild(div);
    });

    // Afinidades
    const affContainer = document.getElementById("affinities-preview");
    affContainer.innerHTML = "";
    const elementos = { fuego: "🔥", agua: "💧", aire: "💨", tierra: "🪨", luz: "✨", sombra: "🌑" };
    const afEntries = Object.entries(data.afinidades).filter(([_, v]) => v > 0);
    if (afEntries.length === 0) {
        affContainer.innerHTML = '<p style="color: var(--text-dim); font-size: 0.85rem;">Sin afinidades mágicas</p>';
    } else {
        afEntries.forEach(([elem, nivel]) => {
            const span = document.createElement("span");
            span.className = "affinity-badge";
            span.innerHTML = `${elementos[elem] || "✦"} ${elem.charAt(0).toUpperCase() + elem.slice(1)} <strong>·${nivel}</strong>`;
            affContainer.appendChild(span);
        });
    }
}

function submitCharacter(e) {
    e.preventDefault();
    // Los atributos y afinidades se calculan en el servidor según raza + clase
    const datos = {
        nombre: document.getElementById("char-nombre").value,
        edad: parseInt(document.getElementById("char-edad").value) || 18,
        genero: document.getElementById("char-genero").value,
        apariencia: document.getElementById("char-apariencia").value,
        raza_id: document.getElementById("char-raza").value,
        familia: document.getElementById("char-familia").value,
        clase_social: document.getElementById("char-clase-social").value,
        clase_personaje: document.getElementById("char-clase").value,
        historia: document.getElementById("char-historia").value,
    };

    api("/create_character", { method: "POST", body: datos }).then(data => {
        gameState = data.state;
        showScreen("game");
        addNarrative(data.mensaje, "system");
        addNarrative("Tu historia comienza en Valdeluz. ¿Qué quieres hacer?", "system");
    });
}

// ═══ Estado del juego ═══

async function refreshState() {
    const data = await api("/state");
    if (data.error) return;
    gameState = data;
    updateCharacterPanel(data.character);
    updateClock(data.clock);
    updateLocation(data.character);
    updateNpcsList();
    updateMapList();
    updateInventoryList();

    if (data.terminada) {
        showDeathScreen(data.causa_muerte);
        return;
    }
    checkLevelUp();
}

function updateCharacterPanel(char) {
    if (!char) return;
    document.getElementById("char-name").textContent = char.nombre;
    document.getElementById("char-subtitle").textContent =
        `${char.edad} años — ${char.raza} — ${char.clase_personaje}`;

    updateBar("vida", char.vida, char.vida_max);
    updateBar("mana", char.mana, char.mana_max);
    updateBar("energia", char.energia, char.energia_max);
    updateBar("saciedad", char.saciedad, 100);

    const nivelEl = document.getElementById("char-nivel");
    nivelEl.textContent = char.nivel;
    if (char.puntos_pendientes > 0) {
        nivelEl.innerHTML = `${char.nivel} <span style="color: var(--gold-bright); cursor: pointer;" onclick="showLevelUpModal()" title="Tenés puntos sin distribuir">⬆️${char.puntos_pendientes}</span>`;
    }
    document.getElementById("char-exp").textContent = `${char.experiencia}/${char.experiencia_siguiente}`;
    document.getElementById("char-dinero").textContent = char.dinero_texto;
    document.getElementById("char-banco").textContent = char.banco_texto;

    // Atributos
    const attrsContainer = document.getElementById("char-attrs");
    attrsContainer.innerHTML = "";
    Object.entries(char.atributos).forEach(([key, attr]) => {
        const div = document.createElement("div");
        div.className = "attr-row";
        div.innerHTML = `
            <span class="attr-name">${attr.nombre}</span>
            <span><span class="attr-val">${attr.valor}</span> <span class="attr-mod">${attr.mod >= 0 ? "+" : ""}${attr.mod}</span></span>
        `;
        attrsContainer.appendChild(div);
    });
}

function updateBar(name, current, max) {
    const pct = max > 0 ? (current / max) * 100 : 0;
    document.getElementById(`bar-${name}`).style.width = `${pct}%`;
    document.getElementById(`text-${name}`).textContent = `${current}/${max}`;
}

function updateClock(clock) {
    document.getElementById("clock-fecha").textContent = clock.fecha;
    document.getElementById("clock-hora").textContent =
        `${clock.dia_semana} — ${clock.estacion}`;
}

function updateLocation(char) {
    if (!char) return;
    api("/map").then(data => {
        if (data.actual) {
            document.getElementById("location-name").textContent = data.actual.nombre;
            document.getElementById("location-desc").textContent = data.actual.descripcion;
            document.getElementById("location-icon").textContent = data.actual.icono || "📍";

            // Fondo de la escena: imagen real si existe, si no atmósfera por tipo de zona
            const bg = document.getElementById("scene-bg");
            const imgUrl = `/static/img/locations/${data.actual.id}.jpg`;
            const img = new Image();
            img.onload = () => {
                bg.style.backgroundImage = `url(${imgUrl})`;
                bg.className = "scene-bg";
            };
            img.onerror = () => {
                bg.style.backgroundImage = "";
                // Clase de atmósfera según la zona
                let zonaClass = "zona-interior";
                const id = data.actual.id;
                const peligro = data.actual.nivel_peligro || 0;
                if (peligro >= 5) zonaClass = "zona-peligrosa";
                else if (id.includes("bosque") || id.includes("pantano") || id.includes("granjas")) zonaClass = "zona-bosque";
                else if (id.includes("montana") || id.includes("cueva") || id.includes("torre")) zonaClass = "zona-montana";
                else if (id.includes("ruina")) zonaClass = "zona-ruina";
                else if (id.includes("ciudad") || id.includes("plaza") || id.includes("barrio") || id.includes("castillo") || id.includes("templo")) zonaClass = "zona-ciudad";
                bg.className = `scene-bg ${zonaClass}`;
            };
            img.src = imgUrl;
        }

        // Viaje rápido a conexiones directas
        const qt = document.getElementById("quick-travel");
        qt.innerHTML = "";
        if (data.conexiones_directas && data.conexiones_directas.length > 0) {
            const label = document.createElement("span");
            label.className = "quick-travel-label";
            label.textContent = "Ir a:";
            qt.appendChild(label);
            data.conexiones_directas.forEach(conn => {
                const btn = document.createElement("button");
                btn.className = "quick-travel-btn";
                const danger = conn.nivel_peligro >= 5 ? " ⚠️" : "";
                btn.textContent = `${conn.icono} ${conn.nombre}${danger}`;
                btn.title = conn.zona_segura ? "Zona segura" : `Peligro ${conn.nivel_peligro}`;
                btn.onclick = () => quickTravel(conn.id);
                qt.appendChild(btn);
            });
        }
    });
}

// ═══ Modal de eventos con opciones ═══

function showEventModal(titulo, texto, opciones = [], icono = "⚡") {
    document.getElementById("event-icon").textContent = icono;
    document.getElementById("event-title").textContent = titulo;
    document.getElementById("event-text").textContent = texto;

    const container = document.getElementById("event-options");
    container.innerHTML = "";

    if (opciones.length === 0) {
        // Sin opciones: solo botón de continuar
        opciones = [{ texto: "Continuar", icono: "▶️", accion: () => closeEventModal() }];
    }

    opciones.forEach(op => {
        const btn = document.createElement("button");
        btn.className = `event-option-btn ${op.clase || ""}`;
        btn.innerHTML = `
            <span class="option-icon">${op.icono || "▸"}</span>
            <span>${op.texto}${op.hint ? `<span class="option-hint">${op.hint}</span>` : ""}</span>
        `;
        btn.onclick = () => {
            if (op.accion) {
                op.accion();
            } else {
                closeEventModal();
            }
        };
        container.appendChild(btn);
    });

    document.getElementById("event-modal").classList.remove("hidden");
}

function closeEventModal() {
    document.getElementById("event-modal").classList.add("hidden");
}

// ═══ Personajes en la escena ═══

function showCharactersInScene(personajes) {
    const container = document.getElementById("scene-characters");
    container.innerHTML = "";
    personajes.forEach(p => {
        const div = document.createElement("div");
        div.className = "scene-character";
        div.innerHTML = `
            <div class="char-sprite">${p.sprite || "🧑"}</div>
            <div class="char-name">${p.nombre}</div>
        `;
        container.appendChild(div);
    });
}

function clearSceneCharacters() {
    document.getElementById("scene-characters").innerHTML = "";
}

// ═══ Log colapsable ═══

function toggleLog() {
    const log = document.getElementById("narrative-log");
    const header = document.querySelector(".log-header");
    log.classList.toggle("collapsed");
    header.classList.toggle("collapsed");
    document.getElementById("log-toggle-icon").textContent =
        log.classList.contains("collapsed") ? "▶" : "▼";
}

async function quickTravel(destino) {
    await doAction("viajar", { destino, medio: "a_pie" });
    updateLocation(gameState?.character);
    updateMapList();
    updateNpcsList();
}

// ═══ Acciones ═══

async function doAction(accion, params = {}) {
    const data = await api(`/action/${accion}`, { method: "POST", body: params });
    if (data.error) {
        addNarrative(data.error, "error");
        return;
    }
    if (data.resultado) {
        const type = data.resultado.includes("❌") || data.resultado.includes("FALLO") ? "error"
            : data.resultado.includes("✅") || data.resultado.includes("ÉXITO") ? "success"
            : data.resultado.includes("🎲") ? "dice"
            : "";
        addNarrative(data.resultado, type);

        // Detectar interrupciones de viaje → mostrar como evento con opciones
        if (data.resultado.includes("Interrupción") || data.resultado.includes("emboscada")) {
            mostrarEventoViaje(data.resultado);
        }
        // Detectar descubrimientos → evento
        else if (data.resultado.includes("Descubriste")) {
            const match = data.resultado.match(/Descubriste:?\s*([^!\n]+)/);
            if (match) {
                showEventModal(
                    "¡Nuevo lugar descubierto!",
                    data.resultado,
                    [{ texto: "Continuar explorando", icono: "🧭", clase: "primary" }],
                    "🗺️"
                );
            }
        }
        // Detectar zona segura al intentar combatir
        else if (data.resultado.includes("zona segura")) {
            showEventModal(
                "Zona segura",
                data.resultado,
                [{ texto: "Entendido", icono: "🕊️", clase: "primary" }],
                "🕊️"
            );
        }
    }
    if (data.state) {
        gameState = data.state;
        updateCharacterPanel(data.state.character);
        updateClock(data.state.clock);
        updateNpcsList();
        updateMapList();
        updateInventoryList();
        updateLocation(data.state.character);
    }
    if (data.muerte) {
        showDeathScreen(data.muerte);
        return;
    }
    if (data.state) {
        checkLevelUp();
    }
}

function mostrarEventoViaje(resultado) {
    // Extraer las opciones del texto del resultado
    const opcionesMatch = resultado.match(/Opciones:\s*(.+)/);
    let opciones = [];
    if (opcionesMatch) {
        const lista = opcionesMatch[1].split(",").map(s => s.trim());
        const iconos = { "Luchar": "⚔️", "Intentar huir": "🏃", "Negociar": "🤝", "Hablar": "💬", "Seguir de largo": "🚶", "Esperar": "⏳", "Buscar refugio": "⛺", "Continuar bajo la lluvia": "🌧️" };
        opciones = lista.map(op => ({
            texto: op,
            icono: iconos[op] || "▸",
            clase: op === "Luchar" ? "danger" : op === "Negociar" || op === "Hablar" ? "primary" : "",
            accion: () => {
                closeEventModal();
                resolverEventoViaje(op);
            },
        }));
    }
    const texto = resultado.replace(/Opciones:.*/s, "").replace(/📅.*/s, "").trim();
    showEventModal("⚠️ ¡Interrupción en el viaje!", texto, opciones, "⚠️");
}

async function resolverEventoViaje(opcion) {
    const data = await api("/action/resolver_evento", {
        method: "POST",
        body: { opcion },
    });
    if (data.resultado) {
        addNarrative(data.resultado, "system");
    }
    if (data.state) {
        gameState = data.state;
        updateCharacterPanel(data.state.character);
        updateClock(data.state.clock);
        updateLocation(data.state.character);
    }
}

function switchTab(tab) {
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach(c => c.classList.remove("active"));
    document.querySelector(`[data-tab="${tab}"]`).classList.add("active");
    document.getElementById(`tab-${tab}`).classList.add("active");

    if (tab === "npcs") updateNpcsList();
    if (tab === "map") updateMapList();
    if (tab === "inventory") updateInventoryList();
}

// ═══ NPCs ═══

async function updateNpcsList() {
    const data = await api("/npcs");
    const container = document.getElementById("npcs-list");
    container.innerHTML = "";
    if (data.length === 0) {
        container.innerHTML = '<p class="empty-msg">No hay nadie aquí­.</p>';
        return;
    }
    data.forEach(npc => {
        const card = document.createElement("div");
        card.className = "npc-card";
        let actionBtn = "";
        if (npc.es_companero) {
            actionBtn = `<button class="btn btn-secondary btn-small" onclick="event.stopPropagation(); dismissCompanion('${npc.id}')">Despedir</button>`;
        } else if (npc.puede_reclutar) {
            actionBtn = `<button class="btn btn-primary btn-small" onclick="event.stopPropagation(); recruitCompanion('${npc.id}')">🤝 Reclutar</button>`;
        } else if (!npc.confianza_suficiente) {
            actionBtn = `<span style="font-size: 0.75rem; color: var(--text-dim);">Ganate su confianza para reclutar</span>`;
        }
        card.innerHTML = `
            <h4>${npc.nombre} ${npc.es_companero ? "🤝" : ""}</h4>
            <p>${npc.descripcion}</p>
            <div class="npc-impression">${npc.impresion}</div>
            <div style="margin-top: 8px; display: flex; gap: 6px; justify-content: flex-end;">${actionBtn}</div>
        `;
        card.onclick = () => openDialogue(npc);
        container.appendChild(card);
    });
}

async function recruitCompanion(npcId) {
    const data = await api("/action/reclutar", { method: "POST", body: { npc_id: npcId } });
    if (data.resultado) addNarrative(data.resultado, "success");
    if (data.state) {
        gameState = data.state;
        updateCharacterPanel(data.state.character);
    }
    updateNpcsList();
}

async function dismissCompanion(npcId) {
    const data = await api("/action/despedir", { method: "POST", body: { npc_id: npcId } });
    if (data.resultado) addNarrative(data.resultado, "system");
    if (data.state) {
        gameState = data.state;
        updateCharacterPanel(data.state.character);
    }
    updateNpcsList();
}

function openDialogue(npc) {
    currentDialogueNpc = npc;
    document.getElementById("dialogue-npc-name").textContent = npc.nombre;
    document.getElementById("dialogue-npc-impression").textContent = npc.impresion;
    document.getElementById("dialogue-text").textContent =
        `*${npc.nombre} te mira expectante.*`;
    document.getElementById("dialogue-input").value = "";
    document.getElementById("dialogue-modal").classList.remove("hidden");
    document.getElementById("dialogue-input").focus();

    // Mostrar al NPC en la escena de fondo
    const sprites = { iria: "🧙‍♀️", panadera: "👩‍🍳", herrero: "🧔", capitan: "🛡️", curandera: "👩‍⚕️", comerciante: "🧳", exploradora: "🏹" };
    showCharactersInScene([
        { nombre: gameState?.character?.nombre || "Vos", sprite: "🧑‍🎤" },
        { nombre: npc.nombre, sprite: sprites[npc.id] || "🧑" },
    ]);
}

function closeDialogue() {
    document.getElementById("dialogue-modal").classList.add("hidden");
    currentDialogueNpc = null;
    clearSceneCharacters();
}

async function sendDialogue() {
    const input = document.getElementById("dialogue-input");
    const mensaje = input.value.trim();
    if (!mensaje || !currentDialogueNpc) return;

    document.getElementById("dialogue-text").textContent = "...";
    input.value = "";

    const data = await api("/action/hablar", {
        method: "POST",
        body: { npc_id: currentDialogueNpc.id, mensaje },
    });

    if (data.resultado) {
        document.getElementById("dialogue-text").textContent = data.resultado;
        addNarrative(`💬 ${data.resultado}`, "");
    }
    if (data.state) {
        gameState = data.state;
        updateCharacterPanel(data.state.character);
        updateClock(data.state.clock);
    }
}

// ═══ Mapa ═══

async function updateMapList() {
    const data = await api("/map");
    const container = document.getElementById("map-list");
    container.innerHTML = "";
    if (!data.ubicaciones || data.ubicaciones.length === 0) {
        container.innerHTML = '<p class="empty-msg">No conoces ningún lugar.</p>';
        return;
    }
    data.ubicaciones.forEach(ubic => {
        const div = document.createElement("div");
        div.className = `map-item ${ubic.es_actual ? "current" : ""}`;
        const danger = ubic.nivel_peligro > 3
            ? `<span class="map-danger">⚠ Peligro ${ubic.nivel_peligro}</span>` : "";
        div.innerHTML = `
            <h4>${ubic.icono || "📍"} ${ubic.nombre} ${ubic.es_actual ? "📍" : ""}</h4>
            <span class="map-type">${ubic.tipo}</span>
            <p>${ubic.descripcion}</p>
            ${danger}
        `;
        if (!ubic.es_actual) {
            div.onclick = () => travelTo(ubic.id);
        }
        container.appendChild(div);
    });
}

async function travelTo(destino) {
    const medio = prompt("¿Medio de transporte? (a_pie, caballo, carruaje, barco, magia)", "a_pie");
    if (!medio) return;
    await doAction("viajar", { destino, medio });
    switchTab("map");
}

// ═══ Inventario ═══

async function updateInventoryList() {
    const data = await api("/inventory");
    const container = document.getElementById("inventory-list");
    container.innerHTML = "";

    document.getElementById("inventory-weight").textContent =
        `${data.peso_actual}/${data.peso_max} kg`;

    if (!data.items || data.items.length === 0) {
        container.innerHTML = '<p class="empty-msg">Mochila vacía.</p>';
        return;
    }

    data.items.forEach(item => {
        const div = document.createElement("div");
        div.className = "inventory-item";
        div.innerHTML = `
            <span class="item-name">${item.nombre}</span>
            <span>
                <span class="item-qty">x${item.cantidad}</span>
                <span class="item-weight"> ${item.peso_total}kg</span>
            </span>
        `;
        div.title = `${item.descripcion}\nValor: ${item.valor_texto}`;
        if (item.es_consumible) {
            div.onclick = () => useItem(item.id);
            div.style.cursor = "pointer";
        }
        container.appendChild(div);
    });
}

async function useItem(itemId) {
    // Por ahora solo mostrar info; el uso seExpande después
    addNarrative(`Usaste ${itemId}. (Función en desarrollo)`, "system");
}

// ═══ Modales ═══

function showPanel(panel) {
    const modal = document.getElementById("modal-overlay");
    const body = document.getElementById("modal-body");
    modal.classList.remove("hidden");

    if (panel === "shop") {
        loadShop(body);
    } else if (panel === "character") {
        loadCharacterSheet(body);
    } else if (panel === "spells") {
        loadSpellsPanel(body);
    } else if (panel === "combat") {
        closeModal();
        showCombatSetup();
    }
}

function closeModal() {
    document.getElementById("modal-overlay").classList.add("hidden");
}

async function loadShop(container) {
    const data = await api("/shop");
    container.innerHTML = `
        <h2>🛒 Tienda</h2>
        <p style="color: var(--gold); margin-bottom: 16px;">Tu dinero: ${data.dinero_texto}</p>
        <div class="shop-grid" id="shop-grid"></div>
    `;
    const grid = document.getElementById("shop-grid");
    data.items.forEach(item => {
        const div = document.createElement("div");
        div.className = "shop-item";
        div.innerHTML = `
            <h4>${item.nombre}</h4>
            <p>${item.descripcion}</p>
            <div class="shop-item-footer">
                <span class="shop-price">${item.valor_texto}</span>
                <button class="btn btn-primary btn-small" onclick="buyItem('${item.id}')">Comprar</button>
            </div>
        `;
        grid.appendChild(div);
    });
}

async function buyItem(itemId) {
    await doAction("comprar", { item_id: itemId, cantidad: 1 });
    closeModal();
}

async function loadCharacterSheet(container) {
    const char = gameState?.character;
    if (!char) return;

    let rasgosHtml = char.rasgos.map(r => `
        <div class="trait-item ${r.tipo}">
            <strong>${r.nombre}</strong> — ${r.descripcion}
        </div>
    `).join("") || "<p class='empty-msg'>Sin rasgos</p>";

    let habHtml = char.habilidades.map(h => `
        <div class="sheet-item"><span>${h.nombre}</span><span>${h.rareza} (dominio ${h.dominio})</span></div>
    `).join("") || "<p class='empty-msg'>Sin habilidades</p>";

    container.innerHTML = `
        <h2>📋 ${char.nombre}</h2>
        <div class="sheet-section">
            <h3>Información</h3>
            <div class="sheet-grid">
                <div class="sheet-item"><span>Edad</span><span>${char.edad} (${char.edad_biologica} bio)</span></div>
                <div class="sheet-item"><span>Raza</span><span>${char.raza}</span></div>
                <div class="sheet-item"><span>Clase</span><span>${char.clase_personaje}</span></div>
                <div class="sheet-item"><span>Clase social</span><span>${char.clase_social}</span></div>
                <div class="sheet-item"><span>Nivel</span><span>${char.nivel}</span></div>
                <div class="sheet-item"><span>Plano</span><span>${char.plano}</span></div>
            </div>
        </div>
        <div class="sheet-section">
            <h3>Rasgos</h3>
            ${rasgosHtml}
        </div>
        <div class="sheet-section">
            <h3>Habilidades</h3>
            ${habHtml}
        </div>
    `;
}

async function loadSpellsPanel(container) {
    const char = gameState?.character;
    if (!char) return;

    let spellsHtml = char.grimorio.map(h => `
        <div class="shop-item">
            <h4>${h.nombre}</h4>
            <p>${h.descripcion}</p>
            <div class="shop-item-footer">
                <span style="color: var(--blue-bright)">${h.elemento} — ${h.costo_mana} maná</span>
                <button class="btn btn-primary btn-small" onclick="castSpell('${h.id}')">Lanzar</button>
            </div>
        </div>
    `).join("") || "<p class='empty-msg'>Tu grimorio está vacío.</p>";

    container.innerHTML = `
        <h2>✨ Grimorio</h2>
        <div class="shop-grid" style="margin-top: 16px;">${spellsHtml}</div>
        <hr style="border-color: var(--border); margin: 20px 0;">
        <h3>Crear nuevo hechizo</h3>
        <div class="form-group" style="margin-top: 12px;">
            <input type="text" id="new-spell-name" placeholder="Nombre del hechizo" style="margin-bottom: 8px;">
            <select id="new-spell-element" style="margin-bottom: 8px;">
                <option value="fuego">Fuego</option>
                <option value="agua">Agua</option>
                <option value="aire">Aire</option>
                <option value="tierra">Tierra</option>
                <option value="luz">Luz</option>
                <option value="sombra">Sombra</option>
            </select>
            <textarea id="new-spell-desc" rows="2" placeholder="¿Qué quieres conseguir?"></textarea>
            <button class="btn btn-primary" style="margin-top: 8px;" onclick="createSpell()">Crear Hechizo</button>
        </div>
    `;
}

async function castSpell(spellId) {
    await doAction("lanzar_hechizo", { hechizo_id: spellId });
    closeModal();
}

async function createSpell() {
    const nombre = document.getElementById("new-spell-name").value;
    const elemento = document.getElementById("new-spell-element").value;
    const descripcion = document.getElementById("new-spell-desc").value;
    if (!nombre || !descripcion) {
        alert("Completa el nombre y la descripción.");
        return;
    }
    await doAction("crear_hechizo", { nombre, elemento, descripcion });
    closeModal();
}

// ═══ Combate ═══

async function showCombatSetup() {
    // El backend sortea los enemigos según la zona actual
    const data = await api("/action/combatir", { method: "POST", body: {} });
    if (data.resultado) {
        const esZonaSegura = data.resultado.includes("zona segura");
        addNarrative(data.resultado, esZonaSegura ? "system" : "combat");
        if (esZonaSegura) {
            showEventModal(
                "🕊️ Zona segura",
                data.resultado,
                [{ texto: "Entendido", icono: "🕊️", clase: "primary" }],
                "🕊️"
            );
            return;
        }
    }
    if (data.state) {
        gameState = data.state;
        updateCharacterPanel(data.state.character);
    }
    document.getElementById("combat-modal").classList.remove("hidden");
    updateCombatUI();
    updateSceneCombat();
}

async function startCombat(enemigos) {
    const data = await api("/action/combatir", { method: "POST", body: { enemigos } });
    if (data.resultado) {
        addNarrative(data.resultado, "combat");
    }
    document.getElementById("combat-modal").classList.remove("hidden");
    updateCombatUI();
    updateSceneCombat();
}

async function updateSceneCombat() {
    const data = await api("/combat");
    if (!data.en_combate) {
        clearSceneCharacters();
        return;
    }
    const spritesEnemigos = {
        "Lobo": "🐺", "Bandido": "🗡️", "Guardia": "🛡️", "Troll": "👹",
        "Harpía": "🦅", "Esqueleto": "💀", "Espectro": "👻", "Espíritu_del_bosque": "🌿",
    };
    const personajes = data.combatientes
        .filter(c => c.vivo)
        .map(c => ({
            nombre: c.nombre,
            sprite: c.es_protagonista ? "🧑‍🎤"
                : c.es_enemigo ? (spritesEnemigos[c.nombre] || "👹")
                : "🧝",
        }));
    showCharactersInScene(personajes);
}

async function updateCombatUI() {
    const data = await api("/combat");
    if (!data.en_combate) {
        document.getElementById("combat-modal").classList.add("hidden");
        return;
    }

    document.getElementById("combat-round").textContent = `Ronda ${data.ronda}`;

    const container = document.getElementById("combat-combatants");
    container.innerHTML = "";
    data.combatientes.forEach(c => {
        const div = document.createElement("div");
        div.className = `combatant ${c.es_enemigo ? "enemy" : "player"} ${c.es_turno_actual ? "active-turn" : ""} ${!c.vivo ? "dead" : ""}`;
        const hpPct = c.vida_max > 0 ? (c.vida / c.vida_max) * 100 : 0;
        div.innerHTML = `
            <span class="combatant-name">${c.es_turno_actual ? "▶ " : ""}${c.nombre}</span>
            <div class="combatant-hp-bar"><div class="combatant-hp-fill" style="width: ${hpPct}%"></div></div>
            <span class="combatant-hp-text">${c.vida}/${c.vida_max}</span>
        `;
        container.appendChild(div);
    });

    // Acciones
    const actionsContainer = document.getElementById("combat-actions");
    actionsContainer.innerHTML = "";
    if (data.es_turno_jugador && !data.terminado) {
        const enemigos = data.combatientes.filter(c => c.es_enemigo && c.vivo);

        // Fila 1: Ataques básicos
        const rowAttacks = document.createElement("div");
        rowAttacks.className = "combat-action-row";
        enemigos.forEach(enemy => {
            const btn = document.createElement("button");
            btn.className = "btn btn-danger btn-small";
            btn.textContent = `🗡️ ${enemy.nombre}`;
            btn.onclick = () => combatAttack(enemy.id);
            rowAttacks.appendChild(btn);
        });
        actionsContainer.appendChild(rowAttacks);

        // Fila 2: Acciones especiales
        const rowSpecial = document.createElement("div");
        rowSpecial.className = "combat-action-row";

        const defBtn = document.createElement("button");
        defBtn.className = "btn btn-secondary btn-small";
        defBtn.textContent = "🛡️ Defender";
        defBtn.onclick = () => combatAction("combate_defender");
        rowSpecial.appendChild(defBtn);

        const magicBtn = document.createElement("button");
        magicBtn.className = "btn btn-secondary btn-small";
        magicBtn.textContent = "✨ Magia";
        magicBtn.onclick = () => showCombatMagic(enemigos);
        rowSpecial.appendChild(magicBtn);

        const itemBtn = document.createElement("button");
        itemBtn.className = "btn btn-secondary btn-small";
        itemBtn.textContent = "🧪 Items";
        itemBtn.onclick = () => showCombatItems();
        rowSpecial.appendChild(itemBtn);

        const fleeBtn = document.createElement("button");
        fleeBtn.className = "btn btn-secondary btn-small";
        fleeBtn.textContent = "🏃 Huir";
        fleeBtn.onclick = () => combatAction("combate_huir");
        rowSpecial.appendChild(fleeBtn);

        actionsContainer.appendChild(rowSpecial);

        // Área para submenús (magia/items)
        const submenu = document.createElement("div");
        submenu.id = "combat-submenu";
        submenu.className = "combat-submenu";
        actionsContainer.appendChild(submenu);

    } else if (data.terminado) {
        const btn = document.createElement("button");
        btn.className = "btn btn-primary";
        btn.textContent = "Continuar";
        btn.onclick = () => {
            document.getElementById("combat-modal").classList.add("hidden");
            clearSceneCharacters();
            refreshState();
        };
        actionsContainer.appendChild(btn);
        clearSceneCharacters();
    } else {
        actionsContainer.innerHTML = '<p style="color: var(--text-dim);">Turno del enemigo...</p>';
        // Auto-procesar turno enemigo después de un momento
        setTimeout(() => processEnemyTurn(), 1500);
    }
}

async function combatAttack(objetivoId) {
    const data = await api("/action/atacar", { method: "POST", body: { objetivo_id: objetivoId } });
    if (data.resultado) {
        addNarrative(data.resultado, "combat");
        const log = document.getElementById("combat-log");
        const entry = document.createElement("div");
        entry.textContent = data.resultado;
        log.appendChild(entry);
        log.scrollTop = log.scrollHeight;
    }
    if (data.muerte) {
        addNarrative(data.muerte, "error");
        document.getElementById("combat-modal").classList.add("hidden");
        clearSceneCharacters();
        showDeathScreen(data.muerte);
        return;
    }
    updateCombatUI();
    updateSceneCombat();
}

async function combatAction(accion, params = {}) {
    const data = await api(`/action/${accion}`, { method: "POST", body: params });
    if (data.resultado) {
        addNarrative(data.resultado, "combat");
        const log = document.getElementById("combat-log");
        const entry = document.createElement("div");
        entry.textContent = data.resultado;
        log.appendChild(entry);
        log.scrollTop = log.scrollHeight;
    }
    if (data.state) {
        gameState = data.state;
        updateCharacterPanel(data.state.character);
    }
    if (data.muerte) {
        addNarrative(data.muerte, "error");
        document.getElementById("combat-modal").classList.add("hidden");
        return;
    }
    // Si el combate terminó (huida exitosa), cerrar modal
    const combatCheck = await api("/combat");
    if (!combatCheck.en_combate) {
        document.getElementById("combat-modal").classList.add("hidden");
        clearSceneCharacters();
        refreshState();
        return;
    }
    updateCombatUI();
    updateSceneCombat();
}

async function showCombatMagic(enemigos) {
    const submenu = document.getElementById("combat-submenu");
    if (!submenu) return;

    const data = await api("/combat/opciones");
    if (!data.hechizos || data.hechizos.length === 0) {
        submenu.innerHTML = '<p style="color: var(--text-dim); font-size: 0.85rem;">No tienes hechizos en tu grimorio.</p>';
        return;
    }

    submenu.innerHTML = '<p style="color: var(--gold); font-size: 0.85rem; margin-bottom: 8px;">✨ Elige hechizo y objetivo:</p>';
    data.hechizos.forEach(h => {
        const row = document.createElement("div");
        row.className = "combat-submenu-row";
        const disabled = !h.puede_usar ? "disabled" : "";
        const estilo = !h.puede_usar ? "opacity: 0.4;" : "";
        row.innerHTML = `
            <span style="${estilo}">${h.nombre} (${h.costo_mana} maná)</span>
            <span>
                ${enemigos.map(e =>
                    `<button class="btn btn-danger btn-small" style="${estilo}" ${disabled}
                        onclick="combatAction('combate_magia', {hechizo_id: '${h.id}', objetivo_id: '${e.id}'})">${e.nombre}</button>`
                ).join(" ")}
            </span>
        `;
        submenu.appendChild(row);
    });
}

async function showCombatItems() {
    const submenu = document.getElementById("combat-submenu");
    if (!submenu) return;

    const data = await api("/combat/opciones");
    if (!data.items || data.items.length === 0) {
        submenu.innerHTML = '<p style="color: var(--text-dim); font-size: 0.85rem;">No tienes items usables en combate.</p>';
        return;
    }

    submenu.innerHTML = '<p style="color: var(--gold); font-size: 0.85rem; margin-bottom: 8px;">🧪 Elige item:</p>';
    data.items.forEach(item => {
        const btn = document.createElement("button");
        btn.className = "btn btn-secondary btn-small";
        btn.style.marginRight = "6px";
        const efecto = Object.entries(item.efecto).map(([k, v]) => `+${v} ${k}`).join(", ");
        btn.textContent = `${item.nombre} x${item.cantidad} (${efecto})`;
        btn.onclick = () => combatAction("combate_item", { item_id: item.id });
        submenu.appendChild(btn);
    });
}

async function processEnemyTurn() {
    const combatData = await api("/combat");
    if (!combatData.en_combate || combatData.es_turno_jugador || combatData.terminado) {
        updateCombatUI();
        return;
    }

    const data = await api("/action/turno_enemigo", { method: "POST", body: {} });
    if (data.resultado) {
        addNarrative(data.resultado, "combat");
        const log = document.getElementById("combat-log");
        const entry = document.createElement("div");
        entry.textContent = data.resultado;
        log.appendChild(entry);
        log.scrollTop = log.scrollHeight;
    }
    if (data.state) {
        gameState = data.state;
        updateCharacterPanel(data.state.character);
    }
    if (data.muerte) {
        addNarrative(data.muerte, "error");
        document.getElementById("combat-modal").classList.add("hidden");
        clearSceneCharacters();
        showDeathScreen(data.muerte);
        return;
    }
    updateCombatUI();
    updateSceneCombat();
}

// ═══ Despertar ═══

async function checkDespertar() {
    const data = await api("/despertar");
    if (!data.pendiente) {
        addNarrative("No tienes ningún Despertar pendiente. Sigue entrenando y progresando.", "system");
        return;
    }

    const container = document.getElementById("awakening-cards");
    container.innerHTML = "";
    data.cartas.forEach((carta, i) => {
        const card = document.createElement("div");
        card.className = `awakening-card rareza-${carta.rareza}`;
        card.innerHTML = `
            <span class="card-rareza">${carta.rareza_nombre}</span>
            <span class="card-nombre">${carta.nombre}</span>
            <span class="card-tipo">${carta.tipo}</span>
            <p class="card-efecto">${carta.efecto}</p>
            <span class="card-costo">🔮 ${carta.costo_mana} maná</span>
            <p class="card-ejemplo">${carta.ejemplo_dominio}</p>
        `;
        card.onclick = () => chooseCard(i + 1);
        container.appendChild(card);
    });

    document.getElementById("awakening-modal").classList.remove("hidden");
}

async function chooseCard(indice) {
    const data = await api("/action/elegir_carta", { method: "POST", body: { indice } });
    document.getElementById("awakening-modal").classList.add("hidden");
    if (data.resultado) {
        addNarrative(data.resultado, "success");
    }
    if (data.state) {
        gameState = data.state;
        updateCharacterPanel(data.state.character);
    }
}

// ═══ Muerte ═══

function showDeathScreen(causa) {
    const char = gameState?.character;
    document.getElementById("death-cause").textContent = causa || "Tu vida llegó a su fin.";
    
    if (char) {
        document.getElementById("death-stats").innerHTML = `
            <div class="sheet-item"><span>Nombre</span><span>${char.nombre}</span></div>
            <div class="sheet-item"><span>Nivel alcanzado</span><span>${char.nivel}</span></div>
            <div class="sheet-item"><span>Edad</span><span>${char.edad} años</span></div>
            <div class="sheet-item"><span>Raza</span><span>${char.raza}</span></div>
        `;
    }
    showScreen("death");
}

// ═══ Level Up ═══

function checkLevelUp() {
    const char = gameState?.character;
    if (char && char.puntos_pendientes > 0) {
        showLevelUpModal();
    }
}

function showLevelUpModal() {
    const char = gameState?.character;
    if (!char) return;

    document.getElementById("levelup-points").textContent = char.puntos_pendientes;
    
    const container = document.getElementById("levelup-attrs");
    container.innerHTML = "";
    
    Object.entries(char.atributos).forEach(([key, attr]) => {
        const row = document.createElement("div");
        row.className = "levelup-attr-row";
        row.innerHTML = `
            <span class="attr-name">${attr.nombre}</span>
            <div class="attr-controls">
                <span class="attr-value" id="lu-attr-${key}">${attr.valor}</span>
                <button onclick="distributePoint('${key}')" id="lu-btn-${key}">+</button>
            </div>
        `;
        container.appendChild(row);
    });
    
    document.getElementById("levelup-modal").classList.remove("hidden");
}

async function distributePoint(attr) {
    const data = await api("/distribuir_punto", { method: "POST", body: { atributo: attr } });
    if (data.error) {
        alert(data.error);
        return;
    }
    if (data.state) {
        gameState = data.state;
        updateCharacterPanel(data.state.character);
        
        const char = data.state.character;
        document.getElementById("levelup-points").textContent = char.puntos_pendientes;
        document.getElementById(`lu-attr-${attr}`).textContent = char.atributos[attr].valor;
        
        if (char.puntos_pendientes <= 0) {
            closeLevelUp();
            addNarrative(data.mensaje, "success");
        }
    }
}

function closeLevelUp() {
    document.getElementById("levelup-modal").classList.add("hidden");
}

// ═══ Init ═══

document.addEventListener("DOMContentLoaded", () => {
    // Verificar si hay partida activa
    api("/state").then(data => {
        if (data.character) {
            gameState = data;
            showScreen("game");
        }
    });
});
