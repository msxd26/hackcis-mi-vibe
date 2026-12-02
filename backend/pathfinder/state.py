"""Estado de la conversación (vive en el navegador: el servidor es stateless) y helpers de mensajes."""


STATE_VERSION = 2


STEPS = ["Conociéndote", "Conversemos", "Lo que vi en ti", "Tus caminos", "En familia"]


PHASE_STEP = {
    "welcome": 1, "ask_name": 1, "ask_age": 1, "age_out": 1, "ask_stage": 1,
    "explore": 2, "add_more": 2,
    "discover": 3, "edit": 3,
    "results": 4, "no_data": 4,
    "ask_budget": 5, "share": 5, "why_fav": 5, "sobremesa": 5,
}


BACK = {"ask_age": "ask_name", "age_out": "ask_age", "ask_stage": "ask_age", "explore": "ask_stage", "add_more": "discover",
        "discover": "explore", "edit": "discover", "ask_budget": "results",
        "results": "discover", "no_data": "discover", "share": "results", "why_fav": "results",
        "sobremesa": "results"}


def new_state():
    return {
        "version": STATE_VERSION, "phase": "welcome", "name": None, "age": None, "answers": {},
        # etapa: "escolar" (4.°/5.° de secundaria) o "egresado" (ya terminó el colegio); el agente adapta el tono
        "etapa": None,
        # historial breve para el agente (últimas líneas; el nombre se quita antes de enviarlo a Gemini)
        "chat": [],
        "profile": {"areas": [], "keywords": [], "fortalezas": [], "cursos": [], "valores": [], "aprendizaje": [],
                    "presupuesto": None, "preocupacion_economica": False, "prefiere_corta": False,
                    "preocupaciones": []},
        "recommendations": [], "viewed": [], "priorities": None, "compare_offered": False,
        "retries": 0, "favorito": None, "familia": None, "budget_asked": False,
        # entrevista adaptativa
        "turn": 0, "asked": [], "deepened": [], "current_q": None, "descartados": [],
    }


def msg(text, buttons=None, payload=None, chips=None):
    m = {"text": text}
    if buttons:
        m["buttons"] = buttons
    if chips:
        m["chips"] = chips
    if payload:
        m["payload"] = payload
    return m


def btn(label, action, value=None):
    b = {"label": label, "action": action}
    if value is not None:
        b["value"] = value
    return b


def progress(state):
    step = PHASE_STEP.get(state["phase"], 1)
    return {"step": step, "total": len(STEPS), "label": STEPS[step - 1], "steps": STEPS}


PROFILE_LISTS = ("areas", "keywords", "fortalezas", "cursos", "palabras", "valores", "aprendizaje")


def recompute_profile(state):
    """El perfil es la suma de lo que dijo, menos lo que el estudiante dijo «esto no soy yo»."""
    p = state["profile"]
    collected = {k: [] for k in PROFILE_LISTS}
    for ans in state["answers"].values():
        for k in PROFILE_LISTS:
            collected[k] += ans.get(k) or []
    rejected = set(state.get("descartados") or [])
    prefix = {"fortalezas": "f:", "valores": "v:", "aprendizaje": "a:"}
    for k in PROFILE_LISTS:
        vals = list(dict.fromkeys(collected[k]))
        if k in prefix:
            vals = [v for v in vals if prefix[k] + v not in rejected]
        p[k] = vals
