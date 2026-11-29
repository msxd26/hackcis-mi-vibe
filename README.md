# Camino Real 🧭

Orientador vocacional para estudiantes de 4.° y 5.° de secundaria (15-17 años) en Perú.
Un chatbot conversa con el estudiante, detecta sus intereses y fortalezas y le recomienda
al menos 3 carreras o programas técnicos usando **solo** los datos cargados
(`manantial-carreras.csv` y `manantial-perfiles.csv`).

Especificación en [`docs/`](docs/): requisitos, diseño y plan de tareas.

## Inicio rápido

```bash
python -m venv venv
# Windows: venv\Scripts\activate   ·   Linux/Mac: source venv/bin/activate
pip install -r requirements.txt
python src/backend/app.py          # http://localhost:5000
python -m pytest                   # pruebas
```

| URL | Para quién |
|---|---|
| `http://localhost:5000/` | Estudiante (chatbot) |
| `http://localhost:5000/admin` | Equipo: carga y completa datos y configuración |

## Completar los datos desde la web (`/admin`)

Los CSV no vienen en el repositorio. Todo se carga y completa desde el panel:

1. **Carreras** → «Subir CSV» con `manantial-carreras.csv` (acepta `,` o `;`, UTF-8 o Excel).
   El panel avisa qué columnas no reconoce y qué filas tienen errores.
   Los campos que el CSV no trae (examen de admisión, becas, opción pública, otros gastos,
   ejemplos de instituciones, inserción laboral) quedan **resaltados como "Por completar"**
   y se editan en el formulario de cada carrera.
2. **Perfiles** → subir `manantial-perfiles.csv`. El chatbot usa los testimonios para normalizar
   la indecisión (Req 7.2).
3. **Configuración** → decisiones abiertas del diseño:
   - Usar IA (Gemini) o solo reglas · API key · nombre del modelo
   - Filtro de presupuesto contra pensión `min` (recomendado) o `max`
   - Umbrales de compatibilidad alta/media, cantidad de recomendaciones, rango de edad,
     minutos de sesión, texto de bienvenida, nota y preguntas del resumen familiar
4. **Estado** muestra la completitud por campo.

«Combinar por ID» al subir un CSV actualiza las filas sin borrar lo que ya se completó a mano.
«Exportar CSV» descarga los datos con todo lo completado.

Para proteger el panel en producción define la variable de entorno `ADMIN_TOKEN` y escríbelo en
el campo «Token admin» del panel.

## Estructura

```
src/backend/   app.py (Flask: API + estáticos) · chatbot_engine.py · recommendation_engine.py
               csv_loader.py · schema.py (campos editables) · taxonomy.py · llm.py · storage.py
src/frontend/  index.html + js/app.js (estudiante) · admin.html + js/admin.js · css/styles.css
data/          JSON generados desde /admin (ignorados por git)
tests/         pytest
```

## Privacidad

El servidor **no guarda datos del estudiante**: la conversación vive en el `localStorage` del
navegador y se borra tras 30 min de inactividad (configurable). Si se activa Gemini, solo se
envían las respuestas sobre intereses, nunca el nombre ni la edad.

## Despliegue (Render, plan gratuito)

Un solo servicio web: Flask sirve también el frontend, así que no hace falta CORS.

- Build: `pip install -r requirements.txt`
- Start: `gunicorn --chdir src/backend app:app`
- Variables: `ADMIN_TOKEN`, y `DATA_DIR` apuntando a un disco persistente. Sin disco persistente,
  los datos cargados se pierden en cada reinicio: en ese caso exporta el CSV desde `/admin` y vuelve a subirlo.
