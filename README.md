# mi-vibe 🧭

Monorepo de **Camino Real**: orientador vocacional para estudiantes de 4.° y 5.° de secundaria
(15-17 años) en Perú.

> **Camino Real te ayuda a entender por qué una carrera encaja contigo, y a explicárselo a tu familia.**

El estudiante conversa, ve **por qué** se le recomienda cada camino con sus propias palabras y prepara
la conversación con su familia en el **Modo sobremesa**. La IA (Gemini) escucha y explica; el motor
determinista decide **solo** con los datos cargados (`manantial-carreras.csv` y `manantial-perfiles.csv`).

```
mi-vibe/
├── backend/          Flask: API, motor de recomendación, chatbot, Gemini (opcional)
│   ├── app.py            API + sirve el build del frontend en producción
│   ├── chatbot_engine.py conversación, espejo, favorito, modo sobremesa, guía familiar
│   ├── recommendation_engine.py  puntaje, evidencia «por lo que dijiste», presupuesto
│   ├── csv_loader.py · schema.py · taxonomy.py · llm.py · storage.py · textutil.py
│   ├── data/             JSON cargados desde /admin (ignorados por git: config.json lleva la API key)
│   └── tests/            pytest
├── frontend/         Angular 22 + Tailwind 4 (PWA, modo oscuro)
│   └── src/app/          pages/chat (estudiante) · pages/admin (equipo) · components · services
├── docs/             requisitos, diseño, specs «versión ganadora» (spec-req, spec-ui-ux)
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

1. Sofía (16) conversa: «me gusta ver videos, dibujar y crear cosas en la computadora», «diseñar logos y
   editar videos para redes», «Arte y Cultura, Comunicación» y «cuando diseñé el afiche del colegio.
   Mis papás piensan que el diseño no da trabajo estable».
2. **El espejo**: «Cuando dijiste “…”, entendí: …». Confirma y elige «Hasta S/ 1000».
3. **3 caminos con su porqué** («💬 Por lo que dijiste»). ☆ «Es mi favorito» en **Diseño Gráfico**
   y escribe por qué: «quiero crear marcas que la gente recuerde».
4. **Modo sobremesa** → se le pasa el celular a un juez: «Usted es el papá de Sofía». Marca **Papá**,
   **Que no consiga trabajo**, **Que demore muchos años** y **Hasta S/ 600**.
5. Aparece **Sofía quiere / Papá teme / Los datos dicen** y **🤝 Un camino que respeta a los dos**:
   Marketing Digital y Publicidad (misma área, 3 años, desde S/ 350).
6. «Guardar como guía familiar».

Usa exactamente esas respuestas: con solo «Hasta S/ 600», Diseño Gráfico ya entra en el presupuesto y no
aparece la alternativa.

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
Gemini, solo se envían las respuestas sobre intereses, nunca el nombre ni la edad.

## Despliegue (un solo servicio)

- Build (necesita Python y Node 22+): `pip install -r backend/requirements.txt && npm --prefix frontend ci && npm --prefix frontend run build`
- Start: `gunicorn --chdir backend app:app`
- Variables: `ADMIN_TOKEN`, y `DATA_DIR` apuntando a un disco persistente. Sin disco persistente, los datos
  cargados se pierden en cada reinicio: exporta el CSV desde `/admin` y vuelve a subirlo.
