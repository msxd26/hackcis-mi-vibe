# PathFinder: revisar y corregir el timeout de Gemini

Actúa como ingeniero/a senior de software. Revisa el repositorio de **PathFinder** y corrige el problema de integración con Gemini descrito abajo. No asumas el framework ni inventes archivos: primero inspecciona el código y sigue los patrones existentes.

## Problema observado

Al habilitar Gemini, el chatbot parece esperar más de lo previsto y termina continuando con reglas. La ruta local `/api/chat` registra HTTP 200, pero el log de Gemini informa un timeout de lectura. El panel indica que Gemini tardó más de 7 segundos.

```text
[api] Gemini no disponible: The read operation timed out
[api] 127.0.0.1 - - [01/Dec/2026 22:20:01] "POST /api/chat HTTP/1.1" 200 -
[api] 127.0.0.1 - - [01/Dec/2026 22:20:05] "GET /api/admin/schema HTTP/1.1" 200 -
[api] 127.0.0.1 - - [01/Dec/2026 22:20:05] "GET /api/admin/status HTTP/1.1" 200 -

Gemini falla — el chatbot usa reglas
Probar conexión con Gemini
Gemini tardó más de 7 s; el chat siguió con reglas.
Última llamada: 2026-12-01 22:20:01 · modelo gemini-3.8-flash · elegir siguiente pregunta
```

## Objetivo

Identifica la causa concreta y realiza una corrección pequeña, robusta y comprobable. **No elimines Gemini ni el fallback determinista.** El recorrido del chat debe completarse aunque Gemini esté caído, lento o mal configurado. Un HTTP 200 de `/api/chat` podría ser una respuesta de fallback; comprueba que el cliente reciba un resultado válido y que la UI comunique correctamente qué modo se usó.

## Alcance de la revisión

1. Traza el flujo completo: UI → `POST /api/chat` → selección de proveedor/modelo → llamada Gemini → normalización de respuesta → fallback por reglas → respuesta de la UI. Localiza dónde se fijan los límites de tiempo y de dónde sale el umbral de 7 s.
2. Distingue entre el timeout de lectura de la llamada a Gemini, el timeout total del endpoint y cualquier timeout/cancelación de la UI. Comprueba si un timeout del cliente cancela realmente la operación del servidor; evita trabajo duplicado o llamadas que sigan ejecutándose sin control.
3. Verifica que el identificador de modelo configurado (`gemini-3.8-flash`) sea válido para la versión del SDK/API y la configuración presentes en este repositorio. No lo cambies por conjetura: si está obsoleto o no es compatible, documenta la evidencia y usa una alternativa soportada por el proyecto.
4. Revisa la configuración de credenciales y endpoint sin imprimir ni copiar secretos. No pidas, agregues ni expongas claves en el código, logs, respuestas o pruebas.
5. Comprueba el contrato de respuesta del modo Gemini y del modo reglas. Maneja errores de red, timeout, respuesta vacía o inválida y configuración ausente de forma explícita, sin bloquear el chat.
6. Añade o ajusta pruebas automatizadas usando mocks/fakes; no dependas de una llamada real a Gemini para que la suite pase.

## Requisitos para la solución

- Mantén el recomendador/flujo determinista actual como fallback funcional.
- Define límites de tiempo coherentes y configurables, con un plazo total que no haga que la UI espere indefinidamente. No “soluciones” el problema únicamente aumentando el timeout.
- Si hay reintentos, que sean pocos, acotados y con espera breve; no reintentes errores no recuperables ni crees una cadena de espera que supere el plazo total.
- Devuelve una respuesta con el mismo esquema que ya espera el cliente, tanto con Gemini como con reglas. Conserva el historial/progreso de la conversación cuando ocurra el fallback.
- La UI debe dejar de cargar siempre, mostrar un estado entendible y permitir continuar con reglas. Evita declarar éxito de Gemini si se respondió con fallback.
- Mejora los logs para identificar etapa, duración y causa del fallback, sin registrar API keys ni datos personales o contenido sensible de estudiantes.
- No envíes nombre, edad u otros datos identificables de menores a Gemini. Respeta la arquitectura y las políticas de privacidad existentes; minimiza cualquier dato enviado al proveedor.
- No hagas cambios de producto no relacionados, no despliegues y no alteres datos reales.

## Pruebas y criterios de aceptación

Añade o actualiza pruebas que cubran como mínimo:

- Gemini responde correctamente antes del límite → se devuelve la respuesta esperada.
- Gemini lanza timeout o falla la red → `/api/chat` completa con reglas, conserva el progreso y la UI sale del estado de carga.
- Gemini devuelve contenido vacío o incompatible → fallback seguro, sin error no controlado.
- Gemini no está configurado o el modelo no es válido → modo de reglas funcional y estado de diagnóstico preciso.
- El test de conexión de administración distingue éxito, timeout y configuración inválida, con límites finitos.
- El tiempo total de espera queda dentro del presupuesto configurado; no hay reintentos ilimitados ni llamadas duplicadas.

Ejecuta las pruebas pertinentes y el lint/typecheck disponible. No afirmes que una prueba pasó si no la ejecutaste. Si para validar la integración real hace falta acceso a Gemini, indícalo como prueba manual pendiente; no solicites ni muestres la clave.

## Forma de trabajo

1. Resume brevemente qué encontraste antes de editar.
2. Implementa el arreglo y las pruebas mínimas necesarias.
3. Revisa el diff para descartar cambios ajenos al problema.
4. En tu respuesta final incluye: causa raíz (o qué falta para confirmarla), archivos modificados, comportamiento corregido, pruebas ejecutadas y cualquier verificación manual pendiente.

Si la evidencia no permite confirmar la causa, no inventes una: deja el diagnóstico explícito y corrige únicamente lo que puedas demostrar.
