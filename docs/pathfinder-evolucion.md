# PathFinder — Evolución del producto (respuesta a `spec-mejora.md`)

> Los tests vocacionales te preguntan quién eres. **PathFinder te ayuda a descubrirlo.**

Este documento analiza la implementación que había (Camino Real) y describe cómo se evolucionó hacia PathFinder
sin reescribir el proyecto. **Estado:** el MVP imprescindible y los puntos «Importante» están implementados; del
«Nice to have» se implementó Career GPS. Ver §9 para lo pendiente.

---

## 1. Arquitectura actual (antes del cambio)

```
Angular (PWA)  ──POST /api/chat {state, message|action}──►  Flask (stateless)
  chat.page + 11 componentes                                  chatbot_engine.py  máquina de estados
  localStorage (estado, 30 min)                               recommendation_engine.py  puntaje determinista
                                                              taxonomy.py  reglas de palabras clave
                                                              llm.py  Gemini opcional (clasificar, responder)
                                                              storage.py  JSON (carreras, perfiles, config)
```

- **Conversación:** cuestionario fijo `q1 → q1_follow → q2 (cursos) → q3 → resumen`. Todos los estudiantes
  seguían el mismo camino; solo `q1_follow` reaccionaba a la respuesta.
- **Perfil:** áreas, palabras clave, fortalezas, cursos y preocupaciones (reglas + Gemini opcional).
- **Resultado:** «espejo» de texto, presupuesto, 3+ recomendaciones con evidencia «por lo que dijiste»,
  comparador, roadmap, modo sobremesa y guía familiar.
- **IA:** clasificaba respuestas y respondía dudas con los datos cargados. Nunca decidía (bien alineado).
- **Durante la conversación** se mostraba una barra de compatibilidad con carreras («Se perfilan: …»).

## 2. Arquitectura objetivo (implementada)

```
                 ┌──────────────────────── Capa IA (llm.py, opcional) ───────────────────────┐
                 │ ESCUCHAR/INTERPRETAR  extract_profile → áreas, fortalezas, valores, momento │
                 │ PROFUNDIZAR           next_question → elige entre candidatas y reformula    │
                 │ EXPLICAR              explain_paths → «¿por qué?» con la evidencia dada      │
                 └───────────────▲─────────────────────────▲──────────────────▲───────────────┘
                                 │ salidas validadas contra listas cerradas    │
Angular ──voz/texto──► chatbot_engine.py ──► discovery.py (nuevo) ──► recommendation_engine.py
  VoiceService (Web Speech)   entrevista adaptativa   descubrimientos, momentos,   matching, ranking,
  discovery / influences      (banco + profundizar)   influencias, reality check,  presupuesto, costos
  details: reality + GPS                              career GPS, «¿por qué?»      (motor determinista)
```

Principio: **el motor determinista decide; la IA escucha, interpreta, profundiza y explica**. Toda salida de
la IA se valida (ids de candidatas, listas cerradas de áreas/fortalezas/valores, longitud) y si falla se
usa la versión determinista. Sin IA, todo el flujo funciona con reglas.

## 3. Gap analysis

| Visión PathFinder | Antes | Ahora |
|---|---|---|
| Conversación por voz | Solo texto | Micrófono (Web Speech API, `es-PE`) como botón principal; respuestas leídas en voz alta si hablaste |
| Sin cuestionario fijo | q1/q2/q3 fijos | Banco de preguntas por **dimensión** + profundización según lo que contó; 4–7 turnos, nunca repite |
| La IA elige la siguiente pregunta | No | `llm.next_question` elige entre candidatas del motor y la adapta a sus palabras |
| Interpretar historias → fortalezas | Solo palabras clave | + valores, forma de aprender, título del momento (IA) |
| «Esto descubrimos sobre ti» antes de carreras | Espejo de texto | Pantalla dedicada con evidencia por hallazgo y botón «No soy yo» |
| PathFinder Moments | No | «Momentos que nos ayudaron a entenderte» (historias primero) |
| «Caminos compatibles», no «recomendadas» | «Encontré estos caminos» + badge «afín» | Lenguaje cambiado; «¿Por qué?» en lenguaje natural |
| Detector de influencias | No | Tu voz / Familia / Entorno + lo que valoras vs. lo que más aparece |
| Reality Check | Pregunta reflexiva genérica | Lo atractivo / lo desafiante / pregúntate (por área + datos del CSV) |
| Career GPS | No | Rutas A/B/C hacia la primera salida laboral, **solo con carreras cargadas** |
| Reporte familiar | Guía familiar | + Quién soy, Qué descubrimos, Qué me preocupa, Opciones públicas, preguntas de la spec |
| No mostrar carreras durante el descubrimiento | Barra con «Se perfilan: …» | Panel «Lo que voy descubriendo de ti» (solo señales) |

## 4. Roadmap priorizado

**MVP imprescindible** — ✅ conversación adaptativa · ✅ fortalezas · ✅ intereses · ✅ preocupaciones ·
✅ «Esto descubrimos sobre ti» · ✅ caminos compatibles · ✅ explicaciones personalizadas · ✅ reporte familiar ·
✅ voz.

**Importante** — ✅ PathFinder Moments · ✅ detector de influencias · ✅ Reality Check.

**Nice to have** — ✅ Career GPS · ✅ próximos pasos (roadmap existente) · ⏳ recursos educativos externos
(requiere una fuente verificada; no se inventan enlaces).

## 5. Cambios por módulo

| Módulo | Cambio |
|---|---|
| **Conversation Engine** (`chatbot_engine.py`) | Fases `q1/q1_follow/q2/q3/summary` → `explore` + `discover`. `QUESTION_BANK` (8 preguntas por dimensión: interés, rol, fortaleza, aprendizaje, valores, entorno), `DEEPEN` (11 áreas), `candidates()`, `_interview_done()` (mín. 4, máx. 7 turnos), salida anticipada («ya, muéstrame»), acciones `finish_explore`, `reject_discovery`, `show_discovery`, `add_more`. Estado `version: 2` (un estado v1 reinicia la sesión). |
| **Discovery** (`discovery.py`, nuevo) | Señales de valores, aprendizaje e influencias; `discoveries()`, `moments()`, `influences()`, `reality_check()`, `career_gps()`, `why_text()`, `first_person()` para el reporte. |
| **Matching Engine** (`recommendation_engine.py`) | Sin cambios de puntaje (ya era determinista y explicable). Se eliminó `live_compatibility`. |
| **State Management** | Sigue stateless + `localStorage`. Clave nueva `pathfinder.v2`. La respuesta trae `senales` en vez de `compat`. |
| **Base de datos** | Sin cambios de esquema en el CSV. Nuevos valores por defecto en config (preguntas para la familia de la spec, paso familiar del roadmap). |
| **UI** | Nuevos: `discovery`, `influences`, `signals-panel`, `voice.service`. `details-card` con Reality Check y GPS. `rec-cards` con «¿Por qué?». Eliminados: `compat-panel`, `compat-card`. Marca PathFinder. |
| **Report Generator** | `family_summary()` reescrito en primera persona con las secciones de la spec. |
| **LLM Layer** (`llm.py`) | Prompt de sistema PathFinder; `extract_profile` ampliado; nuevos `next_question` y `explain_paths`; `answer_question` con el nuevo rol. |

## 6. Cambios en los prompts

Todos comparten un **prompt de sistema**: «Eres PathFinder, un acompañante de descubrimiento personal… No eres
un test ni eliges carreras: escuchas historias reales… sin juzgar, sin tecnicismos y sin inventar datos».

1. **`extract_profile` (Escuchar/Interpretar).** Antes: clasificar en áreas/fortalezas. Ahora además
   `valores` (lista cerrada) y `momento`: «un título en segunda persona y pasado de máx. 8 palabras que empiece
   con *Cuando*», e instrucción explícita de inferir fortalezas solo si la historia las muestra
   («organizar un campeonato → liderazgo, organización») y no adivinar.
2. **`next_question` (Profundizar, nuevo).** Recibe la última respuesta y 1–3 candidatas del motor con su
   motivo. Debe elegir una y reescribirla: ≤30 palabras, una sola pregunta abierta, que pida una experiencia
   concreta, sin lenguaje abstracto ni carreras. Se rechaza si el id no es una candidata o no hay «?».
3. **`explain_paths` (Explicar, nuevo).** Una sola llamada para los 3 caminos: 1–2 frases (≤45 palabras),
   citando frases y señales dadas; prohibido mencionar sueldos, instituciones, porcentajes o decir que es la
   mejor opción.
4. **`answer_question`.** Igual restricción de datos, con el recordatorio «orientas, no decides».

## 7. Nuevos modelos de datos

```jsonc
// estado (v2), además de lo existente
{ "version": 2, "turn": 3, "asked": ["disfrute", "grupo"], "deepened": ["arte_diseno"],
  "current_q": {"id": "deepen:arte_diseno", "text": "…"}, "descartados": ["f:liderazgo"],
  "profile": { "valores": ["autonomía"], "aprendizaje": ["haciendo"], /* + áreas, fortalezas… */ } }

// cada respuesta (answers["t3"])
{ "text": "…", "question": "…", "qid": "grupo", "areas": [], "keywords": [], "palabras": [],
  "fortalezas": [], "cursos": [], "valores": [], "aprendizaje": [], "momento": "Cuando organizaste…" }

// payloads nuevos
discovery:  { descubrimientos: [{id, tipo, texto, yo, frase}], momentos: [{titulo, frase, senales}] }
influences: { reparto: {tu_voz, familia, entorno}, valoras: [], aparece: [], lectura }
details.reality: { atractivo: [], desafiante: [], preguntas: [], nota }
details.gps:     { meta, rutas: [{letra, id, pasos: [], duracion, desde}] }
recommendation:  + porque, porque_ia
```

## 8. Historias de usuario

1. Como estudiante, quiero **hablar** en vez de escribir, para sentir que converso con alguien.
2. Como estudiante, quiero que las preguntas **sigan lo que cuento** («me gusta editar videos» → creatividad,
   narrativa), para no sentir un examen.
3. Como estudiante, quiero ver **qué descubrieron de mí antes de ver carreras**, y corregir lo que no me
   representa, para confiar en el resultado.
4. Como estudiante, quiero ver los **momentos** de mi conversación que revelaron mis fortalezas.
5. Como estudiante, quiero **al menos 3 caminos compatibles** con requisitos, duración, costos, salidas
   laborales y un **«¿por qué?» con mis palabras**.
6. Como estudiante, quiero saber **cuánto de mi decisión es mi voz** y cuánto la de mi familia o entorno.
7. Como estudiante, quiero un **reality check** y **varias rutas** para llegar a la misma meta.
8. Como familia, quiero un **reporte** con quién es mi hijo/a, qué le preocupa, costos, duración, opciones
   públicas y preguntas para conversar en casa.
9. Como equipo, quiero que todo funcione **sin IA** y que la IA nunca invente datos ni elija carreras.

## 9. Plan para la hackathon (24–48 h)

| Bloque | Horas | Estado |
|---|---|---|
| Entrevista adaptativa + `discovery.py` + pruebas | 0–8 | ✅ |
| Pantalla «Esto descubrimos» + momentos + «No soy yo» | 8–12 | ✅ |
| Caminos compatibles con «¿por qué?», influencias, reality check, GPS | 12–18 | ✅ |
| Reporte familiar, voz (STT/TTS), marca PathFinder | 18–24 | ✅ |
| Probar con Gemini activo y ajustar prompts con 3–5 conversaciones reales | 24–30 | ⏳ |
| Completar en `/admin` fortalezas relacionadas, becas e inserción laboral de las 40 carreras | 30–36 | ⏳ (datos) |
| Ensayo del guion de demo, pruebas en celular (micrófono en Chrome Android) | 36–42 | ⏳ |
| Buffer / recursos externos verificados | 42–48 | ⏳ |

Riesgos: la Web Speech API no existe en Firefox (se oculta el micrófono y queda el texto); el reconocimiento
de voz de Chrome envía el audio a Google — se informa en la sección de privacidad del README.

## 10. Qué se eliminó por no estar alineado

- **Cuestionario fijo** `q1/q2/q3` y la pregunta de **cursos del colegio** (sonaba a test; los cursos se siguen
  detectando si el estudiante los menciona).
- **Barra de compatibilidad en vivo** con «Se perfilan: carreras» y la pregunta «¿qué tanto me adapta?»
  (`compat-panel`, `compat-card`, `live_compatibility`, `COMPAT_QUESTION`): mostraba carreras antes del
  descubrimiento.
- **Espejo de texto** (`mirror_lines`, `profile_summary_text`) → reemplazado por la pantalla de descubrimiento.
- **Lenguaje de recomendación/decisión**: «recomendaciones», «Para convencer a tus papás», «Muy afín».
- Se **mantuvo**: motor determinista, panel `/admin`, comparador (ahora aclara «es un dato, no una decisión»),
  modo sobremesa, roadmap y privacidad (servidor sin datos personales).
