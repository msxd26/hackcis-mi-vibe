# PathFinder 🧭

Orientador vocacional conversacional para jóvenes peruanos de 15 a 20 años —escolares de 4.° y 5.° de
secundaria o recién egresados— que quieren encontrar un punto de partida sobre qué estudiar.

> **Los tests vocacionales te preguntan quién eres. PathFinder te ayuda a descubrirlo.**

PathFinder conversa por texto o voz, reconoce intereses y fortalezas, genera un resumen que el estudiante
puede corregir y propone hasta tres caminos del catálogo explicando con las propias palabras del estudiante
por qué podrían encajar. **No decide por él ni presenta ninguna opción como elección definitiva.**

Un agente Gemini guía la conversación cuando está disponible. Si falla o tarda, el chat continúa en
**modo básico por reglas** sin perder el progreso. El motor de recomendación es siempre determinista:
solo usa las carreras cargadas, nunca inventa datos.

---

## Cómo funciona

```
mensaje del estudiante ─► router ──► agente Gemini (1 llamada estructurada por turno)
                              │          · entrada: prompt PathFinder + catálogo + perfil parcial + historial
                              │          · salida: mensaje · señales del perfil · acción · caminos
                              │          · acciones: conversar · mostrar_descubrimiento · recomendar
                              │                      detalle · comparar · familia
                              │          · se valida contra el catálogo y se ejecuta determinísticamente
                              └─ si falla/tarda ─► modo básico por reglas sobre el MISMO estado
```

**Quién responde qué.**
- Texto libre y eventos con criterio (ver perfil, confirmar, ver caminos) → agente Gemini.
- Nombre, edad, etapa (colegio / egresado) y botones mecánicos (detalle, comparar, favorito, sobremesa) → reglas: instantáneos y sin llamada a la IA.

**Privacidad en Gemini.** El nombre nunca llega al modelo (se reemplaza por `[nombre]`). Tampoco la edad: se envía solo la etapa. El texto del estudiante viaja como datos, no como instrucciones.

**Tiempos.** Una llamada por turno. Si el modelo principal no responde en 4 s, se lanza en paralelo el de respaldo (lite). Se prefiere el principal hasta 9 s; el tope del turno es 14 s. Todo configurable desde `/admin`.

---

## Estructura del repositorio

```
mi-vibe/
├── backend/                      Flask: API, agente, motor de recomendación
│   ├── app.py                        rutas Flask + sirve el build en producción
│   ├── pathfinder/
│   │   ├── router.py                 decide agente o reglas en cada turno; aplica fallback
│   │   ├── agent/                    agente Gemini: schemas · prompts · guard · runner
│   │   ├── rules.py                  modo básico por reglas y botones mecánicos
│   │   ├── payloads.py               tarjetas, detalle, comparación, guía familiar, sobremesa
│   │   └── state.py                  estado de sesión (vive en el navegador) y helpers
│   ├── chatbot_engine.py             fachada sobre pathfinder/
│   ├── discovery.py                  descubrimientos, momentos, reality check, career GPS
│   ├── recommendation_engine.py      puntaje 0-100, evidencia, filtro de presupuesto, best_fit
│   ├── csv_loader.py · schema.py · taxonomy.py · llm.py · textutil.py
│   ├── data/                         JSON cargados desde /admin (ignorados por git)
│   └── tests/                        158 tests pytest
├── frontend/                     Angular 19 + Tailwind 4 (PWA, modo oscuro, mobile-first)
│   └── src/app/
│       ├── pages/chat/               experiencia del estudiante
│       ├── pages/admin/              panel del equipo
│       ├── components/               rec-cards · details-card · discovery · comparison
│       │                             closing-card · family-summary · sobremesa · roadmap
│       └── services/                 session · voice · voice-session
├── docs/                         requisitos, diseño, specs, handoff del pitch
├── scripts/mi-vibe.mjs           comandos del monorepo
└── package.json
```

---

## Requisitos

| Herramienta | Versión mínima |
|---|---|
| Python | 3.12 |
| Node.js | 22.22.3 o 24.15+ |

---

## Comandos

```bash
npm run setup   # crea backend/.venv, instala dependencias Python y Node
npm run dev     # backend (:5000) + Angular con recarga en vivo → http://localhost:4300
npm run build   # compila el frontend en frontend/dist/
npm start       # un solo servidor Flask con el build → http://localhost:5000
npm test        # 158 tests del backend (pytest)
```

| URL (desarrollo) | Uso |
|---|---|
| `http://localhost:4300/` | Experiencia del estudiante |
| `http://localhost:4300/admin` | Panel del equipo: datos, configuración, estado de Gemini |

En desarrollo, Angular redirige `/api` al backend (`frontend/proxy.conf.json`).
En producción, Flask sirve el build y la API desde el mismo puerto: no hace falta CORS.

La cabecera del chat muestra **✨ IA** (Gemini activo) o **⚡ Modo básico** en móvil.
Añade `?demo=1` a la URL para marcar visualmente qué mensajes generó Gemini.

---

## Flujo de 5 pasos

| Paso | Pantalla | Motor |
|---|---|---|
| 1 — Conociéndote | Bienvenida, nombre, edad, etapa | Reglas |
| 2 — Conversemos | 4–6 preguntas adaptativas sobre intereses, fortalezas y valores | Gemini (fallback: reglas) |
| 3 — Tu perfil | Resumen editable: momentos, rasgos, «¿te reconoces?» | Gemini (fallback: reglas) |
| 4 — Tus opciones | 3 tarjetas del catálogo con «por qué podría encajar», detalle y comparación | Motor determinista + Gemini para textos |
| 5 — En familia (opcional) | Guía escrita o Modo sobremesa + cierre con próximos pasos | Reglas |

---

## Cargar datos desde `/admin`

Los CSV no vienen en el repositorio. Se cargan desde el panel:

1. **Carreras** → subir `manantial-carreras.csv` (40 registros, acepta `,` o `;`, UTF-8 o Excel).
   El panel avisa qué columnas no reconoce. Los campos que el CSV no trae (becas, ejemplos de instituciones,
   inserción laboral, fortalezas relacionadas) quedan marcados como **«Por completar»**.
2. **Perfiles** → subir `manantial-perfiles.csv` (10 perfiles ficticios para pruebas y testimonios).
3. **Configuración** → activar Gemini, pegar la API key, elegir modelo principal (recomendado:
   `gemini-2.5-flash`) y modelo de respaldo, ajustar filtro de presupuesto, umbrales de compatibilidad,
   rango de edad y textos de bienvenida.
4. **Estado** → semáforo de Gemini: última llamada, modelo, latencia y motivo de fallo. «Probar conexión»
   comprueba al momento.

«Combinar por ID» actualiza filas sin borrar lo completado a mano. «Exportar CSV» descarga todo.
Para proteger el panel define la variable `ADMIN_TOKEN` y escríbela en la pantalla de configuración.

> **Pendiente de datos:** `fortalezas_relacionadas`, `becas` e `insercion_laboral` están vacíos en las
> 40 carreras. Sin ellos la evidencia usa solo intereses y cursos. Completar desde `/admin` mejora la
> calidad de las recomendaciones.

---

## Privacidad

- **Sin sesión en el servidor.** La conversación vive solo en `localStorage` del navegador (vence a 30 min de inactividad). El servidor es stateless: no persiste datos del estudiante entre peticiones.
- **Gemini no recibe nombre ni edad.** El nombre se reemplaza por `[nombre]` antes de cada llamada. La edad no se envía; solo la etapa (`escolar` / `egresado`).
- **Logs mínimos.** El servidor registra solo fase, motor, duración y modelo. Nunca el texto del estudiante ni su nombre.
- **Voz.** Usa la Web Speech API del navegador (Chrome procesa el audio en servidores de Google). Nuestro servidor recibe solo el texto transcrito. En navegadores sin soporte (Firefox) el micrófono no aparece.
- **Guard de alcance.** Las consultas fuera de orientación vocacional y los intentos de prompt injection se bloquean antes de llegar a Gemini y reciben una redirección amable.

---

## Despliegue (un solo servicio Flask)

```bash
# build
pip install -r backend/requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build

# start
gunicorn --chdir backend app:app
```

Variables de entorno: `ADMIN_TOKEN` (protege `/admin`), `DATA_DIR` (apunta a disco persistente).
Sin disco persistente, los datos se pierden en cada reinicio: exporta el CSV desde `/admin` y vuelve a subirlo.
