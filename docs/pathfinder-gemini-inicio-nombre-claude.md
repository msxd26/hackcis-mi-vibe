# PathFinder — revisar Gemini y el reconocimiento del nombre al inicio

## Instrucción para Claude

Revisa el flujo inicial del chat de **PathFinder** y corrige el problema de manejo del nombre descrito aquí. Primero inspecciona el repositorio, identifica el flujo real y luego implementa una solución mínima y comprobable. **No asumas que el problema es del modelo ni te limites a cambiar el prompt.**

## Problema observado

Al comenzar el chat, el usuario indica su nombre, pero PathFinder vuelve a preguntarlo o lo interpreta mal. Si el nombre aparece dentro de una frase, a veces toma la primera palabra de toda la frase como si fuera el nombre. En turnos posteriores se percibe que Gemini sí está procesando la conversación, por lo que sospechamos que el primer turno podría seguir una ruta de reglas distinta; esto debe comprobarse en el código y con pruebas.

## Objetivo

Averigua qué componente procesa el primer turno (reglas locales, Gemini u otro flujo), por qué se pierde o extrae mal el nombre y corrige el origen del problema. El chat debe reconocer un nombre dicho de forma clara, conservarlo durante la conversación y no adivinarlo a partir de una palabra cualquiera.

## Diagnóstico que debes realizar

1. Traza el primer mensaje desde la UI hasta la respuesta: inicialización de sesión, endpoint, selección de proveedor/modelo, reglas de bienvenida, extracción de entidades o campos de perfil, persistencia del estado y siguiente pregunta.
2. Compara el tratamiento de un turno inicial y uno posterior con entradas sintéticas equivalentes. Confirma si usan proveedores, prompts, extractores o reglas diferentes.
3. Revisa si hay una heurística como “tomar la primera palabra”, un parser demasiado estricto, una pregunta fija que ignora el perfil, un estado de sesión que no se guarda o un fallback silencioso a reglas.
4. Verifica si el proveedor Gemini está configurado y se invoca cuando corresponde, sin asumir que toda la conversación deba depender de él. Si el primer turno debe ser determinista por diseño, conserva ese diseño y corrige el manejo local del nombre.
5. Comprueba que el nombre capturado se escribe en el campo correcto y persiste al avanzar de turno, refrescar o cambiar de modo, de acuerdo con el comportamiento previsto por la app.
6. Añade diagnóstico técnico seguro para diferenciar proveedor y etapa del flujo, duración y motivo de fallback. **No registres el texto del usuario, nombres, transcripciones, claves ni datos identificables.**

## Comportamiento esperado

- Reconoce nombres solo cuando haya una señal clara de que el usuario está diciendo su nombre, respetando el formato y las reglas de captura ya existentes en el proyecto.
- Maneja frases naturales como “Me llamo Rodrigo”, “Hola, soy Rodrigo” o “Mi nombre es Rodrigo Quispe” sin tomar “Hola” o “Mi” como el nombre.
- Respeta nombres compuestos, guiones, tildes y mayúsculas/minúsculas. No trunques el nombre si el producto admite más de una palabra.
- No interpretes como nombre la primera palabra de frases no identificativas, como “Hola, tengo una duda” o “Soy de Arequipa”.
- Si la frase es ambigua o no contiene un nombre claro, pregunta de forma breve y amable; no adivines.
- Si el usuario ya dio y confirmó su nombre, consérvalo y no vuelvas a pedirlo salvo que el usuario solicite cambiarlo o exista una razón clara para confirmar.
- No sobrescribas un nombre confirmado con una extracción incierta de un turno posterior.
- Si el flujo inicial usa reglas mientras Gemini no está disponible, el comportamiento de captura y persistencia del nombre debe seguir siendo correcto y el fallback no debe presentarse internamente como una respuesta de Gemini.

## Privacidad

El producto está dirigido a estudiantes de secundaria. No envíes el nombre ni otros datos identificables de menores a Gemini. Si la arquitectura necesita información del perfil para generar una respuesta, minimiza o elimina los identificadores antes de construir la solicitud. Usa nombres sintéticos en pruebas; no uses datos reales. No expongas credenciales ni contenido de conversaciones en logs.

## Pruebas necesarias

Añade o ajusta pruebas automatizadas, sin depender de una llamada real a Gemini, que verifiquen:

- “Me llamo Rodrigo” y “Hola, soy Rodrigo” guardan el nombre esperado, no la primera palabra de la frase.
- “Mi nombre es Rodrigo Quispe” conserva correctamente el nombre compuesto si ese formato es compatible con el campo actual.
- “Hola, tengo una duda” no guarda “Hola” como nombre.
- “Soy de Arequipa” no guarda “Arequipa” como nombre.
- Una entrada ambigua genera una aclaración, en vez de adivinar.
- Un nombre ya confirmado se conserva y no se vuelve a preguntar en el siguiente turno.
- El mismo resultado de captura y persistencia se mantiene cuando Gemini responde, cuando se usa el flujo de reglas y cuando Gemini falla.
- La solicitud saliente a Gemini no incluye el nombre ni datos identificables de menores.
- La interfaz muestra la pregunta de nombre solo cuando realmente falta el dato, no en todos los inicios por defecto.

## Límites de implementación

- Mantén el fallback determinista y el contrato actual del chat.
- No fuerces el uso de Gemini en el primer turno si la arquitectura no lo requiere; corrige la causa demostrada y mantén coherencia entre la ruta inicial y las siguientes.
- No cambies el recomendador, el catálogo ni otros flujos ajenos a este problema.
- No aumentes timeouts como sustituto de un diagnóstico de enrutamiento o estado.
- Sigue las convenciones, librerías y pruebas existentes; evita introducir dependencias innecesarias.

## Forma de trabajo y entrega

1. Resume la causa raíz confirmada y qué evidencia del código o pruebas la demuestra.
2. Implementa el arreglo y las pruebas mínimas necesarias.
3. Revisa el diff para descartar cambios no relacionados y posibles filtraciones de datos sensibles.
4. Ejecuta pruebas, lint y build disponibles. En la respuesta final indica qué ejecutaste realmente, qué pasó, qué archivos cambiaste y si queda alguna validación manual pendiente. No afirmes que una prueba pasó si no la ejecutaste.
