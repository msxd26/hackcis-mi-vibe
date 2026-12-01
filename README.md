# mi-vibe 🧭

Monorepo de **PathFinder**: una experiencia de descubrimiento personal guiada por IA para estudiantes de
4.° y 5.° de secundaria (15-17 años) en Perú. La orientación vocacional ocurre después.

> **Los tests vocacionales te preguntan quién eres. PathFinder te ayuda a descubrirlo.**

El estudiante **conversa por voz o texto** (sin cuestionario fijo: cada pregunta depende de lo que contó),
ve **«Esto descubrimos sobre ti»** y los momentos que lo revelaron, luego **caminos compatibles** con su
«¿por qué?», un detector de influencias, un *reality check* y varias rutas (Career GPS), y comparte un
**reporte familiar** o usa el **Modo sobremesa**. La IA (Gemini, opcional) escucha, interpreta, elige la
siguiente pregunta y explica; el motor determinista decide **solo** con los datos cargados
(`manantial-carreras.csv` y `manantial-perfiles.csv`). Detalle de la evolución: `docs/pathfinder-evolucion.md`.

```
mi-vibe/
├── backend/          Flask: API, motor de recomendación, chatbot, Gemini (opcional)
│   ├── app.py            API + sirve el build del frontend en producción
│   ├── chatbot_engine.py entrevista adaptativa, favorito, modo sobremesa, reporte familiar
│   ├── discovery.py      descubrimientos, momentos, influencias, reality check, career GPS, «¿por qué?»
│   ├── recommendation_engine.py  puntaje, evidencia «por lo que dijiste», presupuesto
│   ├── csv_loader.py · schema.py · taxonomy.py · llm.py · storage.py · textutil.py
│   ├── data/             JSON cargados desde /admin (ignorados por git: config.json lleva la API key)
│   └── tests/            pytest
├── frontend/         Angular 22 + Tailwind 4 (PWA, modo oscuro)
│   └── src/app/          pages/chat (estudiante) · pages/admin (equipo) · components · services
├── docs/             requisitos, diseño, specs, spec-mejora (visión PathFinder) y pathfinder-evolucion
├── scripts/mi-vibe.mjs   comandos del monorepo
└── package.json
```

## Requisitos

- Python 3.12+
- Node.js 22.22.3+ o 24.15+

## Comandos

```powershell
npm run setup   # crea backend/.venv, instala requirements y las dependencias del frontend
npm run dev     # backend (:5000) + Angular con recarga → http://localhost:4300
npm run build   # compila el frontend en frontend/dist
npm start       # un solo servidor con el build → http://localhost:5000
npm test        # pruebas del backend
```

| URL (desarrollo) | Para quién |
|---|---|
| http://localhost:4300/ | Estudiante (chatbot) |
| http://localhost:4300/admin | Equipo: carga y completa datos y configuración |

En desarrollo, Angular redirige `/api` al backend (`frontend/proxy.conf.json`). En producción, Flask
sirve el build y la API desde el mismo puerto: no hace falta CORS. Añade `?demo=1` a la URL para mostrar
al jurado cuándo intervino Gemini.

## Guion de la demo (3 minutos)

1. Sofía (16) toca 🎙️ y cuenta: «me gusta editar videos y dibujar». PathFinder **profundiza** en eso
   («Me contaste de «dibujar». Cuando creas algo visual, ¿qué disfrutas más…?»). Luego: «cuando organicé el
   campeonato del colegio», «busco tutoriales y lo pruebo», «tener libertad para crear mis cosas, pero mis papás
   piensan que el diseño no da trabajo estable».
2. **Esto descubrimos sobre ti** (sin carreras todavía): «Te gusta crear cosas desde cero», «Aprendes mejor
   haciendo que leyendo», «La opinión de tu familia pesa mucho…», cada uno con la frase que lo sostiene, y los
   **momentos** que lo revelaron. Marca «No soy yo» en uno y confirma. Elige «Hasta S/ 1000».
3. **Caminos compatibles contigo**, cada uno con su **¿Por qué?** en sus palabras, y el **detector de
   influencias** (tu voz / familia / entorno). «Ver más» en Diseño Gráfico: **reality check** y **Career GPS**.
4. ⭐ «Es mi favorito» en **Diseño Gráfico** → «quiero crear marcas que la gente recuerde».
5. **Modo sobremesa** → se le pasa el celular a un juez: «Usted es el papá de Sofía». Marca **Papá**,
   **Que no consiga trabajo**, **Que demore muchos años** y **Hasta S/ 600** → **🤝 Un camino que respeta a los dos**.
6. «Guardar como guía familiar»: reporte con Quién soy, Qué descubrimos, Qué me preocupa, costos, duración,
   opciones públicas y preguntas para conversar en casa.

La conversación es adaptativa: las preguntas exactas cambian según lo que se responda (y más aún con Gemini).

## Completar los datos desde la web (`/admin`)

Los CSV no vienen en el repositorio. Todo se carga y completa desde el panel:

1. **Carreras** → «Subir CSV» con `manantial-carreras.csv` (acepta `,` o `;`, UTF-8 o Excel).
   El panel avisa qué columnas no reconoce y qué filas tienen errores. Los campos que el CSV no trae
   (examen de admisión, becas, opción pública, otros gastos, ejemplos de instituciones, inserción laboral,
   fortalezas relacionadas) quedan **resaltados como «Por completar»**.
2. **Perfiles** → subir `manantial-perfiles.csv`. El chatbot usa los testimonios para normalizar la indecisión.
3. **Configuración** → IA (Gemini) o solo reglas, API key y modelo (lista con los modelos de tu cuenta),
   filtro de presupuesto, umbrales, rango de edad, minutos de sesión, textos y el plan de 30 días
   (`{carrera}` se reemplaza por el primer camino). El sistema no inventa ferias, contactos ni cifras.
4. **Estado** muestra la completitud por campo y un semáforo que indica si Gemini está funcionando.

«Combinar por ID» actualiza filas sin borrar lo completado a mano; «Exportar CSV» descarga todo.
Para proteger el panel define la variable de entorno `ADMIN_TOKEN` y escríbelo en «Token admin».

**Pendiente de datos:** las *fortalezas relacionadas*, las *becas* y el *tiempo de inserción laboral*
están vacíos en las 40 carreras, y los 10 perfiles no tienen nombre ni testimonio. Sin ellos, la evidencia
solo usa intereses y la guía familiar responde «no tenemos un dato confiable» a «¿da trabajo?».

## Privacidad

El servidor **no guarda datos del estudiante ni de su familia**: la conversación (incluido el Modo sobremesa)
vive en el `localStorage` del navegador y se borra tras 30 min de inactividad (configurable). Si se activa
Gemini, solo se envían las respuestas de la conversación, nunca el nombre ni la edad.

**Voz:** usa la Web Speech API del navegador (gratuita). Nuestro servidor solo recibe el texto reconocido, pero
en Chrome el reconocimiento de voz lo procesa Google. En navegadores sin soporte (p. ej. Firefox) el micrófono
no aparece y se conversa por texto. Las respuestas se leen en voz alta solo si el estudiante habló (🔊 lo apaga).

## Despliegue (un solo servicio)

- Build (necesita Python y Node 22+): `pip install -r backend/requirements.txt && npm --prefix frontend ci && npm --prefix frontend run build`
- Start: `gunicorn --chdir backend app:app`
- Variables: `ADMIN_TOKEN`, y `DATA_DIR` apuntando a un disco persistente. Sin disco persistente, los datos
  cargados se pierden en cada reinicio: exporta el CSV desde `/admin` y vuelve a subirlo.
