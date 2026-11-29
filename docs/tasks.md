# Implementation Plan: Camino Real

## Overview

Camino Real es un orientador vocacional para estudiantes de secundaria (15-17 años) en Perú. Un chatbot identifica intereses y fortalezas y recomienda al menos 3 caminos con datos reales.

**Enfoque (ver "Decisiones de diseño" en design.md):**
- Un solo servicio **Flask** que sirve el frontend (HTML/CSS/JS vanilla), la API y el panel `/admin`
- Chatbot con **reglas** y **Gemini opcional**; el motor de recomendación es **determinista** sobre el CSV
- Estado del estudiante **solo en el navegador** (`localStorage`, vence a los 30 min)
- **Datos y configuración completados desde la web** (`/admin`): los CSV no están en el repositorio

Leyenda: `[x]` hecho y probado · `[~]` hecho pero falta verificar con datos o entorno reales · `[ ]` pendiente

## Tasks

- [x] 0. Datos: esquema y carga desde la web
  - [x] 0.1 Definir el esquema único de campos de carreras, perfiles y configuración (`src/backend/schema.py`)
    - Incluye los campos que pedían los requisitos y no estaban en el diseño: examen_admision, costos_adicionales, opcion_publica, becas, ejemplos_instituciones, insercion_laboral_meses, testimonio
    - _Requirements: 5.3, 5.4, 7.2, 7.3, 7.4, 10.1-10.4, 11.2_
  - [x] 0.2 Cargador CSV tolerante (`csv_loader.py`): `,` o `;`, BOM, alias de columnas, columnas extra conservadas, validación por fila
    - _Requirements: 10.1, 11.1_
  - [x] 0.3 Panel `/admin`: subir con validación previa, reemplazar o combinar por ID, exportar, formularios "Por completar", configuración y estado
    - _Requirements: 11.1-11.7_
  - [x] 0.4 Cargar los CSV reales: 40 carreras y 10 perfiles, sin errores
    - Se adaptó el esquema al formato real: alias `intereses_afines`, nuevo campo `cursos_relacionados`; perfiles con edad, ciudad, presupuesto, preferencia y preocupación (las notas se conservan como columnas extra)
    - Se dedujo de la misma fila: `examen_admision` (de requisitos), `costos_adicionales` (requisitos con "costo") y `opcion_publica` = Sí cuando la pensión mínima es 0
    - Se validó simulando los 10 perfiles reales contra las 40 carreras
  - [ ] 0.5 Completar desde `/admin` lo que el CSV no trae: becas (40), ejemplos de instituciones (40), inserción laboral (40), fortalezas relacionadas (40), costos adicionales (38), examen de admisión (10), opción pública (7), testimonios de perfiles (10, opcional) — *lo hace el equipo desde la web*

- [x] 1. Setup y estructura del proyecto
  - [x] 1.1 Estructura `src/backend`, `src/frontend`, `data/`, `tests/`
  - [x] 1.2 `.gitignore`, `README.md` y `requirements.txt`
  - [x] 1.3 Entorno virtual con Flask y pytest
  - [ ] 1.4 `git init` y primer commit (no hay repositorio todavía)

- [x] 2. Backend
  - [x] 2.1 Flask: `/health`, `/api/public-config`, `/api/chat`, `/api/recommendations`, `/api/carreras/{id}`, `/api/compare`, `/api/admin/*`, más estáticos
    - Sin `/api/session`: la sesión vive en el cliente (decisión D4)
    - _Requirements: 1.1-1.4, 9.1-9.4, 11_
  - [x] 2.2 Motor de recomendaciones (`recommendation_engine.py`): puntaje 0-100, umbrales configurables, filtro de presupuesto min/max, bonos por opción pública, beca o duración corta, mínimo 3 resultados, aviso de información insuficiente, `best_fit`
    - _Requirements: 3.1, 3.2, 3.4, 4.1, 4.2, 6.6, 7.4, 10.1_
  - [x] 2.3 Motor conversacional (`chatbot_engine.py`): 5 pasos, validación de nombre y edad, preguntas abiertas con ejemplos, repregunta, resumen y edición, presupuesto opcional, detalle, comparación, resumen familiar, volver atrás
    - _Requirements: 1.1-1.4, 2.1-2.7, 3.3, 4.3-4.5, 5.1-5.6, 6.1-6.6, 8.1-8.5, 9.3_
  - [x] 2.4 Apoyo emocional (Req 7): detecta presión familiar, miedo a elegir mal, preocupación económica, duración, retorno de inversión y región; valida la emoción y muestra un testimonio de perfiles
    - _Requirements: 7.1-7.5, 10.5_
  - [~] 2.5 Integración opcional con Gemini (`llm.py`): extracción de intereses y respuestas usando solo los datos de las carreras; nunca envía nombre ni edad
    - Pendiente: probar con una API key y un modelo reales, configurados en `/admin → Configuración`
  - [x] 2.6 Vocabulario de áreas y fortalezas (`taxonomy.py`) para texto libre sin IA

- [x] 3. Frontend
  - [~] 3.1 Chat responsive (mobile-first, modo oscuro), barra "Estás en: Paso X de 5", Atrás y Reiniciar
  - [~] 3.2 Tarjetas de recomendación con nivel de compatibilidad, razones y aviso de presupuesto
  - [~] 3.3 Detalle en 4 secciones; "Dato no disponible" cuando falta un campo
  - [~] 3.4 Comparación lado a lado con la columna "Mis prioridades" (deslizadores) y el mejor ajustado resaltado
  - [~] 3.5 Resumen familiar: copiar, imprimir o guardar como PDF, descargar .txt y compartir (en móviles)
  - [~] 3.6 Persistencia en `localStorage`, vencimiento por inactividad, aviso "Retomamos donde lo dejaste"
  - [~] 3.7 Errores de red y timeout con un banner "Reintentar" sin perder el progreso
    - **Pendiente para todo el bloque 3:** prueba manual en navegador (escritorio y celular). Las rutas responden 200, pero no se ejecutó el JS en un navegador.

- [ ] 4. Pruebas
  - [x] 4.1 Unitarias: cargador CSV, motor de recomendación, chatbot y API (28 pruebas con `pytest`)
  - [x] 4.2 Flujo completo de Sofía y escenario de Lucía (presupuesto y preocupación económica) automatizados
  - [ ] 4.3 Prueba manual de punta a punta con los 40 datos reales y los 3 escenarios de requirements.md
  - [ ] 4.4 Accesibilidad básica: navegación con teclado, contraste y Lighthouse en móvil

- [ ] 5. Despliegue
  - [ ] 5.1 Render (un solo servicio): build `pip install -r requirements.txt`, start `gunicorn --chdir src/backend app:app`
  - [ ] 5.2 Variables de entorno `ADMIN_TOKEN` y `DATA_DIR` (disco persistente); sin disco, volver a subir el CSV tras cada reinicio
  - [ ] 5.3 Cargar los datos en producción desde `/admin` y hacer una prueba de humo

- [ ] 6. Checkpoint MVP
  - Pruebas en verde, flujo completo en el celular con datos reales, demo con la persona Sofía

## Prioridad para la hackatón

| Prioridad | Tareas |
|---|---|
| P0 (demo) | 0.4, 0.5, 3.x verificación manual, 4.3, 5.1-5.3 |
| P1 | 2.5 Gemini con key real, 1.4 git |
| P2 | 4.4 accesibilidad, ajustes de tono y vocabulario de `taxonomy.py` según pruebas con estudiantes |

Fuera del MVP: geolocalización, PDF generado en el servidor, documentación OpenAPI, minificación (el bundle ya es pequeño).

## Notas

- Las decisiones abiertas (IA sí/no, filtro de presupuesto, umbrales) **no están fijadas en el código**: se cambian en `/admin → Configuración`
- Si los CSV reales usan otros nombres de columna, el panel los muestra como "no reconocidas". Se puede agregar el alias en `schema.py` o renombrar la columna en el CSV
- Si las recomendaciones salen pobres con los datos reales, lo más efectivo es completar `intereses_relacionados` y `fortalezas_relacionadas` en `/admin`

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["0.4", "1.4"] },
    { "id": 1, "tasks": ["0.5", "2.5", "3.x-verificación"] },
    { "id": 2, "tasks": ["4.3", "4.4"] },
    { "id": 3, "tasks": ["5.1", "5.2"] },
    { "id": 4, "tasks": ["5.3", "6"] }
  ]
}
```
