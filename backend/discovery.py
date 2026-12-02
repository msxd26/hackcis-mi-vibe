"""Capa de descubrimiento de PathFinder: convierte historias en autoconocimiento.

Todo aquí es determinista y explicable (cada hallazgo cita la frase del estudiante que lo sostiene).
La IA, si está activa, solo agrega señales validadas contra estas listas y redacta; nunca decide.

- Señales nuevas: motivaciones (valores), forma de aprender e influencias (tu voz / familia / entorno).
- «Así te veo» (discoveries) y «Momentos que me ayudaron a entenderte» (moments).
- De quién es la voz (influences), la descripción general del área (career_life), Reality Check y Career GPS.
"""
import re

from taxonomy import area_label, areas_for_career
from textutil import contains_any, normalize

# ---------------------------------------------------------------- señales nuevas

VALUES = {
    "creatividad": ["crear", "creativ", "inventar", "expresar", "mis propias ideas", "algo nuevo", "original"],
    "autonomía": ["libertad", "libre", "independiente", "mi propio", "mi propia", "ser mi jefe", "sin jefe",
                  "a mi manera", "mis horarios", "decidir yo"],
    "aprendizaje": ["aprender", "seguir estudiando", "descubrir", "entender como", "curios", "nuevo cada dia"],
    "estabilidad económica": ["estabilidad", "estable", "ganar bien", "buen sueldo", "dinero", "plata",
                              "seguridad", "no pasar necesidades", "mantener a mi familia", "trabajo seguro"],
    "ayudar a otros": ["ayudar", "servir", "a los demas", "a otras personas", "mi comunidad", "cambiar algo",
                       "hacer el bien", "impacto"],
    "reconocimiento": ["reconoc", "que me vean", "famos", "orgullos", "destacar", "que la gente recuerde"],
}

LEARNING = {
    "haciendo": ["haciendo", "practica", "practicando", "probando", "pruebo", "con las manos", "armando",
                 "intentando", "experimentando", "me pongo a hacer", "lo hago"],
    "investigando": ["leyendo", "leo", "busco", "investigo", "tutorial", "videos de como", "miro videos",
                     "pregunto", "escuchando", "en internet"],
}

INFLUENCE = {
    "tu_voz": ["me gusta", "me encanta", "disfruto", "quiero", "prefiero", "me emociona", "me apasiona",
               "yo pienso", "yo creo", "siento que", "me siento", "me divierte", "suelo", "me interesa"],
    "familia": ["mi familia", "mis papas", "mis padres", "mi mama", "mi papa", "mi abuel", "mis tios", "mi tio",
                "mi tia", "en mi casa", "en casa", "mi hermano", "mi hermana", "mi apoderado"],
    "entorno": ["mis amigos", "mis amigas", "mi amigo", "mi amiga", "todos ya", "todos dicen", "la gente dice",
                "dicen que", "mi profesor", "mi profesora", "mi tutor", "mis companeros", "se espera", "otros piensan",
                "lo que esta de moda"],
}

_NV = {k: [normalize(w) for w in v] for k, v in VALUES.items()}
_NL = {k: [normalize(w) for w in v] for k, v in LEARNING.items()}
_NI = {k: [normalize(w) for w in v] for k, v in INFLUENCE.items()}


def _t(text):
    return " " + normalize(text) + " "


def detect_values(text):
    t = _t(text)
    return [v for v, kws in _NV.items() if contains_any(t, kws)]


def detect_learning(text):
    t = _t(text)
    return [k for k, kws in _NL.items() if contains_any(t, kws)]


def influence_hits(text):
    t = _t(text)
    return {k: len(contains_any(t, kws)) for k, kws in _NI.items()}


# ---------------------------------------------------------------- «Esto descubrimos sobre ti»

STRENGTH_STATEMENTS = {
    "creatividad": "Te gusta crear cosas desde cero.",
    "comunicación": "Disfrutas comunicar ideas y que otros te entiendan.",
    "lógica": "Te gusta resolver problemas y entender cómo funcionan las cosas.",
    "empatía": "Las personas confían en ti cuando necesitan ayuda.",
    "liderazgo": "Sueles asumir responsabilidades cuando trabajas en grupo.",
    "organización": "Se te da bien organizar: pones orden donde otros ven caos.",
    "habilidad manual": "Disfrutas trabajar con tus manos y ver resultados concretos.",
    "curiosidad": "Cuando algo te interesa, no paras hasta entenderlo.",
    "trabajo en equipo": "Te sientes bien sumando esfuerzos con otros.",
    "comunicación visual": "Te expresas muy bien con imágenes, colores y formas.",
    "perseverancia": "No te rindes fácilmente cuando algo te cuesta.",
}
LEARNING_STATEMENTS = {
    "haciendo": "Aprendes mejor haciendo que leyendo.",
    "investigando": "Cuando algo te interesa, lo investigas por tu cuenta: buscas, lees o miras tutoriales.",
}
VALUE_STATEMENTS = {
    "creatividad": "Para ti es importante poder expresar tus propias ideas.",
    "autonomía": "Valoras tener libertad para decidir cómo hacer las cosas.",
    "aprendizaje": "Quieres seguir aprendiendo cosas nuevas toda la vida.",
    "estabilidad económica": "La estabilidad económica es importante para ti.",
    "ayudar a otros": "Te importa que lo que hagas ayude a otras personas.",
    "reconocimiento": "Te motiva que tu trabajo se vea y deje huella.",
}
CONCERN_STATEMENTS = {
    "miedo_error": "Te preocupa equivocarte al elegir (y es muy normal).",
    "presion_familiar": "La opinión de tu familia pesa mucho en esta decisión.",
    "economica": "El costo de estudiar es un tema importante en tu casa.",
    "duracion": "Te gustaría empezar a trabajar pronto.",
    "roi": "Te importa que lo que estudies tenga salida laboral.",
}
CONCERN_LABELS = {
    "miedo_error": "miedo a equivocarte", "presion_familiar": "presión familiar", "economica": "seguridad económica",
    "duracion": "terminar pronto", "roi": "empleabilidad", "region": "estudiar cerca de casa",
}


FIRST_PERSON = {
    # «tú» → «yo» para el reporte familiar (lo escribe el estudiante)
    "Te gusta": "Me gusta", "Disfrutas": "Disfruto", "Las personas confían en ti": "Las personas confían en mí",
    "Sueles asumir": "Suelo asumir", "Se te da bien": "Se me da bien", "no paras": "no paro",
    "Te sientes": "Me siento", "Te expresas": "Me expreso", "No te rindes": "No me rindo", "te cuesta": "me cuesta",
    "Aprendes": "Aprendo", "te interesa": "me interesa", "lo investigas": "lo investigo",
    "Para ti es importante": "Para mí es importante", "Valoras": "Valoro", "Quieres": "Quiero",
    "es importante para ti": "es importante para mí", "Te importa": "Me importa", "Te motiva": "Me motiva",
    "Te preocupa equivocarte": "Me preocupa equivocarme", "tu familia": "mi familia", "en tu casa": "en mi casa",
    "Te gustaría": "Me gustaría", "lo que estudies": "lo que estudie", "cuando hablas de ti": "cuando hablo de mí",
    "tus propias ideas": "mis propias ideas", "cuando trabajas": "cuando trabajo", "por tu cuenta": "por mi cuenta", "lo que hagas": "lo que haga", "tu trabajo": "mi trabajo",
}


def first_person(text):
    for a, b in FIRST_PERSON.items():
        text = text.replace(a, b)
    return text


def _short(text, n=70):
    text = (text or "").strip()
    return text if len(text) <= n else text[:n - 3].rstrip() + "…"


def _first_answer_with(answers, key, value):
    for ans in answers.values():
        if value in (ans.get(key) or []):
            return _short(ans.get("text"))
    return None


def discoveries(state, limit=6):
    """Afirmaciones sobre el estudiante, cada una con la frase que la sostiene. Sin carreras todavía."""
    answers = state["answers"]
    p = state["profile"]
    rejected = set(state.get("descartados") or [])
    out = []

    def add(did, tipo, texto, frase):
        if did not in rejected and texto not in (d["texto"] for d in out):
            out.append({"id": did, "tipo": tipo, "texto": texto, "yo": first_person(texto), "frase": frase})

    for s in p.get("fortalezas", []):
        if s in STRENGTH_STATEMENTS:
            add(f"f:{s}", "fortaleza", STRENGTH_STATEMENTS[s], _first_answer_with(answers, "fortalezas", s))
    for l in p.get("aprendizaje", []):
        add(f"a:{l}", "aprendizaje", LEARNING_STATEMENTS[l], _first_answer_with(answers, "aprendizaje", l))
    if p.get("areas"):
        labels = [area_label(a).lower() for a in p["areas"][:3]]
        add("i:areas", "interes", "Lo que más se repite cuando hablas de ti: " + _join(labels) + ".",
            _first_answer_with(answers, "areas", p["areas"][0]))
    for v in p.get("valores", []):
        if v == "creatividad" and "creatividad" in p.get("fortalezas", []):
            continue
        add(f"v:{v}", "valor", VALUE_STATEMENTS[v], _first_answer_with(answers, "valores", v))
    for c in p.get("preocupaciones", []):
        if c in CONCERN_STATEMENTS:
            add(f"p:{c}", "preocupacion", CONCERN_STATEMENTS[c], None)
    # las preocupaciones siempre se muestran (normalizan el miedo); el resto se recorta
    core = [d for d in out if d["tipo"] != "preocupacion"][:max(1, limit - 1)]
    worries = [d for d in out if d["tipo"] == "preocupacion"][:2]
    return (core + worries)[:limit + 1]


def _join(items):
    items = [str(i) for i in items if i]
    if not items:
        return ""
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " y " + items[-1]


# ---------------------------------------------------------------- «Momentos que nos ayudaron a entenderte»

def moment_title(ans):
    """«Cuando organizaste el campeonato escolar». Usa el título de la IA si lo hay; si no, sus palabras."""
    if ans.get("momento"):
        return ans["momento"]
    text = (ans.get("text") or "").strip().rstrip(".!")
    if normalize(text).startswith("cuando "):
        return _short(text[0].upper() + text[1:], 60)
    palabras = ans.get("palabras") or []
    if palabras:
        return f"Cuando hablaste de «{palabras[0]}»"
    return f"Cuando dijiste «{_short(text, 45)}»"


def moment_signals(ans):
    s = list(ans.get("fortalezas") or [])
    s += [area_label(a).lower() for a in ans.get("areas", [])]
    s += list(ans.get("valores") or [])
    return list(dict.fromkeys(s))[:4]


def moments(state, limit=3):
    items = []
    for ans in state["answers"].values():
        sig = moment_signals(ans)
        if ans.get("text") and len(sig) >= 2:
            # las historias concretas («cuando organicé…») revelan más que una lista de gustos
            story = bool(ans.get("momento")) or normalize(ans["text"]).startswith("cuando ")
            items.append({"titulo": moment_title(ans), "frase": _short(ans["text"], 90), "senales": sig, "_k": (story, len(sig))})
    items.sort(key=lambda m: m.pop("_k"), reverse=True)
    return items[:limit]


# ---------------------------------------------------------------- detector de influencias

def influences(state):
    """Cuánto de la conversación habla de ti, de tu familia o de tu entorno. Para reflexionar, no para juzgar."""
    totals = {"tu_voz": 0, "familia": 0, "entorno": 0}
    for ans in state["answers"].values():
        for k, v in influence_hits(ans.get("text") or "").items():
            totals[k] += v
    total = sum(totals.values())
    if total == 0:
        return None
    pct = {k: round(v * 100 / total) for k, v in totals.items()}
    pct["tu_voz"] += 100 - sum(pct.values())  # que sume 100
    p = state["profile"]
    aparece = [CONCERN_LABELS[c] for c in p.get("preocupaciones", []) if c in CONCERN_LABELS]
    valoras = list(p.get("valores") or [])
    if totals["familia"] > totals["tu_voz"]:
        lectura = ("En la conversación aparece más tu familia que tú. No está mal: solo pregúntate qué "
                   "elegirías si nadie más opinara.")
    elif totals["entorno"] > totals["tu_voz"]:
        lectura = "Lo que dicen otros aparece bastante. Vale la pena separar lo que tú quieres de lo que se espera de ti."
    else:
        lectura = "Tu propia voz es la que más aparece. Es una buena base para decidir."
    return {"reparto": pct, "valoras": valoras, "aparece": aparece, "lectura": lectura}


# ---------------------------------------------------------------- Reality Check (por área, contenido general)

REALITY = {
    "arte_diseno": (["Crear cosas que otros ven y usan", "Trabajar con tu propio estilo"],
                    ["Recibir correcciones constantes de clientes o docentes", "Armar un portafolio desde el inicio"],
                    ["¿Disfrutarías revisar muchas versiones de un mismo diseño?", "¿Te gusta recibir feedback constante?"]),
    "tecnologia": (["Construir herramientas que resuelven problemas reales", "Hay mucho material gratuito para aprender"],
                   ["Pasar muchas horas frente a la pantalla buscando errores", "La tecnología cambia y hay que actualizarse siempre"],
                   ["¿Te frustra o te reta que algo no funcione al primer intento?", "¿Te ves aprendiendo cosas nuevas cada año?"]),
    "comunicacion": (["Contar historias y conectar con mucha gente", "Trabajos variados y creativos"],
                     ["Plazos cortos y presión por resultados", "Mucha competencia: el portafolio pesa"],
                     ["¿Te gusta que otros opinen públicamente de tu trabajo?", "¿Disfrutas trabajar con fechas de entrega ajustadas?"]),
    "negocios": (["Ver crecer algo que organizaste", "Puedes trabajar en casi cualquier sector"],
                 ["Tomar decisiones con riesgo y presión por metas", "Mucho trabajo con números y reportes"],
                 ["¿Te sientes cómodo/a tomando decisiones que afectan a otros?", "¿Te gusta negociar y convencer?"]),
    "salud": (["Ayudar a personas de forma directa", "Profesiones con demanda en todo el país"],
              ["Turnos largos y situaciones emocionalmente difíciles", "Mucho estudio de ciencias, sobre todo al inicio"],
              ["¿Cómo te sientes frente a la sangre, el dolor o una emergencia?", "¿Estás dispuesto/a a estudiar biología y química a fondo?"]),
    "social": (["Tu trabajo cambia la vida de otras personas", "Mucho contacto humano"],
               ["Escuchar problemas difíciles todos los días", "Los cambios suelen ser lentos"],
               ["¿Puedes escuchar problemas ajenos sin llevártelos a casa?", "¿Tienes paciencia cuando los resultados tardan?"]),
    "ciencias": (["Entender por qué pasan las cosas", "Resolver problemas que otros no pueden"],
                 ["Mucha matemática y abstracción", "Avances lentos: hay que tolerar equivocarse"],
                 ["¿Te gusta quedarte con un problema difícil hasta resolverlo?", "¿Disfrutas los números aunque no tengan un uso inmediato?"]),
    "ingenieria": (["Ver funcionando algo que construiste o arreglaste", "Trabajo práctico y concreto"],
                   ["Trabajo de campo, a veces lejos de casa o en horarios duros", "Normas de seguridad estrictas y responsabilidad alta"],
                   ["¿Te ves trabajando en una obra, una planta o un taller?", "¿Te gusta seguir procedimientos con precisión?"]),
    "naturaleza": (["Trabajar al aire libre y cuidar el ambiente", "Impacto en tu comunidad y región"],
                   ["Trabajo de campo con clima y lugares difíciles", "A veces hay menos ofertas en la ciudad"],
                   ["¿Te ves trabajando fuera de la ciudad?", "¿Te gusta el trabajo físico al aire libre?"]),
    "gastronomia_turismo": (["Crear experiencias que la gente disfruta", "Puedes emprender tu propio negocio"],
                            ["Horarios de fines de semana y feriados", "Trabajo de pie y bajo presión en horas punta"],
                            ["¿Estarías bien trabajando cuando otros descansan?", "¿Disfrutas atender a personas aunque estén molestas?"]),
    "deporte": (["Convertir tu pasión en trabajo", "Promover la salud de otras personas"],
                ["Exigencia física y horarios variables", "Hay que complementar con conocimiento científico"],
                ["¿Te gusta enseñar o motivar a otros, no solo practicar?", "¿Te interesa cómo funciona el cuerpo humano?"]),
}
GENERIC_REALITY = (["Puedes construir una carrera con lo que te interesa"],
                   ["Todo camino tiene cursos que gustan menos"],
                   ["¿Te imaginas haciendo esto dentro de 5 años?", "¿Qué parte te emociona y cuál te da dudas?"])


def reality_check(c):
    area = next(iter(areas_for_career(c)), None)
    atractivo, desafiante, preguntas = REALITY.get(area, GENERIC_REALITY)
    atractivo, desafiante = list(atractivo), list(desafiante)
    # retos concretos tomados de los datos cargados
    dur = c.get("duracion_anios")
    if dur is not None and dur >= 5:
        desafiante.append(f"Son {_n(dur)} años de estudio antes de ejercer")
    elif dur is not None and dur <= 3:
        atractivo.append(f"En {_n(dur)} años ya puedes estar trabajando")
    if c.get("examen_admision") == "Sí":
        desafiante.append("Tiene examen de admisión: hay que prepararse")
    if c.get("opcion_publica") == "Sí" or c.get("pension_mensual_min_soles_ref") == 0:
        atractivo.append("Existe opción pública")
    return {"atractivo": atractivo[:3], "desafiante": desafiante[:3], "preguntas": list(preguntas)[:2],
            "nota": "Lo atractivo y lo desafiante son orientaciones generales del área, no datos de una institución."}


def _n(v):
    return int(v) if isinstance(v, float) and v.is_integer() else v


# ---------------------------------------------------------------- Cómo suele ser el trabajo en el área (contexto general)
# Orientación general del área (no de una institución). Si la carrera trae «dia_a_dia» en el CSV, manda ese dato.

VIDA = {
    "arte_diseno": ("Bocetas ideas, las pasas a la computadora y las ajustas con lo que pide el cliente o el profesor.",
                    "Que una marca, un producto o un mensaje se entienda y se recuerde.",
                    "Personas que se fijan en los detalles visuales y disfrutan crear algo desde cero."),
    "tecnologia": ("Escribes y pruebas código, buscas por qué algo falla y lo mejoras en equipo.",
                   "Que tareas lentas o complicadas se vuelvan fáciles con una herramienta digital.",
                   "Personas curiosas que no se rinden cuando algo no funciona al primer intento."),
    "comunicacion": ("Investigas, escribes, grabas o editas contenido con fechas de entrega cercanas.",
                     "Que la gente entienda lo que pasa y conecte con una historia.",
                     "Personas a las que les gusta contar historias y hablar con gente distinta."),
    "negocios": ("Organizas personas, números y planes; te reúnes, decides y revisas si se cumplen las metas.",
                 "Que una idea se convierta en algo que funciona y crece.",
                 "Personas que disfrutan organizar, convencer y tomar decisiones."),
    "salud": ("Atiendes a personas, sigues protocolos y trabajas en equipo con otros profesionales de salud.",
              "Que alguien se recupere, se cuide mejor o reciba atención a tiempo.",
              "Personas que quieren ayudar de forma directa y mantienen la calma bajo presión."),
    "social": ("Escuchas, acompañas y orientas a personas o grupos; planificas actividades y das seguimiento.",
               "Que una persona, familia o comunidad esté mejor que antes.",
               "Personas pacientes, que saben escuchar y se interesan por los demás."),
    "ciencias": ("Planteas preguntas, mides, calculas y pruebas hasta entender por qué pasa algo.",
                 "Problemas que nadie ha resuelto todavía, con datos y experimentos.",
                 "Personas que disfrutan quedarse con un problema difícil hasta resolverlo."),
    "ingenieria": ("Diseñas, calculas y supervisas cómo se construye, instala o repara algo real.",
                   "Que una obra, una máquina o un proceso funcione de forma segura.",
                   "Personas prácticas a las que les gusta ver funcionando lo que hicieron."),
    "naturaleza": ("Trabajas en campo y en laboratorio: tomas muestras, cuidas cultivos, animales o ecosistemas.",
                   "Producir alimentos y cuidar el ambiente de tu región.",
                   "Personas que se sienten bien al aire libre y les importa la naturaleza."),
    "gastronomia_turismo": ("Preparas, atiendes y organizas experiencias para otras personas, muchas veces en equipo.",
                            "Que la gente disfrute, se sienta bien recibida y quiera volver.",
                            "Personas creativas y sociables a las que les gusta atender a otros."),
    "deporte": ("Entrenas, enseñas y planificas rutinas para que otras personas mejoren su salud o su rendimiento.",
                "Que más personas se muevan, se cuiden y alcancen sus metas físicas.",
                "Personas activas que disfrutan motivar a otros, no solo practicar."),
}


def career_life(c):
    """Qué se hace, cómo luce el día a día, qué problemas resuelve y quiénes lo disfrutan. Sin inventar instituciones."""
    area = next(iter(areas_for_career(c)), None)
    dia, problemas, personas = VIDA.get(area, (None, None, None))
    dia = (c.get("dia_a_dia") or "").strip() or dia
    trabajos = (c.get("salidas_laborales") or [])[:3]
    if not (dia or trabajos):
        return None
    return {"dia": dia, "problemas": problemas, "personas": personas, "trabajos": trabajos}


# ---------------------------------------------------------------- Career GPS (solo con carreras cargadas)

TIPO_LUGAR = {"Carrera universitaria": "Universidad", "Programa técnico": "Instituto"}


def _words(items):
    return {w for x in items or [] for w in re.findall(r"[a-z]{5,}", normalize(x))}


def career_gps(c, carreras):
    """Varias rutas hacia la misma meta (la primera salida laboral). Nunca inventa programas ni instituciones."""
    salidas = c.get("salidas_laborales") or []
    if not salidas:
        return None
    meta = salidas[0]
    area = normalize(c.get("area") or "")
    rutas = [_ruta("A", c, meta)]
    otro_tipo = next((x for x in carreras if x.get("id") != c.get("id") and area
                      and normalize(x.get("area") or "") == area and x.get("tipo") != c.get("tipo")), None)
    if otro_tipo:
        rutas.append(_ruta("B", otro_tipo, (otro_tipo.get("salidas_laborales") or [meta])[0]))
    mine = _words(salidas)
    used = {c.get("id"), otro_tipo.get("id") if otro_tipo else None}
    cercana = max((x for x in carreras if x.get("id") not in used),
                  key=lambda x: len(mine & _words(x.get("salidas_laborales"))), default=None)
    if cercana and mine & _words(cercana.get("salidas_laborales")):
        rutas.append(_ruta(chr(ord("A") + len(rutas)), cercana,
                           next((s for s in cercana["salidas_laborales"] if _words([s]) & mine), meta)))
    return {"meta": meta, "rutas": rutas}


def _ruta(letra, c, llegada):
    dur = c.get("duracion_anios")
    lo = c.get("pension_mensual_min_soles_ref")
    return {"letra": letra, "id": c.get("id"),
            "pasos": [TIPO_LUGAR.get(c.get("tipo"), c.get("tipo") or "Estudios"), c.get("nombre"), llegada],
            "duracion": f"{_n(dur)} años" if dur is not None else None,
            "desde": None if lo is None else ("Opción pública" if lo == 0 else f"desde S/ {lo:,.0f}/mes".replace(",", " "))}


# ---------------------------------------------------------------- «¿Por qué?» en lenguaje natural

def why_text(nombre, evidencia):
    """Explicación con las palabras del estudiante. Determinista; la IA puede reescribirla después."""
    if not evidencia:
        return ("Coincide poco con lo que nos contaste. La incluimos para que explores una opción distinta "
                "antes de descartarla.")
    frases = [e["frase"] for e in evidencia[:2]]
    senales = list(dict.fromkeys(s for e in evidencia for s in e["senales"]))[:3]
    dijiste = "“" + "” y “".join(frases) + "”"
    verbo = "Mencionaste" if len(frases) == 1 else "Mencionaste cosas como"
    return f"{verbo} {dijiste}. Ahí aparecen {_join(senales)}, y {nombre} tiene mucho que ver con eso."

