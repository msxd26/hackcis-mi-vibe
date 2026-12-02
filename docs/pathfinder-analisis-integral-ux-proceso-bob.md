# PathFinder — análisis integral de UX y propuesta de mejora

## Prompt para Bob

Actúa como especialista senior en UX de producto, diseño de conversaciones, accesibilidad y experiencias con IA. Haz un **análisis general de la experiencia actual de PathFinder** y presenta una propuesta de mejora priorizada y sustentada. En esta fase, entrega el diagnóstico y el plan; **no modifiques el código ni publiques cambios todavía**.

## Contexto del producto

PathFinder es una herramienta de orientación vocacional para estudiantes de secundaria, principalmente de 15 a 17 años, y sus familias. Debe acompañar al estudiante para que reconozca intereses, fortalezas y preferencias mediante una conversación; mostrarle un resumen corregible; y ayudarle a explorar y comparar tres caminos de estudio disponibles en el catálogo.

La finalidad es que el estudiante se conozca mejor, comprenda por qué algunas opciones podrían encajar y termine con algo concreto que investigar o conversar. PathFinder **orienta, no decide por el estudiante**. La IA debe acompañar la conversación de principio a fin y mantener continuidad entre sus etapas; las recomendaciones y los datos deben permanecer anclados a las fuentes reales del proyecto. Si la IA falla, el flujo debe poder continuar con un fallback seguro y sin fingir que Gemini respondió.

## Instrucciones de análisis

1. Revisa el material de producto disponible, el flujo actual de la aplicación, pantallas, componentes, copy, estados, datos y lógica relevante. Prueba el recorrido si puedes ejecutarlo.
2. Separa lo que observas directamente de tus hipótesis. No des por resueltos los problemas mencionados abajo: comprueba cuáles siguen presentes y muestra evidencia concreta (pantalla, texto, componente, paso reproducible o comportamiento).
3. Analiza el recorrido completo desde el inicio hasta el cierre: bienvenida, conversación, captura de señales, resumen del perfil, edición, recomendaciones, comparación, detalle de opciones y conversación con la familia.
4. Evalúa si la experiencia funciona para alguien que la usa por primera vez, especialmente un estudiante de secundaria. No asumas que un adolescente ya conoce conceptos vocacionales o entiende controles ambiguos.
5. No cambies código ni diseño en esta fase. Presenta una propuesta lo bastante específica para que el equipo pueda decidir e implementarla después.

## Problemas y preguntas que debes verificar

### 1. La IA durante todo el recorrido

Se percibe que al inicio el chat podría seguir reglas y que Gemini se nota recién después. Investiga cómo se enruta cada etapa y si existe un cambio abrupto de comportamiento o tono.

Propón cómo la IA puede acompañar de forma coherente desde el primer mensaje hasta el siguiente paso, incluyendo:

- hacer preguntas adaptativas y aclaraciones;
- reflejar lo que entendió y permitir correcciones;
- explicar la conexión entre señales del perfil y opciones;
- ayudar a explorar o comparar, sin inventar información;
- mantener el contexto sin repetir preguntas ni olvidar respuestas.

Distingue el papel de la IA del recomendador determinista y de los datos del catálogo. Define qué debe ocurrir cuando Gemini no esté disponible: continuidad, mensajes de estado honestos y fallback, sin que la experiencia se bloquee ni se atribuya a Gemini una respuesta de reglas.

### 2. Preguntas que permitan conocer al estudiante

Evalúa si las preguntas actuales recopilan señales útiles para formular recomendaciones, o si son genéricas, repetidas, dirigidas o difíciles de responder. Propón una estrategia conversacional que explore, cuando sea pertinente:

- actividades que disfruta y ejemplos concretos;
- intereses y temas que le dan curiosidad;
- fortalezas o cosas que otras personas suelen pedirle que haga, con ejemplos;
- preferencias sobre cómo le gusta aprender o trabajar;
- prioridades, motivaciones y aspectos que quiere evitar;
- restricciones prácticas solo cuando sean relevantes, explicando por qué se preguntan.

Sugiere preguntas naturales, de una en una, apropiadas para adolescentes. Evita convertir el chat en un formulario largo, pedir al estudiante que ya conozca la carrera que quiere o hacer preguntas que induzcan una respuesta. Cuando una respuesta no tenga suficiente detalle, plantea una pregunta de seguimiento amable. Explica qué señal busca cada pregunta y cómo podría influir en el perfil o en la exploración de opciones.

Define cómo el sistema evita saltar a recomendaciones con evidencia insuficiente y cómo presenta la incertidumbre. El estudiante debe poder corregir lo entendido antes de explorar opciones.

### 3. Conversación con la familia

La etapa “En familia” no se entiende claramente. Analiza qué comunica hoy, cuándo aparece y qué espera que haga el estudiante o su familia.

Propón una experiencia que deje claro:

- para qué sirve esta etapa y qué resultado concreto ofrece;
- si es opcional y cómo continuar sin participar en ese momento;
- quién usa la pantalla o realiza cada acción;
- cómo la familia puede escuchar, preguntar y apoyar sin reemplazar la voz ni la decisión del estudiante;
- cómo se puede retomar o compartir la información sin exponer datos innecesarios.

Sugiere copy claro para el título, la explicación, las acciones y el siguiente paso. No conviertas la etapa familiar en presión para elegir una carrera.

### 4. Control de audio y micrófono

El ícono del micrófono no se reconoce con facilidad y podría necesitar mayor contraste o un color distinto. Evalúa el control y su contexto completo; no propongas solo cambiar el color.

Recomienda cómo comunicar con claridad:

- que el usuario puede responder hablando;
- cuándo el micrófono está inactivo, escuchando, grabando o procesando;
- cómo finalizar la intervención manualmente, sin que una pausa de silencio corte o envíe lo que el estudiante dice;
- cómo cancelar, reintentar o pasar a texto si falla el permiso o la transcripción.

Propón etiqueta visible o ayuda breve junto al ícono, estados visuales distinguibles, contraste y tamaño táctil. El color debe complementar, no ser la única señal. Incluye teclado, foco visible y etiqueta accesible para lectores de pantalla.

### 5. Recomendaciones y detalles

Verifica que el estudiante entienda que son tres opciones posibles, por qué aparecen y qué puede hacer para ver detalles o compararlas. Revisa si las secciones “Ventajas y desafíos”, “Cómo suele ser el trabajo en esta área” y “Otras formas de llegar a [área]” parecen títulos, controles o acordeones. Propón una presentación inequívoca.

Revisa también textos ambiguos reportados como “Ya muéstrame lo que descubriste” y “Cómo sería mi vida aquí”, si todavía aparecen. Las acciones deben nombrar lo que ocurrirá al pulsarlas.

Todo dato sobre requisitos, duración, costo, institución o salidas laborales debe proceder del catálogo. No inventes disponibilidad local, becas, salarios, cifras de empleo ni garantías. Distingue datos referenciales de interpretaciones y no uses puntajes que aparenten certeza científica.

## Confianza, seguridad y accesibilidad

- El producto está dirigido a menores: no se deben enviar nombres, edades u otros identificadores a Gemini. Considera minimización de datos en toda la conversación.
- Evalúa cómo se gestionan consultas fuera del alcance de PathFinder y los intentos de hacer que Gemini ignore instrucciones o revele información interna. Propón una redirección breve y amable, sin responder sustantivamente sobre asuntos ajenos al producto.
- Evalúa fallos, tiempos de espera, errores de micrófono, carga, reintentos y recuperación; ningún estado debe dejar al estudiante atascado o hacerle perder progreso.
- Considera accesibilidad y uso móvil. Contrasta las propuestas con WCAG 2.2 AA en lo aplicable, en especial contraste, controles etiquetados, teclado, foco, tamaño de objetivos táctiles y estados que no dependan solo del color.

## Sustento de las recomendaciones

Cada propuesta debe conectar claramente:

1. **Evidencia del producto:** qué observaste en la pantalla, copy, flujo, código o datos.
2. **Problema e impacto:** qué puede no entender, no poder hacer o interpretar mal el estudiante.
3. **Principio o estándar:** qué principio de usabilidad, diseño conversacional o accesibilidad respalda el cambio.
4. **Cambio sugerido:** qué se modificaría concretamente y cómo se vería el flujo resultante.
5. **Prioridad y esfuerzo:** impacto esperado, esfuerzo aproximado, riesgo y dependencias.
6. **Validación:** cómo comprobar que la mejora funciona, con una tarea o prueba observable.

Cita fuentes actuales y confiables cuando uses estándares o principios externos; diferencia un requisito de accesibilidad de una recomendación de diseño. No inventes citas ni afirmes que una propuesta está validada por usuarios si no hay pruebas. Si no tienes acceso a una fuente o a una función de la app, indícalo como limitación.

## Entregables

Presenta el resultado en este orden:

1. **Resumen ejecutivo:** 3–5 hallazgos prioritarios.
2. **Mapa del flujo actual:** pasos, rol de la IA, rol de reglas/datos y puntos de confusión o ruptura.
3. **Tabla de hallazgos:** evidencia, problema, usuario afectado, impacto, prioridad y fuente/principio de sustento.
4. **Flujo objetivo propuesto:** paso a paso desde la bienvenida hasta la exploración y el siguiente paso, incluyendo el rol continuo de la IA y el fallback.
5. **Estrategia de conversación:** dimensiones que debe explorar, ejemplos de preguntas, señal buscada, posibles seguimientos y cómo el estudiante corrige lo entendido.
6. **Propuesta para la etapa familiar y el control de micrófono:** copy sugerido y comportamiento esperado.
7. **Plan priorizado:** mejoras rápidas, mejoras de mediano plazo, dependencias y riesgos.
8. **Plan de validación:** tareas de usabilidad y criterios observables para probar con estudiantes y, cuando corresponda, familias. No realices pruebas con menores sin las autorizaciones y salvaguardas adecuadas.
9. **Limitaciones y preguntas abiertas:** evidencia o decisiones que faltan, sin llenar vacíos con suposiciones.

Mantén la propuesta concreta, viable para el MVP y coherente con el objetivo de PathFinder. Prioriza que el estudiante comprenda, participe y conserve el control de sus decisiones antes que añadir funciones nuevas.
