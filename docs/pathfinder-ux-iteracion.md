# PathFinder: iteración UX/UI y storytelling

Respuesta a `docs/spec-mejora-ui-ux.md`. No se agregaron funcionalidades: se reordenó lo que ya existía
para que la experiencia sea **un viaje de descubrimiento** y no un conjunto de módulos.

## Diagnóstico (antes de esta iteración)

| # | Problema | Dónde estaba |
|---|---|---|
| 1 | Al pasar a resultados llegaban **~15 elementos a la vez**: 3 tarjetas cargadas, nota de presupuesto, un mensaje que explicaba la pantalla, 3 barras de influencias y el roadmap. | `run_recommendations` |
| 2 | Los **Momentos** (lo más emocional) iban al final, debajo de una lista de ✅ mezclada con preocupaciones 💭. | `discovery.component` |
| 3 | Justo después de «Sí, eso me representa» venía **«¿cuánto puede invertir tu familia?»**: un formulario en el pico emocional. | fase `ask_budget` |
| 4 | El detalle de un camino empezaba por **Requisitos y Costo**; no contaba cómo es la vida en ese camino. | `details-card` |
| 5 | **«Compartir con mi familia»** aparecía 3 veces y llevaba a destinos distintos. | resultados, roadmap, comparación |
| 6 | **Métricas que parecían un test**: barra «x de 10» de señales y porcentajes de influencias calculados contando palabras. | `signals-panel`, `influences` |
| 7 | Sobrecarga de emojis: ninguno destacaba. | toda la UI |
| 8 | El reporte familiar era un `<pre>` con «Descargar .txt»: se sentía como un PDF al final. | `family-summary` |
| 9 | No había un **hilo conductor**: la frase del estudiante quedaba escondida en «Ver lo que dijiste». | `rec-cards` |

## Principios

1. Una idea por mensaje y **un botón principal por paso**.
2. **Primero la historia, después la conclusión**: cada «por qué» empieza en algo que el estudiante vivió.
3. **Mostrar más solo si lo piden**: los datos duros se despliegan, no se muestran de entrada.
4. **El mismo Momento aparece en todo el recorrido**: descubrimiento → «Porque tú…» → guía familiar.
5. **Sin números sobre la persona**: frases sí, porcentajes no.

## Arquitectura en 4 actos (lo aplicado)

| Acto | Qué vive el estudiante | Botón principal / secundario |
|---|---|---|
| **1. Me escucha** | Bienvenida en 2 frases → nombre, edad → 4-7 preguntas adaptativas. Arriba, solo «Te escucho: creatividad, organizar…» (sin contador). | «Empezar a conversar» · «Ya, muéstrame lo que descubriste» |
| **2. Me descubro** | **Momentos que me ayudaron a entenderte**: aparecen uno a uno (y se leen en voz alta si habló por voz). Luego **Así te veo** y **¿De quién es la voz?** en una frase. Sin carreras, sin dinero y sin preocupaciones. | «Sí, ese soy yo» / «Quiero contarte algo más» · «No me representa» en cada rasgo |
| **3. Exploro** | **Caminos donde lo que eres encaja**: cada tarjeta empieza con «Porque tú…» y cita su frase. El detalle se cuenta como vida: **Cómo sería tu vida aquí** → **Lo que te va a pedir** → **Cómo llegar** → *Datos prácticos* (plegados). Comparar muestra solo «Ganas / Sacrificas»; la tabla queda plegada. | «Cómo sería mi vida aquí» / «☆ Me entusiasma» · «Comparar caminos» · «Conversar en casa» |
| **4. Converso en casa** | Favorito + su frase → presupuesto (opcional, ahora aquí) con aviso de si el favorito entra → Modo sobremesa o guía familiar en forma de carta → **Tu siguiente paso** (roadmap) para cerrar. | «Pásale el celular» / «Guía para mi familia» · «Compartir con mi familia» |

## Contexto de carreras sin hacer pesada la interfaz

- `discovery.career_life(c)` arma **Cómo sería tu vida aquí** con el día a día, qué problemas resuelve,
  quiénes lo disfrutan y dónde podría trabajar (`salidas_laborales`).
- Por defecto usa una orientación general por área (`VIDA`). Si el CSV trae la columna opcional
  **`dia_a_dia`** (alias `un_dia_tipico`, `que_haces`), manda ese dato.

## El momento WOW

La revelación de los Momentos: «Cuando organicé el campeonato del colegio… **Ahí vi liderazgo y organización**»,
uno por uno y leído en voz alta, seguido de «¿Te reconoces?». Después, el jurado ve que **esa misma frase**
justifica el camino («Porque tú…») y aparece en la guía familiar. Esa continuidad es lo que se recuerda.

## Qué se eliminó o se movió

- Barra y contador de señales → solo chips «Te escucho».
- Componente de influencias (3 barras con %) → una frase en el acto 2.
- Mensaje que explicaba cómo usar los resultados → la interfaz se explica sola.
- Pregunta de reflexión duplicada después del detalle → queda una sola dentro de la tarjeta.
- «Para conversar en casa» en cada tarjeta → la conversación vive en el acto 4.
- Roadmap y presupuesto dentro de los resultados → al acto 4.
- Preocupaciones dentro del descubrimiento → Modo sobremesa y guía familiar.
- Descarga .txt → Compartir / Copiar / Imprimir.
- Filas de datos de la comparación → plegadas.

## Textos

| Antes | Ahora |
|---|---|
| «Esto descubrimos sobre ti» | «Esto vi en ti, Sofía» / «Así te veo» |
| «Sí, eso me representa» · «No soy yo» | «Sí, ese soy yo» · «No me representa» |
| «Caminos compatibles» · «¿Por qué?» | «Caminos donde lo que eres encaja» · «Porque tú…» |
| «Ver más» | «Cómo sería mi vida aquí» |
| «Reality check» · «Career GPS» | «Lo que te va a pedir» · «Cómo llegar a…» |
| «Compartir con mi familia» (×3) | «Conversar en casa» (un solo destino) |
| «Reporte para mi familia» | «Guía para conversar en casa» |
| «🚀 Próximos pasos» | «Tu siguiente paso» |
