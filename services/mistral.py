"""Integración con la API de Mistral para narración y diálogos.

- Mistral genera narración, diálogos y propuestas de reacción.
- Python VALIDA los cambios antes de aplicarlos.
- Cada NPC distingue lo que sabe de lo que desconoce.
- Solo se envían los recuerdos pertinentes que el NPC todavía conserva.
- La clave de API se lee de clave.txt (fuera de archivos compartidos).
"""

import json
import os
from typing import Optional
from config import get_mistral_api_key, MISTRAL_API_URL, MISTRAL_MODEL


class MistralService:
    """Servicio de narración con la API de Mistral."""

    def __init__(self):
        self.api_key = get_mistral_api_key()
        self.disponible = self.api_key is not None
        self.historial_conversacion: list = []

    def _llamar_api(self, messages: list, temperature: float = 0.7) -> Optional[str]:
        """Llama a la API de Mistral."""
        if not self.disponible:
            return None

        try:
            import requests
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": MISTRAL_MODEL,
                "messages": messages,
                "temperature": temperature,
            }
            response = requests.post(
                MISTRAL_API_URL, headers=headers, json=payload, timeout=30
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"[Mistral API error: {e}]")
            return None

    def narrar_resultado(self, accion: str, resultado: dict,
                         contexto: dict) -> str:
        """Narra el resultado de una acción.

        Python ya calculó y guardó el resultado. Mistral solo lo narra
        RESPETANDO el resultado (no lo cambia).
        """
        if not self.disponible:
            return self._narracion_local(accion, resultado)

        system_prompt = """Eres el narrador de Valdeluz, un RPG de fantasía medieval con magia.
Narra los resultados de las acciones de forma inmersiva pero CONCISA (2-4 frases).
RESPETA exactamente el resultado que te da Python. No cambies si hubo éxito o fallo.
No decidas acciones por el jugador. Solo narra lo que terjadi."""

        user_prompt = f"""Acción: {accion}
Resultado mecánico: {json.dumps(resultado, ensure_ascii=False)}
Contexto: {json.dumps(contexto, ensure_ascii=False)}

Narra el resultado:"""

        respuesta = self._llamar_api([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ])
        return respuesta or self._narracion_local(accion, resultado)

    def generar_dialogo_npc(self, npc: dict, memoria_relevante: list,
                            mensaje_jugador: str, contexto: dict) -> dict:
        """Genera el diálogo de un NPC.

        Solo se envían los recuerdos que el NPC todavía conserva.
        El NPC distingue lo que sabe de lo que desconoce.
        Retorna un dict con: dialogo, expresion, pose, mirada.
        """
        if not self.disponible:
            return self._dialogo_local(npc, mensaje_jugador)

        recuerdos_txt = "\n".join(
            f"- {r['descripcion']}" for r in memoria_relevante
        ) or "(No recuerda nada relevante)"

        system_prompt = f"""Eres {npc['nombre']}, {npc['descripcion']}
Personalidad: {json.dumps(npc.get('personalidad', {}), ensure_ascii=False)}
Valores: {json.dumps(npc.get('valores_morales', {}), ensure_ascii=False)}

Lo que RECUERDAS (solo esto sabes, lo demás lo desconoces):
{recuerdos_txt}

Responde EN PERSONAJE. Se fiel a tu personalidad y a lo que recuerdas.
Si no recuerdas algo, no lo sepas. Puedes ser evasivo.

Responde en formato JSON:
{{"dialogo": "tu respuesta", "expresion": "neutral/feliz/preocupada/enojada/sorprendida",
  "pose": "relajada/inclinada_hacia_delante/brazos_cruzados",
  "mirada": "directa/esquiva/al_suelo/al_horizonte"}}"""

        user_prompt = f"El jugador te dice: \"{mensaje_jugador}\""

        respuesta = self._llamar_api([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ], temperature=0.8)

        if respuesta:
            try:
                # Intentar parsear el JSON de la respuesta
                respuesta = respuesta.strip()
                if respuesta.startswith("```"):
                    respuesta = respuesta.split("```")[1]
                    if respuesta.startswith("json"):
                        respuesta = respuesta[4:]
                return json.loads(respuesta)
            except (json.JSONDecodeError, IndexError):
                return {"dialogo": respuesta, "expresion": "neutral",
                        "pose": "relajada", "mirada": "directa"}

        return self._dialogo_local(npc, mensaje_jugador)

    def interpretar_accion_libre(self, texto_jugador: str,
                                 contexto: dict) -> dict:
        """Interpreta una acción escrita libremente por el jugador.

        Mistral interpreta la idea, Python valida si es posible.
        """
        if not self.disponible:
            return {"accion": texto_jugador, "tipo": "libre"}

        system_prompt = """Interpreta la acción del jugador en este RPG de fantasía.
Devuelve un JSON con:
{"accion": "descripción clara de la acción",
 "tipo": "explorar/conversar/atacar/usar_magia/comprar/otro",
 "objetivo": "a qué o quién va dirigida (o null)",
 "requiere_tirada": true/false,
 "atributo": "FUE/DES/CON/INT/SAB/CAR (si requiere tirada)",
 "dificultad_sugerida": número del 5 al 25}"""

        respuesta = self._llamar_api([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Acción: \"{texto_jugador}\"\nContexto: {json.dumps(contexto, ensure_ascii=False)}"},
        ], temperature=0.3)

        if respuesta:
            try:
                respuesta = respuesta.strip()
                if respuesta.startswith("```"):
                    respuesta = respuesta.split("```")[1]
                    if respuesta.startswith("json"):
                        respuesta = respuesta[4:]
                return json.loads(respuesta)
            except (json.JSONDecodeError, IndexError):
                pass

        return {"accion": texto_jugador, "tipo": "otro", "requiere_tirada": False}

    def _narracion_local(self, accion: str, resultado: dict) -> str:
        """Narración de fallback sin API."""
        exito = resultado.get("exito", True)
        if exito:
            return f"{accion}. Todo sale como esperabas."
        return f"{accion}. Las cosas no salen bien..."

    def _dialogo_local(self, npc: dict, mensaje_jugador: str) -> dict:
        """Diálogo de fallback sin API. Varía según personalidad del NPC y contenido."""
        import random
        rng = random.Random(hash(npc.get("id", "") + mensaje_jugador) % (2**32))

        nombre = npc.get("nombre", "Alguien")
        personalidad = npc.get("personalidad", {})
        mensaje_lower = mensaje_jugador.lower()

        sociable = personalidad.get("sociable", 0.5)
        reservada = personalidad.get("reservada", 0.5)
        inteligente = personalidad.get("inteligente", 0.5)
        chismosa = personalidad.get("chismosa", 0.0)
        orgulloso = personalidad.get("orgulloso", 0.0)

        # Detectar tipo de mensaje
        es_saludo = any(p in mensaje_lower for p in ["hola", "buenas", "saludos", "hey"])
        es_pregunta = "?" in mensaje_jugador or any(p in mensaje_lower for p in ["qué", "como", "donde", "cuando", "por", "cuál"])
        es_despedida = any(p in mensaje_lower for p in ["adiós", "chau", "nos vemos", "me voy"])
        menciona_magia = any(p in mensaje_lower for p in ["magia", "hechizo", "portal", "academia"])
        menciona_comida = any(p in mensaje_lower for p in ["comer", "pan", "comida", "hambre", "posada"])
        menciona_ayuda = any(p in mensaje_lower for p in ["ayuda", "ayudame", "necesito"])

        # Respuestas según contexto y personalidad
        if es_saludo:
            if sociable > 0.7:
                opciones = [
                    f"¡Hola! ¿En qué puedo ayudarte?",
                    f"¡Buenas! Me alegra verte. ¿Cómo va todo?",
                    f"¡Oh, hola! Justamente te estaba esperando.",
                ]
                expresion = "feliz"
            elif reservada > 0.7:
                opciones = [
                    f"Hola. ¿Qué necesitas?",
                    f"Saludos. Habla, te escucho.",
                    f"Hola. No tenemos mucho tiempo.",
                ]
                expresion = "neutral"
            else:
                opciones = [
                    f"Hola, {nombre} asiente con la cabeza.",
                    f"Buenas. ¿Algo en particular?",
                    f"Hola. ¿En qué andas?",
                ]
                expresion = "neutral"
            pose = "relajada"
            mirada = "directa"

        elif es_despedida:
            if sociable > 0.7:
                opciones = [
                    f"¡Cuídate! Nos vemos pronto.",
                    f"¡Hasta luego! No tardes en volver.",
                    f"¡Adiós! Ten cuidado por ahí.",
                ]
                expresion = "feliz"
            else:
                opciones = [
                    f"Adiós.",
                    f"Nos vemos.",
                    f"Que te vaya bien.",
                ]
                expresion = "neutral"
            pose = "relajada"
            mirada = "directa"

        elif menciona_ayuda:
            if sociable > 0.6:
                opciones = [
                    f"¿Ayuda? Dime qué necesitas y veo qué puedo hacer.",
                    f"Claro, cuenta conmigo. ¿Qué pasa?",
                    f"Por supuesto. ¿En qué te puedo ser útil?",
                ]
                expresion = "preocupada"
            else:
                opciones = [
                    f"¿Ayuda con qué exactamente?",
                    f"Depende de qué necesites...",
                    f"No prometo nada, pero escucha.",
                ]
                expresion = "neutral"
            pose = "inclinada_hacia_delante"
            mirada = "directa"

        elif menciona_magia:
            if inteligente > 0.7:
                opciones = [
                    f"La magia es un arte delicado. ¿Qué quieres saber?",
                    f"Interestante tema. Los portales son especialmente peligrosos...",
                    f"¿Magia? Hay mucho que no entiendes todavía.",
                ]
                expresion = "neutral"
            elif reservada > 0.7:
                opciones = [
                    f"No me gusta hablar de eso.",
                    f"Cambiemos de tema, por favor.",
                    f"Eso... es complicado.",
                ]
                expresion = "preocupada"
                mirada = "esquiva"
            else:
                opciones = [
                    f"¿Magia? No sé mucho de eso.",
                    f"Mi abuela decía que la magia tiene precio.",
                    f"Mejor no metafors en eso.",
                ]
                expresion = "neutral"
            pose = "brazos_cruzados" if reservada > 0.7 else "relajada"
            mirada = "esquiva" if reservada > 0.7 else "directa"

        elif menciona_comida:
            if chismosa > 0.5 or sociable > 0.7:
                opciones = [
                    f"¡La posada del Ciervo tiene el mejor guiso de la ciudad!",
                    f"¿Hambre? Ven, te invito a algo.",
                    f"El pan de esta mañana estaba especialmente bueno.",
                ]
                expresion = "feliz"
            else:
                opciones = [
                    f"Hay una posada cerca de aquí­.",
                    f"No es hora de comer todavía.",
                    f"¿Comida? Supongo que encontrarás algo.",
                ]
                expresion = "neutral"
            pose = "relajada"
            mirada = "directa"

        elif es_pregunta:
            if inteligente > 0.7:
                opciones = [
                    f"Es una buena pregunta. Déjame pensar...",
                    f"Creo que la respuesta está en los archivos de la biblioteca.",
                    f"Hmm. Hay varias formas de verlo.",
                ]
                expresion = "neutral"
                pose = "inclinada_hacia_delante"
            elif chismosa > 0.5:
                opciones = [
                    f"¿Yo? ¡Yo sé un montón de cosas! Te cuento...",
                    f"Eso me lo pregunta mucha gente. Mira...",
                    f"¡Ay, esa historia es larga! Siéntate.",
                ]
                expresion = "feliz"
                pose = "inclinada_hacia_delante"
            else:
                opciones = [
                    f"No estoy seguro/a. ¿Por qué preguntas?",
                    f"Mmm. No sabría decirte.",
                    f"Esa es una pregunta difícil.",
                ]
                expresion = "neutral"
                pose = "relajada"
            mirada = "directa"

        else:
            # Respuesta genérica variada según personalidad
            if sociable > 0.7:
                opciones = [
                    f"¿En serio? Cuéntame más.",
                    f"Interesante. ¿Y qué pasó después?",
                    f"Te escucho. Continúa.",
                    f"¡No me digas! ¿De verdad?",
                ]
                expresion = "feliz"
            elif reservada > 0.7:
                opciones = [
                    f"Ya veo.",
                    f"Mmm.",
                    f"Entiendo.",
                    f"...",
                ]
                expresion = "neutral"
                mirada = "esquiva"
            elif orgulloso > 0.7:
                opciones = [
                    f"Hmph. Ya lo sabía.",
                    f"No me impresiona.",
                    f"Eso es obvio.",
                ]
                expresion = "neutral"
                pose = "brazos_cruzados"
            else:
                opciones = [
                    f"¿Ah, sí? Interesante.",
                    f"No lo había pensado así.",
                    f"Veo, veo...",
                    f"¿Y tú qué opinas?",
                ]
                expresion = "neutral"
            pose = pose if "pose" in dir() else "relajada"
            mirada = mirada if "mirada" in dir() else "directa"

        dialogo = rng.choice(opciones)

        return {
            "dialogo": dialogo,
            "expresion": expresion,
            "pose": pose,
            "mirada": mirada,
        }
