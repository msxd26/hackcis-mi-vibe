# PathFinder — mejora de audio y recomendaciones en el chat

## Instrucción para Claude

Trabaja en el repositorio existente de **PathFinder**. Inspecciona primero el flujo actual del chat, la captura de audio, la transcripción y la presentación de recomendaciones. Luego implementa una mejora de UI/UX siguiendo los componentes y convenciones del proyecto. **No te limites a proponer ideas: realiza los cambios en el código y verifica que funcionen.**

PathFinder orienta a estudiantes de secundaria y sus familias. La conversación ayuda a reconocer intereses y fortalezas, y luego presenta tres opciones de estudio para explorar. La herramienta orienta; no debe decidir por el estudiante.

## 1. Audio: el usuario decide cuándo terminó

Actualmente, una pausa de unos segundos puede hacer que el sistema dé por terminada la intervención y corte algo que el estudiante todavía estaba contando. Cambia el comportamiento para que el silencio **no finalice ni envíe automáticamente** la respuesta.

- Mantén la grabación activa aunque haya pausas normales mientras el usuario piensa o habla.
- Añade un control visible y fácil de entender que permita finalizar la intervención cuando la persona quiera, por ejemplo **“Terminé”** o **“Terminar y continuar”**. El texto debe coincidir con la acción real.
- El fin de voz/silencio puede servir para actualizar una transcripción provisional, pero nunca debe cerrar, enviar o descartar por sí solo la intervención.
- Evita enviar dos veces la misma grabación si se pulsa varias veces o si hay una respuesta lenta.
- Muestra estados claros y distintos: listo para grabar, grabando/escuchando, procesando y error. Indica al usuario que puede tomarse su tiempo.
- Permite cancelar y volver a grabar sin perder el resto de la conversación. Si el sistema ya tiene vista previa de transcripción, permite revisarla y corregirla antes de continuar, sin añadir pasos innecesarios.
- Si la persona deniega el permiso del micrófono, pierde el dispositivo o falla la transcripción, explícale qué pasó en lenguaje simple y ofrece una alternativa clara, como responder por texto o volver a intentar.
- Si hay un límite técnico de duración, comunícalo de manera visible y segura; no uses un corte silencioso por inactividad.
- Implementa los controles con accesibilidad de teclado, lector de pantalla y estados de foco apropiados. En móvil, que sean fáciles de tocar.

Revisa específicamente si el frontend, el reconocimiento de voz o el servidor finalizan el turno por detección de silencio. Corrige el punto que realmente provoca el corte; no basta con cambiar la etiqueta del botón.

## 2. Recomendaciones de carreras dentro del chat

Reorganiza esta parte para que un adolescente que usa la app por primera vez entienda rápidamente qué está viendo, por qué se le muestran esas opciones y qué puede hacer después.

- Presenta la sección con un encabezado directo, por ejemplo **“Opciones para explorar”**, y una frase breve que aclare que son posibilidades, no una elección definitiva.
- Evita soltar las recomendaciones como un bloque largo de texto del asistente. Usa componentes visuales que se puedan recorrer y escanear fácilmente en móvil; prioriza una lista vertical clara frente a controles cuyo uso no sea evidente.
- Muestra hasta las tres opciones previstas por el producto de una manera ordenada. Cada tarjeta debe distinguir con claridad el nombre de la carrera/programa y un resumen corto de por qué podría encajar, usando señales concretas que el estudiante compartió.
- Deja los detalles secundarios para una vista expandible o una pantalla de detalle fácil de abrir y cerrar. Si existe comparación, haz evidente cómo seleccionar opciones, cómo volver a la lista y qué se está comparando. No añadas una función que el producto no soporte todavía.
- Usa acciones descriptivas y consistentes, por ejemplo **“Ver detalles de esta opción”**, **“Comparar opciones”** o **“Volver a las opciones”**, según la acción implementada. No uses botones metafóricos o ambiguos.
- Revisa y elimina, si siguen apareciendo, los textos confusos **“Ya muéstrame lo que descubriste”** y **“Cómo sería mi vida aquí”**. Reemplázalos por etiquetas que expliquen literalmente qué ocurre al pulsarlas.
- Haz que la persona pueda volver a revisar su perfil y seguir explorando sin perder respuestas ni contexto. Indica claramente en qué parte del recorrido se encuentra y cuál es el siguiente paso.
- Mantén el tono cercano, respetuoso y apropiado para estudiantes de secundaria; no infantilices ni uses jerga vocacional sin explicar.

### Información y confianza

Usa solo los datos que ya existen en el catálogo del proyecto. Cuando estén disponibles, organiza los detalles para que sean fáciles de localizar: requisitos, duración, rango mensual referencial, posibles salidas laborales, ventajas y desafíos.

- Explica la compatibilidad como una interpretación basada en señales del perfil; no la presentes como un diagnóstico ni como una verdad científica.
- No inventes requisitos, instituciones, sedes, disponibilidad en la ciudad, becas, salarios, cifras de empleabilidad ni garantías de trabajo.
- Si un dato no está en la fuente, indícalo de forma sencilla o no lo muestres.
- Presenta los costos como referenciales. Si el catálogo muestra S/ 0 para una oferta pública, no implica que estudiar no tenga otros gastos.
- No añadas puntajes o rankings que sugieran una precisión que los datos no respaldan.

## 3. Criterios de UI/UX

- Diseña primero para móvil y comprueba también escritorio.
- Usa jerarquía visual clara, textos breves, espaciado consistente, contraste suficiente y componentes reutilizables del proyecto.
- Evita sobrecargar el chat, ocultar la acción principal, usar carruseles difíciles de descubrir o requerir desplazamiento horizontal para leer información esencial.
- Cuida accesibilidad: nombres accesibles de controles, foco visible, navegación con teclado, tamaño de texto legible y estados no comunicados solo por color.
- Respeta el estilo visual existente salvo que una inconsistencia concreta impida entender el flujo. No hagas un rediseño ajeno a estos problemas.

## 4. Límites técnicos y privacidad

- Conserva el progreso y el contrato actual del chat. No cambies la lógica de recomendación, el catálogo ni el comportamiento de Gemini, excepto si un cambio de UI requiere una modificación mínima y justificada.
- No envíes nombre, edad ni otros datos identificables de menores a Gemini. No registres claves, audio, transcripciones sensibles ni datos personales en logs.
- No guardes audio más tiempo del que ya requiera la funcionalidad existente. No despliegues ni alteres datos reales.
- Sigue las tecnologías, convenciones y dependencias ya presentes; evita agregar dependencias si no son necesarias.

## 5. Forma de trabajo y verificación

1. Identifica los componentes y estados que controlan grabación, silencio, transcripción, envío y renderizado de recomendaciones.
2. Resume brevemente el problema técnico que encontraste y el plan antes de modificar el flujo.
3. Implementa los cambios mínimos necesarios en frontend y, solo si hace falta, en la lógica asociada.
4. Añade o actualiza pruebas para verificar al menos:
   - una pausa durante la grabación no termina ni envía la respuesta;
   - el usuario puede finalizarla explícitamente y la respuesta se procesa una sola vez;
   - cancelar, volver a grabar, permiso denegado y error de transcripción tienen estados recuperables;
   - las recomendaciones y sus detalles se entienden y se pueden recorrer sin perder el contexto;
   - no quedan los textos ambiguos indicados arriba en el flujo afectado.
5. Ejecuta las pruebas, lint y build disponibles. Si puedes, revisa la interfaz en tamaños móvil y escritorio.
6. Revisa el diff para asegurar que no haya cambios ajenos al pedido.

## Criterios de aceptación

- Una pausa natural ya no corta ni envía automáticamente lo que el estudiante está contando.
- El usuario controla cuándo termina de hablar mediante una acción visible y comprensible.
- La interfaz explica qué está haciendo el micrófono y permite recuperarse de errores sin perder la conversación.
- Un estudiante nuevo entiende que está viendo opciones de estudio, por qué aparecen y cómo consultar o comparar sus detalles.
- Navegar entre perfil, recomendaciones y detalles es fácil, especialmente en móvil.
- La información de las opciones es fiel al catálogo y no se presenta como una decisión o garantía.
- En el resumen final, indica causa del corte automático, archivos modificados, pruebas realmente ejecutadas y cualquier validación pendiente. No afirmes que algo pasó si no lo comprobaste.
