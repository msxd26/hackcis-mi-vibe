"""Reconocer el nombre del estudiante sin adivinar (100 % local: el nombre nunca va a Gemini).

Antes se quitaba un prefijo fijo y se tomaba la PRIMERA palabra de lo que quedaba: «Soy de Arequipa» guardaba
«De», «Hola tengo una duda» guardaba «Hola», «Buenas, me llamo Rodrigo» guardaba «Buenas» y «Mi nombre es Rodrigo
Quispe» se truncaba a «Rodrigo». Ahora solo se acepta un nombre cuando hay una señal clara:
- una fórmula de presentación («me llamo…», «mi nombre es…», «soy…», «llámame…»), o
- una respuesta corta que solo contiene palabras con forma de nombre (cuando se le preguntó el nombre).
Si no hay señal clara, se devuelve None y quien llama pregunta de nuevo con amabilidad.
"""
import re

from textutil import normalize

MAX_WORDS, MAX_LEN = 4, 40
_WORD = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?:['’-][A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)*$")
# partículas que pueden ir DENTRO de un nombre compuesto («María de los Ángeles»), nunca al inicio ni al final
PARTICLES = {"de", "del", "la", "las", "los"}
GREETINGS = re.compile(
    r"^\s*(?:(?:hola+|holi+|holis|hey|ola|buenas(?:\s+(?:tardes|noches))?|buenos\s+d[ií]as|buen\s+d[ií]a|"
    r"qu[eé]\s+tal|saludos)[\s,!.¡;:]*)+", re.IGNORECASE)
# fórmulas de presentación; «soy» es la más ambigua («soy de Arequipa», «soy creativo») y se valida aparte
INTRO = re.compile(
    r"^(?:(?:me\s+llamo|mi\s+nombre\s+es|ll[aá]mame|puedes\s+llamarme|me\s+puedes\s+llamar|me\s+dicen|"
    r"dime|soy)\s+)(?P<rest>.+)$", re.IGNORECASE)
EXPLICIT_CHANGE = re.compile(
    r"^(?:(?:en\s+realidad|perd[oó]n|no,?)[\s,]+)?(?:me\s+llamo|mi\s+nombre\s+es|ll[aá]mame|prefiero\s+que\s+me\s+"
    r"(?:digas|llames))\s+(?P<rest>.+)$", re.IGNORECASE)
# palabras frecuentes que no son nombres: si aparecen, la frase no es una presentación clara
NOT_NAMES = {normalize(w) for w in """
    hola holi buenas buenos dias tardes noches hey gracias ok okay vale si no ya bueno bien mal
    tengo tiene tienes quiero quisiera puedo puedes necesito estoy esta estas soy eres es era fui voy
    una uno un unos unas el ella ellos yo tu usted mi mis su sus me te se le lo que como donde cuando
    porque por para pero con sin sobre duda dudas pregunta preguntas ayuda info informacion consulta
    estudiante alumno alumna colegio escuela universidad carrera carreras muy mas menos algo nada nadie
    alguien todo todos aqui alli nuevo nueva chico chica joven persona humano usuario nombre llamo
    a e o u y ni ah eh oh mmm hmm jaja jeje sip nop claro listo dale perfecto empezar comenzar
    anos edad grado secundaria quinto cuarto tercero
    creativo creativa curioso curiosa timido timida nuevo nueva peruano peruana bueno buena malo mala feliz
    hombre mujer nino nina adolescente egresado egresada
""".split()}
# con «soy», una palabra en minúscula con terminación de adjetivo («soy creativo», «soy responsable») no es un
# nombre claro: se pregunta en vez de adivinar
ADJECTIVE_END = re.compile(r"(oso|osa|ivo|iva|ble|ista|ante|ente|ado|ada|ido|ida|ico|ica)$")
DOUBT = re.compile(r"\?|duda|pregunta|consulta|ayuda|no entiendo", re.IGNORECASE)


def _clean(text):
    text = re.sub(r"\s+", " ", (text or "").strip())
    return GREETINGS.sub("", text).strip(" ,.;:!¡?¿")


def _format_word(w):
    if w.lower() in PARTICLES:
        return w.lower()
    if w.islower() or w.isupper():  # «rodrigo», «RODRIGO» → «Rodrigo»; «McKenzie» se respeta
        return re.sub(r"(^|['’-])([a-záéíóúüñ])", lambda m: m.group(1) + m.group(2).upper(), w.lower())
    return w


def _name_from_words(words):
    """Nombre válido a partir de palabras, o None. Corta en el primer conector o signo («Rodrigo, tengo 16»)."""
    out = []
    for raw in words:
        w = raw.strip(" .!¡?¿;:\"“”")
        end = raw.rstrip().endswith((",", ".", ";", "!", "?"))
        w = w.rstrip(",")
        if not w:
            break
        if not _WORD.match(w):
            return None if not out else out
        if normalize(w) in NOT_NAMES and w.lower() not in PARTICLES:
            break
        out.append(w)
        if end or len(out) >= MAX_WORDS:
            break
    return out or None


def _valid(words):
    if not words:
        return None
    while words and words[-1].lower() in PARTICLES:
        words = words[:-1]
    if not words or words[0].lower() in PARTICLES:
        return None
    if any(len(w.replace("-", "").replace("'", "")) < 2 for w in words if w.lower() not in PARTICLES):
        return None
    name = " ".join(_format_word(w) for w in words)
    return name if 2 <= len(name) <= MAX_LEN else None


def parse_name(text, allow_bare=True):
    """Devuelve el nombre si la frase lo dice con claridad; si no, None (no se adivina).

    `allow_bare`: aceptar una respuesta suelta («Rodrigo», «Ana María») cuando se acaba de preguntar el nombre.
    """
    t = _clean(text)
    if not t:
        return None
    m = INTRO.match(t)
    if m:
        words = m.group("rest").split()
        first = words[0].strip(",.")
        # «soy de Arequipa», «soy muy curioso», «soy estudiante»: no es una presentación
        if normalize(first) in NOT_NAMES or first.lower() in PARTICLES:
            return None
        if t.lower().startswith("soy") and first.islower() and ADJECTIVE_END.search(normalize(first)):
            return None
        return _valid(_name_from_words(words))
    if not allow_bare:
        return None
    # «Rodrigo, tengo 16»: la primera parte es una respuesta clara al «¿cómo te llamas?»
    head = t.split(",", 1)[0]
    if head != t:
        return parse_name(head, allow_bare=True)
    words = t.split()
    if len(words) > MAX_WORDS or any(normalize(w.strip(",.")) in NOT_NAMES and w.lower() not in PARTICLES
                                     for w in words):
        return None
    got = _name_from_words(words)
    return _valid(got) if got and len(got) == len(words) else None


def explicit_name_change(text):
    """«Me llamo Rodrigo», «Mejor llámame Ro», «Mi nombre es…» en medio de la conversación (petición explícita)."""
    t = _clean(text)
    t = re.sub(r"^mejor\s+", "", t, flags=re.IGNORECASE)
    m = EXPLICIT_CHANGE.match(t)
    if not m:
        return None
    words = m.group("rest").split()
    # «me llamo la atención…» no es un nombre; tampoco si sigue una frase larga
    if normalize(words[0].strip(",.")) in NOT_NAMES or words[0].lower() in PARTICLES:
        return None
    got = _name_from_words(words)
    if not got or len(words) > len(got) + 1:
        return None
    return _valid(got)


def asks_something(text):
    return bool(DOUBT.search(text or ""))


def looks_like_name(word):
    """Una palabra que podría ser un nombre (no una palabra frecuente ni una partícula)."""
    return bool(_WORD.match(word)) and word.lower() not in PARTICLES and normalize(word) not in NOT_NAMES


def scrub_parts(name):
    """Partes del nombre que deben ocultarse antes de enviar texto a Gemini («Rodrigo Quispe» → ambas)."""
    return [p for p in (name or "").split() if p.lower() not in PARTICLES and len(p) >= 2]
