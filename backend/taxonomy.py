"""Vocabulario para entender texto libre sin IA (modo reglas).

Todas las palabras están normalizadas (minúsculas, sin tildes). Las coincidencias
son por prefijo de palabra, así "program" cubre programar/programación.
"""
from textutil import contains_any, normalize

AREAS = {
    "tecnologia": {
        "label": "Tecnología",
        "kw": ["program", "codigo", "computador", "tecnolog", "software", "app", "aplicacion",
               "videojuego", "juegos", "internet", "sistemas", "informatic", "web", "pagina",
               "robot", "datos", "inteligencia artificial", "ciberseguridad", "celular", "interfaz",
               "interfaces", "redes de computadora", "seguridad digital", "nube"],
    },
    "arte_diseno": {
        "label": "Arte y diseño",
        "kw": ["dibuj", "disen", "arte", "pint", "ilustr", "logo", "fotograf", "editar", "edicion",
               "animacion", "moda", "musica", "cantar", "tocar", "creativ", "crear cosas", "manualidad",
               "decor", "arquitect", "cine", "videos", "video ", "audiovisual", "visual", "color"],
    },
    "comunicacion": {
        "label": "Comunicación y medios",
        "kw": ["redes sociales", "tiktok", "instagram", "youtube", "comunic", "escrib", "hablar",
               "periodis", "publicidad", "contar historias", "influencer", "streaming", "podcast",
               "leer", "idioma", "ingles", "marketing", "medios", "audiovisual"],
    },
    "negocios": {
        "label": "Negocios",
        "kw": ["negocio", "vend", "emprend", "ganar dinero", "administr", "empresa", "ventas",
               "finanz", "contab", "econom", "marketing", "comercio", "lider", "organizar", "logistic", "ventas"],
    },
    "salud": {
        "label": "Salud",
        "kw": ["salud", "medic", "enferm", "cuidar", "hospital", "biolog", "cuerpo humano", "nutric",
               "primeros auxilios", "farmac", "odontolog", "terapia", "laboratorio", "alimentacion", "pacientes"],
    },
    "social": {
        "label": "Personas y sociedad",
        "kw": ["ayudar", "ensen", "ninos", "personas", "comunidad", "trabajo social", "ayuda social", "ciencias sociales", "psicolog", "escuchar",
               "educacion", "voluntari", "derecho", "leyes", "justicia", "debat", "politic", "historia", "sociedad", "argument"],
    },
    "ciencias": {
        "label": "Ciencias y números",
        "kw": ["matemat", "fisica", "quimic", "ciencia", "investig", "experiment", "numeros",
               "calcul", "estadistic", "logica", "resolver problemas", "acertijo", "analiz", "orden"],
    },
    "ingenieria": {
        "label": "Ingeniería y oficios técnicos",
        "kw": ["constru", "maquina", "mecanic", "electric", "electron", "armar", "reparar", "arregl",
               "autos", "carros", "motor", "ingenier", "herramienta", "soldad", "planos", "circuito", "instalacion", "industri", "procesos", "mina", "trabajo de campo"],
    },
    "naturaleza": {
        "label": "Naturaleza y ambiente",
        "kw": ["animal", "planta", "naturaleza", "medio ambiente", "ambient", "agricult", "campo",
               "mar ", "veterin", "ecolog", "reciclar"],
    },
    "gastronomia_turismo": {
        "label": "Gastronomía y turismo",
        "kw": ["cocin", "comida", "postre", "reposter", "viajar", "turismo", "hotel", "gastronom",
               "restaurante", "atender", "hoteleria"],
    },
    "deporte": {
        "label": "Deporte y bienestar",
        "kw": ["deport", "futbol", "voley", "ejercicio", "entrenar", "gimnasio", "correr", "nadar", "baile",
               "bailar"],
    },
}

STRENGTHS = {
    "creatividad": ["creativ", "imagin", "ideas", "invent", "crear"],
    "comunicación": ["comunic", "hablar", "explicar", "convencer", "expres", "presentar", "exponer"],
    "lógica": ["logic", "matemat", "numeros", "resolver problemas", "calcul", "analiz"],
    "empatía": ["empat", "escuchar", "ayudar", "comprender", "paciencia", "aconsej", "cuidar"],
    "liderazgo": ["lider", "dirigir", "organizar al grupo", "delegar", "capitan"],
    "organización": ["organiz", "ordenad", "planific", "responsab", "puntual"],
    "habilidad manual": ["manual", "con las manos", "armar", "reparar", "arregl", "construir"],
    "curiosidad": ["curios", "investig", "aprender", "preguntar", "descubrir"],
    "trabajo en equipo": ["equipo", "en grupo", "colabor"],
    "comunicación visual": ["visual", "disen", "dibuj", "editar", "fotograf"],
    "perseverancia": ["persever", "constan", "disciplin", "no me rindo", "esfuerzo"],
}

DONT_KNOW = ["no se", "ni idea", "nose", "no estoy segur", "no tengo idea", "nada", "no lo se", "ninguno",
             "ninguna"]

AREA_EXAMPLES = [
    "Dibujar o diseñar", "Jugar videojuegos o programar", "Ayudar a otras personas",
    "Hacer deporte", "Cocinar", "Crear videos o contenido", "Vender o emprender",
    "Armar o reparar cosas", "Cuidar animales o plantas", "Resolver problemas de matemática",
]

SUBJECT_EXAMPLES = ["Matemática", "Comunicación", "Ciencia y Tecnología", "Ciencias Sociales", "Inglés",
                    "Arte y Cultura", "Educación para el Trabajo", "Educación Física"]

# sinónimos -> curso oficial (para cruzar con cursos_relacionados de cada carrera)
COURSE_KW = {
    "Matemática": ["matemat", "mate", "algebra", "aritmet", "geometr", "trigonometr", "razonamiento matematico"],
    "Comunicación": ["comunicacion", "lenguaje", "literatura", "lectura", "redaccion", "razonamiento verbal"],
    "Ciencia y Tecnología": ["ciencia y tecnologia", "ciencia ", "ciencias naturales", "cta", "biolog", "quimic", "fisica"],
    "Ciencias Sociales": ["ciencias sociales", "sociales", "historia", "geograf", "civica", "dpcc"],
    "Inglés": ["ingles"],
    "Arte y Cultura": ["arte", "musica", "dibujo", "pintura", "teatro", "danza"],
    "Educación para el Trabajo": ["educacion para el trabajo", "ept", "computacion", "taller"],
}

COMPETENCE_EXAMPLES = [
    "Cuando explico algo a mis amigos", "Cuando organizo un trabajo en grupo",
    "Cuando diseño o decoro algo", "Cuando arreglo algo que se malogró",
    "Cuando resuelvo un problema difícil", "Cuando alguien me cuenta sus problemas",
]

def _kw(w):
    """normaliza conservando un espacio final: "mar " no debe coincidir con "marketing"."""
    return normalize(w) + (" " if w.endswith(" ") else "")


_NORM_AREAS = {k: [_kw(w) for w in v["kw"]] for k, v in AREAS.items()}
_NORM_STRENGTHS = {k: [_kw(w) for w in v] for k, v in STRENGTHS.items()}


def detect_areas(text):
    """Devuelve (areas, palabras_clave_encontradas)."""
    t = " " + normalize(text) + " "
    areas, keywords = [], []
    for area, kws in _NORM_AREAS.items():
        hits = contains_any(t, kws)
        if hits:
            areas.append(area)
            keywords.extend(hits)
    return areas, sorted(set(keywords))


def detect_strengths(text):
    t = " " + normalize(text) + " "
    return [s for s, kws in _NORM_STRENGTHS.items() if contains_any(t, kws)]


_NORM_COURSES = {k: [_kw(w) for w in v] for k, v in COURSE_KW.items()}


def detect_courses(text):
    t = " " + normalize(text) + " "
    return [c for c, kws in _NORM_COURSES.items() if contains_any(t, kws)]


def is_dont_know(text):
    t = normalize(text)
    return not t or any(t.startswith(d) or t == d for d in DONT_KNOW)


def area_label(area):
    return AREAS.get(area, {}).get("label", area)


def areas_for_career(career):
    """Áreas de una carrera según su área, nombre e intereses relacionados del CSV."""
    text = " ".join([career.get("area") or "", career.get("nombre") or "",
                     " ".join(career.get("intereses_relacionados") or [])])
    areas, _ = detect_areas(text)
    return areas
