# PathFinder — auditoría, plan e implementación de mejoras UI/UX

## Prompt para Bob

Actúa como diseñador/a de producto senior con experiencia en UX research, diseño de interfaces accesibles y frontend. Analiza la experiencia actual de **PathFinder**, define un plan priorizado y luego **ejecuta las mejoras de UI/UX** en el proyecto. No te detengas en recomendaciones o mockups: implementa los cambios que puedas validar en el código existente.

## Contexto y objetivo del producto

PathFinder es una herramienta de orientación vocacional para estudiantes de secundaria —principalmente de 15 a 17 años— y sus familias. Guía una conversación por texto o voz para reconocer intereses, fortalezas y preferencias; muestra un resumen que el estudiante puede corregir; y propone tres caminos de estudio comparables a partir del catálogo disponible.

La experiencia debe ayudar al estudiante a entender por qué una opción podría encajar, revisar requisitos, duración, costo referencial y posibles salidas laborales, y decidir qué investigar después. **PathFinder orienta: no elige una carrera por el estudiante ni presenta una sugerencia como decisión definitiva.**

Antes de cambiar nada, revisa el repositorio y el estado actual. Los problemas siguientes ya se reportaron, pero confirma cuáles siguen presentes; no supongas que prompts o cambios anteriores ya se implementaron:

- Al inicio del chat, el usuario puede indicar su nombre y la aplicación vuelve a preguntarlo o toma la primera palabra de una frase como nombre.
- En modo audio, una pausa de varios segundos puede terminar o cortar la intervención sin que el usuario haya terminado.
- La parte de recomendaciones dentro del chat es confusa y difícil de recorrer para un usuario nuevo.
- Se reportaron textos de acción ambiguos como “Ya muéstrame lo que descubriste” y “Cómo sería mi vida aquí”.
- Gemini puede tardar o fallar y el chat puede continuar con reglas; debe comprobarse que el estado visible no confunda al estudiante ni bloquee el flujo.
- Se reportaron respuestas de Gemini fuera del propósito de PathFinder; cualquier redirección o mensaje de límite debe ser claro, amable y seguro.

## Fase 1 — Auditoría de la experiencia actual

Explora la aplicación como si fueras un estudiante que la usa por primera vez, en móvil y escritorio. Recorre el flujo completo: inicio, consentimiento o límites, conversación por texto, modo audio, resumen de perfil, corrección del resumen, recomendaciones, detalle, comparación y siguiente paso. Revisa también estados de carga, error, fallback, permisos de micrófono y navegación hacia atrás.

Evalúa, como mínimo:

- ¿Se entiende qué hace PathFinder, para quién es y qué ocurrirá a continuación?
- ¿Cada pregunta y acción es breve, clara y apropiada para un adolescente, sin tono infantil ni jerga innecesaria?
- ¿Es evidente cuándo la app escucha, graba, procesa, responde o usa el modo de reglas?
- ¿El estudiante controla cuándo termina su intervención de audio, sin que el silencio la envíe o la corte automáticamente?
- ¿Se conserva el contexto y el progreso al volver, corregir una respuesta o reintentar?
- ¿Se entiende qué son las tres opciones, por qué aparecen y cómo abrir, comparar y volver de sus detalles?
- ¿La jerarquía visual evita paredes de texto, acciones ambiguas y sobrecarga de información?
- ¿Se distingue claramente la información del catálogo de las interpretaciones de la aplicación?
- ¿Se comunican de forma honesta los fallos y límites sin mostrar errores técnicos ni culpar al usuario?
- ¿La interfaz funciona con teclado, lector de pantalla, ampliación de texto y distintos tamaños de pantalla?

Entrega primero un diagnóstico conciso con problemas observados, impacto en el usuario, evidencia (pantallas, componentes o pasos reproducibles) y prioridad. No atribuyas a UI un problema que en realidad sea de estado, proveedor o lógica: identifica la capa responsable.

## Fase 2 — Plan priorizado

Después de la auditoría, define un plan breve por prioridad (alta, media y baja). Prioriza problemas que bloquean la comprensión, la confianza o la continuidad del recorrido. Separa:

1. mejoras de interfaz y contenido que puedas implementar directamente;
2. errores de lógica o backend que afecten la experiencia y requieran corrección mínima;
3. problemas que dependan de información, diseño o decisiones que el repositorio no permita confirmar.

No te detengas esperando aprobación: documenta el plan y ejecuta en esta misma tarea las mejoras de alto impacto que sean seguras, acotadas y comprobables. No inventes funcionalidades para hacer que la interfaz parezca más completa.

## Fase 3 — Principios para la mejora

Aplica buenas prácticas actuales de diseño de producto, con énfasis en:

- diseño centrado en las tareas y el lenguaje de estudiantes reales;
- jerarquía clara, consistencia, reconocimiento antes que memorización y retroalimentación visible;
- reducción de carga cognitiva y revelación progresiva de detalles;
- acciones principales descriptivas y navegación predecible;
- estados vacíos, de carga, éxito, error y recuperación comprensibles;
- enfoque mobile-first, diseño responsive y componentes reutilizables;
- accesibilidad conforme a WCAG 2.2 AA en lo aplicable: contraste, controles con etiquetas accesibles, foco visible, navegación por teclado, estados que no dependan solo del color, texto ampliable y movimiento reducido;
- objetivos táctiles cómodos y contenido legible en móvil.

Mantén el sistema visual existente si funciona. Mejora de forma coherente; no cambies de framework, no añadas dependencias innecesarias y evita un rediseño estético que no resuelva tareas concretas.

## Flujos y requisitos importantes

### Conversación y nombre

- Solicita el nombre solo si realmente falta y no lo repitas si ya está guardado.
- No tomes la primera palabra de una frase como nombre. Reconoce el nombre a partir de expresiones claras; ante ambigüedad, pide una aclaración amable.
- Comprueba que el nombre y el resto del progreso se conserven entre turnos y reintentos.

### Modo audio

- Una pausa normal no debe finalizar ni enviar la intervención automáticamente.
- Ofrece un control visible para que el usuario indique cuándo terminó, con texto que describa la acción real.
- Diferencia claramente grabando, procesando, listo y error; permite cancelar/reintentar y conserva la conversación.
- Si falla el micrófono o la transcripción, ofrece una alternativa comprensible, como responder por texto.

### Recomendaciones

- Presenta la sección con un título directo como “Opciones para explorar” y explica brevemente que son posibilidades, no una decisión final.
- Organiza hasta tres opciones de forma fácil de escanear. Para cada una, muestra primero el nombre y una razón breve conectada con señales concretas del perfil; deja los detalles secundarios para una vista fácil de abrir y cerrar.
- Usa acciones literales y consistentes, por ejemplo “Ver detalles de esta opción”, “Comparar opciones” y “Volver a las opciones”, únicamente si describen funciones existentes.
- Haz clara la navegación entre perfil, recomendaciones y detalles. En móvil, evita obligar a leer tablas anchas o depender de carruseles poco evidentes.
- Conserva una forma fácil de corregir el perfil y volver a explorar sin perder progreso.

### Confianza, datos y Gemini

- Usa únicamente la información presente en el catálogo. No inventes requisitos, instituciones, sedes, disponibilidad local, becas, salarios, inserción laboral ni garantías de empleo.
- Muestra costos como referenciales. Si el catálogo usa S/ 0 para una oferta pública, no implica que no existan otros gastos.
- No agregues puntajes que aparenten precisión científica. Explica la recomendación como interpretación, no como diagnóstico.
- El proyecto está dirigido a menores: no envíes nombres, edades u otros identificadores a Gemini, y no expongas conversaciones, credenciales, prompts internos ni detalles de administración en la interfaz o logs.
- Si Gemini falla y se usa el modo de reglas, el usuario debe poder continuar; el estado debe ser honesto y claro, sin presentar el fallback como una respuesta generada por Gemini.
- Si una consulta no corresponde a orientación vocacional o al funcionamiento del producto, responde con una redirección breve y amable hacia el propósito de PathFinder, sin dar una respuesta sustantiva fuera de tema.

## Implementación y validación

- Reutiliza componentes y patrones existentes siempre que sea posible.
- No cambies el algoritmo de recomendación ni el contenido del catálogo salvo que sea indispensable para resolver un problema identificado; documenta cualquier excepción.
- Corrige la capa responsable. No intentes resolver bugs de lógica cambiando solo los textos de la interfaz.
- Añade o actualiza pruebas para las interacciones modificadas: captura y persistencia del nombre, pausa y cierre manual de audio, navegación de recomendaciones, estados de error y fallback.
- Ejecuta las pruebas, lint y build disponibles. Comprueba los flujos en móvil y escritorio; si es posible, usa capturas para revisar la interfaz final.
- Revisa el diff y elimina cambios ajenos al objetivo. No despliegues ni alteres datos reales.

## Criterios de aceptación

- Un estudiante nuevo entiende qué ofrece PathFinder y qué puede hacer en cada pantalla.
- El nombre no se solicita repetidamente ni se extrae de una palabra arbitraria.
- El audio no se corta por silencio y el usuario controla cuándo terminar.
- Las recomendaciones se entienden, se pueden explorar y comparar, y no se confunden con una decisión o garantía.
- El flujo se recupera de fallos sin perder el progreso ni dejar al usuario bloqueado.
- Los cambios respetan accesibilidad, privacidad y fidelidad al catálogo.
- En tu informe final, incluye el diagnóstico, el plan priorizado, qué implementaste, los archivos modificados, las pruebas realmente ejecutadas y cualquier asunto pendiente. No declares como resuelto nada que no hayas podido verificar.
