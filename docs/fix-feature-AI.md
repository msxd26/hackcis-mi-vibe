# Resolver el bloqueo del chat al usar Gemini en PathFinder

Actúa como ingeniero/a full-stack trabajando sobre el proyecto existente `hackcis-mi-vibe` (PathFinder). Tienes autorización para inspeccionar y modificar los archivos necesarios para corregir el problema, ejecutar pruebas y reportar los resultados.

Esta es una iteración del MVP: **no rehagas el proyecto ni refactorices partes que no estén relacionadas con el fallo**.

## Problema observado

- El chat funciona bien con el modo determinista basado en reglas.
- Gemini se puede configurar/conectar desde el proyecto.
- Sin embargo, al iniciar el chat con Gemini habilitado, la interfaz se queda cargando y finalmente muestra:

  > ⏱️ Tardó demasiado. Tu progreso está guardado. ¿Intentar de nuevo?

## Objetivo

Identifica la causa raíz y realiza los cambios mínimos necesarios para que:

1. El chat avance correctamente cuando Gemini responde.
2. Si Gemini falla, demora demasiado o devuelve una respuesta inválida, el estudiante pueda continuar con el modo determinista cuando sea seguro.
3. El indicador de carga siempre termine y el progreso se conserve.
4. Los reintentos no dupliquen mensajes ni dejen el chat en un estado inconsistente.

## Pasos de trabajo

1. Inspecciona el código y confirma el flujo y las rutas reales antes de editar.
2. Reproduce el problema si el entorno lo permite.
3. Sigue la petición de extremo a extremo:
   - inicio y estado de carga en la interfaz;
   - petición HTTP del frontend;
   - endpoint y lógica del backend;
   - decisión entre modo Gemini y modo de reglas;
   - llamada a Gemini;
   - interpretación de la respuesta y actualización del estado del chat.
4. Revisa específicamente:
   - en qué punto se hace la primera llamada a Gemini y si es imprescindible para iniciar;
   - modelo, endpoint, configuración y formato de solicitud y respuesta;
   - errores de autenticación, conectividad, configuración, respuesta inválida o límites del proveedor;
   - diferencias entre los timeouts del frontend, backend y llamada a Gemini;
   - manejo de excepciones y limpieza del estado de carga;
   - comportamiento de “Intentar de nuevo” y posible duplicación de turnos.
5. Una vez confirmada la causa, implementa la corrección mínima en el código existente. No te limites a redactar recomendaciones.
6. No aumentes el timeout como única solución: primero determina por qué vence.
7. No cambies funciones no relacionadas ni alteres el modo basado en reglas, salvo para implementar un fallback necesario.

## Seguridad y datos de prueba

- Usa solo perfiles y respuestas ficticias para reproducir y probar el problema.
- No imprimas, registres, copies ni incluyas claves de API en código, logs o el informe.
- No muevas la clave de Gemini al frontend ni la guardes en el repositorio.
- Usa la configuración segura que ya tenga el proyecto.
- Si falta una clave o acceso externo, no la solicites ni la inventes: continúa con pruebas locales o mocks y explica qué falta para validar una llamada real.

## Pruebas requeridas

Ejecuta las pruebas disponibles y, si hace falta, añade pruebas acotadas para estos casos:

1. Gemini habilitado con respuesta válida.
2. Gemini deshabilitado; el modo de reglas sigue funcionando.
3. Gemini con timeout o error del proveedor; el chat continúa con fallback cuando corresponde.
4. Gemini devuelve una respuesta inválida o inesperada.
5. Reintento después del timeout, sin duplicar mensajes.
6. El indicador de carga se limpia después de éxito, error y fallback.
7. El usuario puede continuar al siguiente paso del chat tras el fallback.

Distingue las pruebas con mocks de una prueba real contra Gemini. No afirmes que probaste una llamada real si no pudiste hacerla.

## Entrega final

Al terminar, responde en Markdown con:

- causa raíz confirmada;
- archivos modificados y resumen de los cambios;
- pruebas/comandos ejecutados y resultados;
- cualquier limitación que impida verificar una llamada real a Gemini;
- pasos concretos para probar manualmente el flujo en la app.

No declares el problema resuelto si el inicio del chat con Gemini y el fallback al modo de reglas no han sido verificados.