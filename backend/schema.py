"""Definición de campos editables desde el panel web /admin.

Los CSV originales (manantial-carreras.csv, manantial-perfiles.csv) no están en el
repositorio, así que cada campo se declara aquí una sola vez. El panel de
administración genera sus formularios a partir de estas definiciones y el cargador
de CSV las usa para validar y mapear columnas.

Tipos: text | longtext | number | list | choice
- list: en CSV se separa con ";" o "|"; en el formulario, una entrada por línea.
"""

CARRERA_FIELDS = [
    {"key": "id", "label": "ID", "type": "text", "required": True,
     "help": "Identificador único, por ejemplo C26.", "aliases": ["codigo", "id_carrera"]},
    {"key": "nombre", "label": "Nombre", "type": "text", "required": True,
     "aliases": ["carrera", "nombre_carrera", "programa", "name"]},
    {"key": "tipo", "label": "Tipo", "type": "choice", "required": True,
     "options": ["Carrera universitaria", "Programa técnico"],
     "aliases": ["tipo_programa", "type"]},
    {"key": "area", "label": "Área principal", "type": "text", "required": True,
     "help": "Ej.: Arte y diseño, Salud, Tecnología.", "aliases": ["area_principal"]},
    {"key": "duracion_anios", "label": "Duración (años)", "type": "number", "required": True,
     "aliases": ["duracion", "duracion_años", "anios", "years"]},
    {"key": "pension_mensual_min_soles_ref", "label": "Pensión mensual mínima (S/)",
     "type": "number", "required": True, "help": "0 si existe opción pública/gratuita.",
     "aliases": ["costo_min", "pension_min"]},
    {"key": "pension_mensual_max_soles_ref", "label": "Pensión mensual máxima (S/)",
     "type": "number", "required": True, "aliases": ["costo_max", "pension_max"]},
    {"key": "requisitos", "label": "Requisitos de ingreso", "type": "list", "required": False,
     "help": "En lenguaje simple. Uno por línea.", "aliases": ["requisitos_ingreso"]},
    {"key": "cursos_relacionados", "label": "Cursos del colegio relacionados", "type": "list", "required": False,
     "help": "Nombres del currículo: Matemática, Comunicación, Ciencia y Tecnología, Ciencias Sociales, "
             "Inglés, Arte y Cultura, Educación para el Trabajo.", "aliases": ["cursos"]},
    {"key": "examen_admision", "label": "¿Tiene examen de admisión?", "type": "choice",
     "required": False, "options": ["Sí", "No", "Depende de la institución"],
     "aliases": ["examen", "examen_de_admision"]},
    {"key": "costos_adicionales", "label": "Otros gastos (uniformes, materiales, admisión)",
     "type": "longtext", "required": False, "aliases": ["otros_gastos"]},
    {"key": "intereses_relacionados", "label": "Intereses relacionados", "type": "list",
     "required": False, "help": "Palabras clave: diseño, arte, tecnología... Uno por línea.",
     "aliases": ["intereses", "intereses_afines", "palabras_clave", "intereses_match"]},
    {"key": "fortalezas_relacionadas", "label": "Fortalezas relacionadas", "type": "list",
     "required": False, "help": "Ej.: creatividad, lógica, empatía.", "aliases": ["fortalezas", "habilidades"]},
    {"key": "salidas_laborales", "label": "Salidas laborales", "type": "list", "required": False,
     "help": "3 a 5 profesiones o roles. Uno por línea.", "aliases": ["salidas"]},
    {"key": "opcion_publica", "label": "¿Existe opción pública/gratuita?", "type": "choice",
     "required": False, "options": ["Sí", "No"], "aliases": ["publica", "gestion_publica"]},
    {"key": "becas", "label": "Becas conocidas", "type": "longtext", "required": False,
     "help": "Ej.: Beca 18 (PRONABEC).", "aliases": ["beca"]},
    {"key": "ejemplos_instituciones", "label": "Ejemplos de instituciones y precios",
     "type": "longtext", "required": False, "help": "Para explicar rangos de pensión (Req 5.4)."},
    {"key": "insercion_laboral_meses", "label": "Tiempo promedio de inserción laboral (meses)",
     "type": "number", "required": False, "help": "Solo si hay fuente confiable (Req 7.3)."},
    {"key": "dia_a_dia", "label": "Cómo es un día en este camino (opcional)", "type": "longtext", "required": False,
     "aliases": ["un_dia_tipico", "que_haces"],
     "help": "1-2 frases sobre qué se hace en el día a día. Si está vacío, se usa una descripción general del área."},
]

PERFIL_FIELDS = [
    {"key": "id", "label": "ID", "type": "text", "required": True, "aliases": ["codigo", "id_perfil"]},
    {"key": "nombre", "label": "Nombre (ficticio, opcional)", "type": "text", "required": False, "aliases": ["name"]},
    {"key": "edad", "label": "Edad", "type": "number", "required": False},
    {"key": "grado", "label": "Grado", "type": "text", "required": False},
    {"key": "ciudad", "label": "Ciudad", "type": "text", "required": False},
    {"key": "intereses", "label": "Intereses", "type": "list", "required": False},
    {"key": "fortalezas", "label": "Fortalezas", "type": "list", "required": False},
    {"key": "presupuesto_mensual_soles", "label": "Presupuesto mensual (S/)", "type": "number", "required": False,
     "aliases": ["presupuesto"]},
    {"key": "preferencia", "label": "Preferencia", "type": "text", "required": False},
    {"key": "preocupacion", "label": "Preocupación", "type": "longtext", "required": False,
     "help": "Se muestra como ejemplo para normalizar la indecisión (Req 7.2).", "aliases": ["preocupaciones"]},
    {"key": "testimonio", "label": "Testimonio breve (opcional)", "type": "longtext", "required": False,
     "help": "Si se completa, se usa en lugar de la preocupación como ejemplo (Req 7.2).",
     "aliases": ["historia", "descripcion"]},
]

# Cursos del currículo nacional (columnas nota_* de manantial-perfiles.csv)
CURSOS = ["Matemática", "Comunicación", "Ciencia y Tecnología", "Ciencias Sociales", "Inglés",
          "Arte y Cultura", "Educación para el Trabajo"]

CONFIG_FIELDS = [
    {"key": "llm_enabled", "label": "Usar IA (Gemini) para conversar", "type": "choice",
     "options": ["Sí", "No"], "default": "No",
     "help": "Gemini guía toda la conversación: escucha, interpreta, decide qué preguntar, recomienda y "
             "explica, siempre con las carreras cargadas (nunca inventa). Si Gemini falla o tarda, el chat sigue "
             "en modo básico por reglas sin perder el progreso."},
    {"key": "gemini_api_key", "label": "API key de Gemini", "type": "secret", "default": "",
     "help": "Se guarda en el servidor; nunca se envía al navegador."},
    {"key": "gemini_model", "label": "Modelo de Gemini", "type": "text", "default": "",
     "help": "Elígelo de la lista (se cargan los modelos de tu cuenta). Recomendado: gemini-3.8-flash."},
    {"key": "gemini_model_respaldo", "label": "Modelo de respaldo (rápido)", "type": "text",
     "default": "gemini-flash-lite-latest",
     "help": "Si el modelo principal falla o tarda, se intenta este (más rápido, ~1 s) antes de pasar al modo "
             "básico. Déjalo vacío para no usar respaldo."},
    {"key": "budget_filter_mode", "label": "Filtro de presupuesto contra", "type": "choice",
     "options": ["min", "max"], "default": "min",
     "help": "min: pensión mínima ≤ presupuesto (recomendado). max: pensión máxima ≤ presupuesto."},
    {"key": "umbral_alta", "label": "Umbral compatibilidad alta (0-100)", "type": "number", "default": 60},
    {"key": "umbral_media", "label": "Umbral compatibilidad media (0-100)", "type": "number", "default": 30},
    {"key": "num_recomendaciones", "label": "Cantidad de caminos compatibles", "type": "number", "default": 3},
    {"key": "edad_min", "label": "Edad mínima", "type": "number", "default": 15},
    {"key": "edad_max", "label": "Edad máxima", "type": "number", "default": 20},
    {"key": "session_timeout_min", "label": "Minutos de inactividad antes de expirar", "type": "number",
     "default": 30},
    {"key": "texto_bienvenida", "label": "Texto de bienvenida (opcional)", "type": "longtext", "default": "",
     "help": "Si lo dejas vacío se usa el de PathFinder («Los tests vocacionales te preguntan quién eres…»)."},
    {"key": "disclaimer_familia", "label": "Nota del resumen familiar", "type": "longtext",
     "default": "Este resumen es una guía informativa; siempre consulta con orientadores escolares o expertos."},
    {"key": "preguntas_familia", "label": "Preguntas para conversar en familia", "type": "list",
     "default": [
         "¿Qué valoramos más como familia: estabilidad o vocación? ¿Se pueden tener las dos?",
         "¿Qué restricciones económicas debemos considerar?",
         "¿Qué opciones públicas o becas existen para estos caminos?",
         "¿Cuál de estos caminos te imaginas haciendo dentro de 5 años?",
         "¿Con qué orientador o profesional podríamos conversar sobre esto?",
     ]},
    # Roadmap emocional (spec-req AC5). {carrera} se reemplaza por el primer camino recomendado.
    {"key": "roadmap_hoy", "label": "Roadmap · HOY (acciones de menos de 5 min)", "type": "list",
     "help": "Una por línea. Puedes usar {carrera}.",
     "default": ["Comparte tu resumen con tu familia"]},
    {"key": "roadmap_semana", "label": "Roadmap · ESTA SEMANA (15-30 min)", "type": "list",
     "help": "Una por línea. Puedes usar {carrera}. Si conoces una feria real con fecha, agrégala aquí.",
     "default": ["Visita una feria vocacional (virtual o en tu colegio) o la web de una institución que ofrezca {carrera}",
                 "Mira 2 o 3 videos de personas que estudian o trabajan en {carrera}"]},
    {"key": "roadmap_mes", "label": "Roadmap · ESTE MES (acción profunda)", "type": "list",
     "help": "Una por línea. Puedes usar {carrera}.",
     "default": ["Conversa con alguien que estudió o trabaja en {carrera}",
                 "Habla con el orientador o tutor de tu colegio sobre tus caminos"]},
    {"key": "roadmap_economica", "label": "Roadmap · paso extra si le preocupa el dinero", "type": "text",
     "default": "Busca las becas y opciones públicas de tus caminos"},
    {"key": "roadmap_familiar", "label": "Roadmap · paso extra si siente presión familiar", "type": "text",
     "default": "Comparte tu reporte de PathFinder con tus papás y conversen con las preguntas sugeridas"},
    {"key": "roadmap_indeciso", "label": "Roadmap · paso extra si está indeciso/a", "type": "text",
     "default": "Explora 3 videos de egresados de tus caminos, sin presión"},
    {"key": "roadmap_tip", "label": "Roadmap · consejo final", "type": "text",
     "default": "No necesitas decidir HOY. Explora y pregunta."},
]

FIELDSETS = {"carreras": CARRERA_FIELDS, "perfiles": PERFIL_FIELDS}


def config_defaults():
    return {f["key"]: f.get("default") for f in CONFIG_FIELDS}
