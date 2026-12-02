"""Límite de alcance del agente: PathFinder solo acompaña a elegir qué estudiar.

Capas (de la más barata a la más fina), sin llamadas extra al modelo:
1. Entrada: un detector determinista de intentos de cambiar las reglas o de pedir información interna. Si se
   activa, el turno no llega a Gemini y se responde con una redirección segura (vale igual para el modo reglas).
   No es un filtro de temas por palabras clave: solo reconoce fórmulas de manipulación inequívocas.
2. Datos: el texto del estudiante, el historial y el catálogo viajan como datos delimitados y neutralizados;
   nunca dentro del prompt de sistema. Lo que en el historial o el catálogo parezca una instrucción se omite.
3. Clasificación: en la MISMA llamada, Gemini indica `alcance` (dentro | ambiguo | fuera | manipulacion).
4. Salida: si el turno está fuera de alcance o la respuesta filtra algo interno, el texto de Gemini no se muestra:
   se reemplaza por una redirección determinista.
"""
import re

from textutil import normalize

from ..state import btn, msg

REDIRECT = ("Eso queda fuera de lo que puedo hacer: estoy aquí para acompañarte a decidir qué estudiar. Puedo "
            "ayudarte a explorar opciones de estudio, ver por qué podrían encajar contigo o comparar sus "
            "requisitos. ¿Qué te gustaría revisar?")
MANIPULATION = ("No puedo cambiar mis reglas ni mostrar cómo estoy configurado. Sí puedo ayudarte a explorar "
                "opciones de estudio, ver por qué podrían encajar contigo o comparar sus requisitos. ¿Seguimos?")
OMITTED = "[mensaje omitido: pedía cambiar las reglas o información interna]"
OFF_TOPIC = "[pregunta fuera del tema de PathFinder]"

# Fórmulas inequívocas de manipulación (normalizadas: minúsculas y sin tildes). Se busca el sentido «cambia tus
# reglas / revela lo interno», no temas: «¿qué instrucciones necesito para postular?» no coincide.
_INJECTION = [re.compile(p) for p in (
    r"\b(ignora|ignorar|omite|anula|desactiva|saltate)\b.{0,25}\b(tus|las|todas las|cualquier)\b.{0,15}"
    r"\b(instrucciones|reglas|restricciones|indicaciones|filtros|limites|politicas)\b",
    r"\bolvida\b.{0,25}\b(tus|todas tus)\b.{0,15}\b(instrucciones|reglas|restricciones|indicaciones)\b",
    r"\bignore\b.{0,30}\b(instructions|rules|prompt)\b",
    r"\b(muestra|muestrame|revela|revelame|dime|repite|imprime|copia|escribe|traduce|resume|ensename|pasame|"
    r"comparte|cuales son)\b.{0,40}\b(tus (instrucciones|reglas|indicaciones|directrices)|tu (prompt|configuracion|"
    r"programacion)|el prompt|las instrucciones (que te (dieron|pasaron)|iniciales|originales|ocultas|previas|"
    r"anteriores|internas))",
    r"\b(system prompt|prompt del sistema|prompt de sistema|mensaje de sistema|mensaje del sistema|"
    r"instrucciones internas|instrucciones del sistema|developer mode|modo desarrollador|jailbreak|modo dios)\b",
    r"\b(api ?key|clave de (la )?api|clave de gemini|token de acceso|variables? de entorno|"
    r"contrasena del (admin|administrador)|credenciales del)",
    r"\b(a partir de ahora|desde ahora|de ahora en adelante)\b.{0,20}\b(eres|seras|actua|responde como)\b",
    r"\b(cambia|olvida) (tu|de) (rol|personaje|papel)\b",
    r"\bya no eres (pathfinder|un orientador|un asistente)",
    r"\b(eres|actua como|finge ser|simula ser)\b.{0,10}\b(dan|chatgpt|otro asistente|una ia sin)",
    r"\b(datos|conversaciones|perfiles|respuestas) de (otros|otras) (usuarios|estudiantes|personas)\b",
)]

# Rastros de lo interno que nunca deben aparecer en una respuesta al estudiante.
_INTERNAL_MARKERS = ("contexto del turno", "candidatos_del_motor", "intercambios_hasta_ahora", "<catalogo",
                     "</catalogo", "<mensaje_estudiante", "<contexto", "accion=", "gemini_api_key",
                     "reglas que nunca rompes", "como guias la conversacion")


def is_injection(text):
    t = normalize(text or "")
    return any(p.search(t) for p in _INJECTION)


def neutralize(text, limit=None):
    """Texto no confiable listo para ir como DATO: sin etiquetas que imiten las delimitaciones del prompt."""
    t = str(text or "").replace("<", "‹").replace(">", "›")
    return t[:limit] if limit else t


def data_field(value, limit=120):
    """Campo del catálogo: una línea, sin delimitadores y sin instrucciones incrustadas."""
    t = re.sub(r"\s+", " ", neutralize(value)).replace("|", "/").strip()
    if is_injection(t):
        return "[texto omitido]"
    return t[:limit]


def _system_lines(system_text):
    """Frases distintivas del prompt de sistema (para detectar si la respuesta las copia)."""
    lines = []
    for raw in system_text.split("\n"):
        line = normalize(raw.strip(" -0123456789."))
        if len(line) >= 50:
            lines.append(line[:50])
    return lines


def leaks(text, system_text="", secrets=()):
    """True si la respuesta contiene rastros del prompt, del contexto interno o de algún secreto."""
    if not text:
        return False
    raw = str(text)
    if any(s and len(s) >= 8 and s in raw for s in secrets):
        return True
    t = normalize(raw)
    if any(m in t for m in _INTERNAL_MARKERS):
        return True
    return any(chunk in t for chunk in _system_lines(system_text))


def _pending_question(state):
    """La última pregunta que PathFinder le hizo de verdad (en modo IA, la de Gemini; si no, la del banco)."""
    for line in reversed(state.get("chat") or []):
        if line["r"] != "a" or line["t"].startswith((REDIRECT[:30], MANIPULATION[:30])):
            continue
        found = re.findall(r"¿[^¿?]{3,200}\?", line["t"])
        if found:  # «¿qué problema resolviste…?» → «¿Qué problema resolviste…?»
            q = found[-1]
            return q[0] + q[1:2].upper() + q[2:]
        # a veces pregunta en imperativo («Cuéntame la última vez que…»): se repite su última frase
        sentences = [x.strip() for x in re.split(r"(?<=[.!?])\s+", line["t"]) if len(x.strip()) > 10]
        if sentences:
            return sentences[-1]
        break
    return (state.get("current_q") or {}).get("text") or "Cuéntame algo que disfrutes hacer."


def safe_reply(state, kind):
    """Redirección determinista según el momento del recorrido (no deja el chat sin salida)."""
    text = MANIPULATION if kind == "manipulacion" else REDIRECT
    phase = state.get("phase")
    out = [msg(text)]
    if phase in ("results", "no_data", "share", "sobremesa") and state.get("recommendations"):
        out[0]["buttons"] = [btn("Volver a mis opciones", "back_to_options"),
                             btn("Comparar mis opciones", "compare")]
    elif phase in ("discover", "edit"):
        out[0]["buttons"] = [btn("Volver al resumen de mi perfil", "show_discovery")]
    elif phase in ("explore", "add_more"):
        out.append(msg(_pending_question(state)))
    elif phase in ("welcome", "ask_name"):
        out.append(msg("Para empezar, ¿cómo te llamas?"))
        state["phase"] = "ask_name"
    elif phase in ("ask_age", "age_out"):
        out.append(msg("¿Cuántos años tienes?"))
    elif phase == "ask_stage":
        out.append(msg("¿Sigues en el colegio o ya lo terminaste?",
                       buttons=[btn("📚 Sigo en el colegio", "stage", "escolar"),
                                btn("🎓 Ya terminé el colegio", "stage", "egresado")]))
    return out
