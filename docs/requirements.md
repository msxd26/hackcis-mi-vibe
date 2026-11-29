# Requirements Document

## Introduction

**Camino Real** es un orientador vocacional con IA que guía a estudiantes de secundaria (15-17 años) indecisos sobre su futuro académico y profesional. La herramienta normaliza el proceso de toma de decisiones mediante un chatbot conversacional que identifica fortalezas, intereses y valores del estudiante, luego recomienda al menos 3 caminos educativos (carreras universitarias o programas técnicos) con información clara y amigable.

El producto está diseñado para estudiantes y sus familias en Perú, considerando limitaciones de presupuesto y acceso geográfico. Utiliza datos de 40 carreras y programas técnicos, con un enfoque en accesibilidad, claridad y utilidad práctica.

## Glossary

- **Student**: Estudiante de 4.° o 5.° de secundaria (15-17 años) en proceso de decisión vocacional
- **Family**: Padres, madres o apoderados que acompañan al Student en su decisión
- **Camino**: Carrera universitaria o programa técnico recomendado al Student
- **Strength**: Capacidad natural o desarrollada del Student identificada por la herramienta
- **Interest**: Actividad o área que al Student le gusta explorar o desarrollar
- **Chatbot**: Interfaz conversacional con IA que guía al Student a través del proceso
- **Recommendation Engine**: Sistema que analiza datos del Student y de carreras para generar recomendaciones
- **Pathway**: Ruta educativa recomendada que incluye: requisitos, duración, costo estimado y salidas laborales
- **Region**: Ubicación geográfica del Student (ciudad/departamento) para filtrar carreras disponibles

## Requirements

### Requirement 1: User Onboarding and Profile Creation

**User Story:** Como estudiante, quiero comenzar una conversación con Camino Real de forma amigable y sin presión, para sentirme cómodo desde el inicio.

#### Acceptance Criteria

1. WHEN el Student accede al sistema por primera vez, THE Chatbot SHALL presentar una introducción breve en lenguaje amigable que explique el propósito del proceso
2. WHEN el Student decide comenzar, THE Chatbot SHALL preguntar nombre y edad para personalizar la conversación
3. IF el Student tiene menos de la edad mínima o más de la edad máxima configuradas (por defecto 15-17), THEN THE Chatbot SHALL informar que el sistema está diseñado para ese rango y ofrecer dos opciones: continuar de todos modos o ver consejos generales (anotar actividades que disfruta, conversar con profesionales, visitar ferias vocacionales, hablar con el orientador del colegio)
4. WHILE el Student completa el proceso, THE Chatbot SHALL mantener un tono cercano, empático y sin evaluaciones juzgantes

### Requirement 2: Exploration of Interests and Strengths

**User Story:** Como estudiante, quiero compartir mis intereses y fortalezas de forma natural sin sentirme examinado, para que la herramienta me conozca mejor.

#### Acceptance Criteria

1. WHEN el Student inicia la exploración, THE Chatbot SHALL hacer preguntas abiertas sobre sus actividades favoritas, materias que le gustan y situaciones en las que se siente competente
2. WHEN el Student responde sobre intereses, THE Chatbot SHALL categorizar las respuestas en áreas (tecnología, salud, arte, negocios, etc.) usando terminología accesible
3. WHILE el Student comparte información, THE Chatbot SHALL hacer preguntas de seguimiento suaves para profundizar en intereses específicos (por ejemplo, "¿Qué te gusta de programar?" en lugar de "¿Te gusta programar?")
4. WHERE el Student no está seguro de una respuesta, THE Chatbot SHALL ofrecer ejemplos concretos o preguntas alternativas
5. WHEN el Student completa la exploración básica, THE Chatbot SHALL resumir sus intereses y fortalezas detectadas en lenguaje simple y preguntar si está de acuerdo
6. WHERE el Student desea cambiar alguna respuesta, THE Chatbot SHALL permitir retroceder y modificar respuestas anteriores
7. WHEN el Student confirma su perfil, THE Chatbot SHALL preguntar (de forma opcional, con la opción "Prefiero no decir") cuánto podría invertir su familia al mes

### Requirement 3: Processing and Analysis of Student Profile

**User Story:** Como estudiante, quiero que el sistema procese mis datos para encontrar caminos que se adapten a mí, sin necesidad de entender cómo funciona la tecnología.

#### Acceptance Criteria

1. WHEN el Student completa la exploración de intereses y fortalezas, THE Recommendation Engine SHALL analizar los datos en relación con las 40 carreras y programas técnicos disponibles
2. WHEN el análisis identifica coincidencias entre intereses del Student y carreras, THE Recommendation Engine SHALL calcular un puntaje 0-100 y asignar un nivel de compatibilidad: alta (≥ umbral alto, por defecto 60), media (≥ umbral medio, por defecto 30) o baja. Los umbrales se configuran desde el panel web (Req 11)
3. WHILE el análisis se ejecuta, THE Chatbot SHALL informar al Student con mensajes como "Estoy buscando las mejores opciones para ti" y mantener el contexto de la conversación
4. WHERE el Student no tiene suficientes intereses registrados para generar recomendaciones precisas, THEN THE Recommendation Engine SHALL solicitar información adicional específica en lugar de generar recomendaciones genéricas
5. WHEN el análisis considera factores no académicos (personalidad, estilo de trabajo), THE Recommendation Engine SHALL integrar estos datos en la compatibilidad sin usar términos técnicos

### Requirement 4: Generation of Career Recommendations

**User Story:** Como estudiante, quiero recibir al menos 3 caminos recomendados que se ajusten a mí, para tener opciones reales y concretas a considerar.

#### Acceptance Criteria

1. WHEN el análisis del Student finaliza, THE Recommendation Engine SHALL generar al menos 3 caminos con nivel de compatibilidad "alta" o "media"
2. IF menos de 3 caminos tienen compatibilidad "alta" o "media", THEN THE Recommendation Engine SHALL incluir opciones de compatibilidad "baja" hasta completar 3 recomendaciones
3. WHEN las 3 recomendaciones se generan, THE Chatbot SHALL presentar cada camino con: nombre de la carrera/programa, tipo (carrera universitaria o programa técnico), área principal y nivel de compatibilidad
4. WHILE el Student revisa las recomendaciones, THE Chatbot SHALL estar disponible para responder preguntas sobre cualquier camino
5. WHEN el Student solicita más información sobre un camino específico, THE Chatbot SHALL mostrar: requisitos de ingreso, duración, costo estimado mensual y principales salidas laborales

### Requirement 5: Detailed Pathway Information

**User Story:** Como estudiante y familia, queremos información clara sobre cada camino recomendado para tomar una decisión informada.

#### Acceptance Criteria

1. WHEN el Student selecciona un Camino para ver detalles, THE Chatbot SHALL presentar información estructurada en 4 secciones: Requisitos, Duración, Costo y Salidas Laborales
2. WHEN se presentan los requisitos, THE Chatbot SHALL usar lenguaje simple (por ejemplo, "Secundaria completa" en lugar de "Nivel educativo requisito 4.0")
3. WHEN se presentan los costos, THE Chatbot SHALL distinguir entre: pensión mensual mínima y máxima (si aplica), si hay exámenes de admisión, y otros gastos como uniformes o instrumentos. Los datos que no existan en la base se muestran como "Dato no disponible, consulta con la institución"; nunca se inventan
4. IF un Camino tiene rango de pensión (por ejemplo, de S/ 0 a S/ 2500), THEN THE Chatbot SHALL explicar que los precios varían según la institución y, si el campo "ejemplos_instituciones" está completado, mostrar esos ejemplos concretos
5. WHEN se presentan las salidas laborales, THE Chatbot SHALL dar 3-5 ejemplos específicos de profesiones o roles donde puede trabajar el egresado
6. IF el Student no entiende algún término, THEN THE Chatbot SHALL ofrecer una explicación adicional en lenguaje coloquial o con metáforas relacionadas con su experiencia

### Requirement 6: Comparison of Recommendations

**User Story:** Como estudiante, quiero comparar mis opciones side-by-side para ver diferencias y similitudes sin tener que navegar entre pantallas.

#### Acceptance Criteria

1. WHEN el Student ha revisado al menos 2 caminos, THE Chatbot SHALL preguntar si desea compararlos
2. WHEN el Student acepta comparar, THE Chatbot SHALL presentar una vista con 3-5 columnas: Camino 1, Camino 2, Camino 3 y una columna para "Mis Prioridades" (importancia de 0 a 5 de costo, duración y compatibilidad)
3. WHILE se muestra la comparación, THE Chatbot SHALL resaltar diferencias clave en colores o símbolos (por ejemplo, ⏱️ para duración, 💰 para costo)
4. WHEN el Student selecciona "Mis Prioridades", THE Chatbot SHALL hacer preguntas como "¿Cuánto te importa el costo?" o "¿Prefieres carreras más cortas?", luego adaptar la comparación
5. WHEN el Student quiere cambiar una prioridad, THE Chatbot SHALL permitir modificar la respuesta y recalcular la comparación
6. WHEN el Student completa la comparación, THE Chatbot SHALL proponer un camino "mejor ajustado", calculado como promedio ponderado (por las prioridades) del costo promedio, la duración y la compatibilidad, normalizados entre los caminos comparados

### Requirement 7: Emotional and Practical Support Guidance

**User Story:** Como estudiante, quiero que la herramienta reconozca preocupaciones comunes (presión familiar, indecisión, costo) para sentirme acompañado, no evaluado.

#### Acceptance Criteria

1. WHEN el Student menciona preocupaciones como "mi familia quiere que estudie medicina" o "tengo miedo de elegir mal", THEN THE Chatbot SHALL validar la emoción ("Es normal sentir presión en esta decisión") y ofrecer estrategias simples
2. WHEN el Student expresa indecisión o miedo al error, THE Chatbot SHALL normalizar la experiencia ("Muchos estudiantes cambian de carrera al menos una vez") y compartir un testimonio breve tomado de manantial-perfiles.csv (campo "testimonio")
3. WHEN el Student pregunta sobre retorno de inversión, THE Chatbot SHALL presentar el tiempo promedio de inserción laboral solo si el campo "insercion_laboral_meses" está completado; si no, SHALL decir que no tiene datos confiables y sugerir fuentes oficiales u orientadores (sin datos especulativos)
4. WHEN el Student menciona preocupaciones económicas o indica un presupuesto, THE Recommendation Engine SHALL priorizar caminos cuya pensión (mínima por defecto; configurable) no supere el presupuesto y los que tengan "opcion_publica" = Sí o becas registradas, y THE Chatbot SHALL indicar que se aplicó este criterio
5. WHILE el Student revisa caminos, THE Chatbot SHALL proponer preguntas reflexivas como "¿Te imaginás trabajando en esto en 5 años?" para ayudar a la autoevaluación

### Requirement 8: Family-Friendly Information Sharing

**User Story:** Como familiar, quiero acceder a resúmenes claros de las recomendaciones para acompañar al estudiante con información fiable.

#### Acceptance Criteria

1. WHEN el Student completa el proceso, THE Chatbot SHALL ofrecer la opción "Compartir con mi familia" que genere un resumen en PDF o texto
2. WHEN el Student elige compartir, THE Chatbot SHALL crear un documento con: resumen de intereses detectados, las 3 recomendaciones con datos clave (tipo, duración, costo promedio, salidas)
3. WHEN el documento se genera, THE Chatbot SHALL incluir una nota que diga "Este resumen es una guía informativa; siempre consulta con orientadores escolares o expertos"
4. WHEN el Familiar accede al resumen, THE Chatbot SHALL permitir copiarlo, imprimirlo (o guardarlo como PDF desde el diálogo de impresión) y descargarlo como texto
5. WHEN el documento se genera, THE Chatbot SHALL sugerir "Preguntas para conversar en familia" con 3-5 ejemplos relevantes

### Requirement 9: Navigation and Accessibility

**User Story:** Como estudiante, quiero navegar por la herramienta sin complicaciones técnicas para no perder el hilo de la conversación.

#### Acceptance Criteria

1. THE System SHALL conservar la sesión en el navegador del Student hasta que pasen 30 minutos (configurable) sin actividad; al vencer, SHALL borrar los datos y empezar de nuevo
2. WHEN el Student cierra la pestaña o recarga y vuelve dentro de ese período, THE Chatbot SHALL recuperar el progreso y continuar desde el último punto
3. WHILE el Student navega entre secciones, THE Chatbot SHALL mostrar "Dónde estás" con 5 pasos fijos: 1 Conociéndote, 2 Explorando intereses, 3 Tu perfil, 4 Tus caminos, 5 Compartir (por ejemplo, "Estás en: Paso 2 de 5 - Explorando intereses")
4. IF el Student experimenta errores técnicos (conexión perdida, timeout), THEN THE System SHALL guardar su progreso y permitir continuar sin reiniciar
5. WHILE el Student accede desde diferentes dispositivos (celular, tableta, computadora), THE Chatbot SHALL adaptar la interfaz manteniendo la consistencia del contenido
6. WHERE el Student tiene dificultades para leer texto extenso, THEN THE Chatbot SHALL ofrecer resúmenes con viñetas o preguntas de confirmación cortas

### Requirement 10: Data-Driven Recommendations Based on Real Data

**User Story:** Como estudiante, quiero que las recomendaciones se basen en información real de carreras disponibles en Perú para no perder el tiempo con opciones irreales.

#### Acceptance Criteria

1. WHEN el Recommendation Engine filtra carreras, THE System SHALL considerar únicamente las carreras cargadas desde manantial-carreras.csv (40 esperadas) y completadas en el panel web
2. WHEN se analizan las salidas laborales de un Camino, THE Chatbot SHALL usar únicamente los datos indicados en la columna "salidas_laborales" del CSV
3. WHEN se presenta un Camino, THE Chatbot SHALL mencionar el examen de admisión solo si el campo "examen_admision" está completado
4. WHEN el costo de un Camino se presenta, THE Chatbot SHALL usar el rango definido (pension_mensual_min_soles_ref y pension_mensual_max_soles_ref)
5. WHEN el Student pregunta sobre disponibilidad en su región, THE Chatbot SHALL informar que actualmente no hay filtros por ubicación pero que puede consultar con instituciones locales

### Requirement 11: Data and Configuration Management from the Web

**User Story:** Como integrante del equipo, quiero cargar y completar desde una interfaz web los datos de carreras, perfiles y la configuración, para no depender de editar archivos ni el código.

#### Acceptance Criteria

1. THE System SHALL ofrecer un panel web (`/admin`) para subir manantial-carreras.csv y manantial-perfiles.csv, validarlos antes de guardar y mostrar las filas con errores y las columnas no reconocidas
2. WHEN un CSV no trae un campo definido en el esquema, THE System SHALL guardarlo vacío y mostrarlo en el panel como "Por completar"
3. THE System SHALL permitir crear, editar y eliminar carreras y perfiles con formularios generados a partir del esquema de campos
4. THE System SHALL permitir combinar un CSV nuevo por ID sin perder los campos completados a mano, y exportar los datos a CSV
5. THE System SHALL permitir configurar desde el panel: uso de IA (Gemini), su API key y modelo, filtro de presupuesto (pensión mínima o máxima), umbrales de compatibilidad, cantidad de recomendaciones, rango de edad, minutos de sesión, texto de bienvenida, y nota y preguntas del resumen familiar
6. THE System SHALL mostrar la completitud de cada campo y si hay suficientes carreras (mínimo 3) para recomendar
7. WHERE la variable ADMIN_TOKEN está definida, THE System SHALL exigir ese token para usar el panel; THE System SHALL nunca devolver la API key completa al navegador

## Constraints

1. **Budget**: Solo se pueden usar herramientas gratuitas o con crédito educativo
2. **Data Source**: Las recomendaciones deben basarse únicamente en las 40 carreras del archivo manantial-carreras.csv y los 10 perfiles del archivo manantial-perfiles.csv
3. **Language**: Todo el contenido debe estar en español y ser accesible para jóvenes de 15-17 años
4. **Geographic Limitation**: Actualmente no hay integración de geolocalización; las recomendaciones son generales para Perú
5. **Development Timeline**: Se espera entrega MVP en tiempo limitado para el hackathon
6. **Privacy**: No se almacenarán datos personales identificables más allá de la sesión activa (nombre, edad, intereses, fortalezas). Viven solo en el navegador del Student; el servidor no los guarda. Si se usa IA externa, no se le envía el nombre ni la edad

## User Persona

**Nombre**: Sofía

**Edad**: 16 años

**Grado**: 5.° de secundaria

**Ciudad**: Lima

**Intereses**: Diseño, redes sociales, videos, creatividad visual

**Fortalezas**: Creatividad, comunicación visual, curiosidad

**Nota Promedio**: B en mayoría de áreas, con destaque en arte

**Presupuesto Familiar**: S/ 1000 mensuales disponibles para educación

**Preocupaciones**: 
- "Siento que todos ya decidieron lo que van a estudiar, menos yo"
- "Mis papás piensan que el diseño no da trabajo estable"
- "Quiero algo que me permita expresar mi creatividad pero que también tenga futuro"

**Objetivos**:
- Encontrar una carrera o programa que combine arte y tecnología
- Tener una salida laboral realista y aceptada por su familia
- No comprometer a su familia económicamente si no está segura

**Escenario de Uso**:
Sofía ingresa a Camino Real con curiosidad y cierta ansiedad. Comparte que le gusta "ver videos, dibujar y crear cosas en computadora". La herramienta la guía con preguntas suaves sobre qué le gusta de esas actividades. Al final, recibe 3 recomendaciones: Diseño Gráfico, Marketing Digital y Desarrollo Web. Cada una incluye costos, duración y ejemplos de trabajo. Al final, Sofía se siente menos sola en su decisión y tiene bases para conversar con sus papás.

## Scenarios of Use

### Scenario 1: Student Discovering Interests

1. Sofía ingresa a Camino Real
2. La herramienta la saluda y le explica brevemente el proceso
3. Sofía indica que le gusta "crear cosas" y "ver videos" pero no está segura de qué hacer
4. El Chatbot le hace preguntas exploratorias: "¿Qué te gusta editar en los videos?", "¿Prefieres diseñar logos o hacer páginas web?"
5. Sofía responde que le gusta diseñar logos y hacer interfaces visuales
6. La herramienta identifica intereses en diseño y tecnología, inicia el análisis
7. Recibe 3 recomendaciones: Diseño Gráfico, Marketing Digital, Diseño y Desarrollo Web
8. Revisa detalles de cada uno y decide compartir con su familia

### Scenario 2: Family Support and Decision

1. Alejandro (17 años) completa su perfil sobre intereses en negocios y tecnología
2. Recibe 3 recomendaciones: Administración, Marketing, Negocios Internacionales
3. Revisa los costos y duración; nota que todas son carreras de 5 años
4. Pregunta "¿Y si no aguanto 5 años?" y el sistema sugiere programas técnicos de 3 años como alternativa
5. Alejandro comparte el resumen con sus papás
6. En familia, analizan los resúmenes, discuten prioridades y deciden explorar ambas opciones

### Scenario 3: Addressing Economic Concerns

1. Lucía (16 años) entra al sistema preocupada porque su familia tiene presupuesto limitado
2. Comparte sus intereses en salud y ayuda a personas
3. Durante el análisis, el sistema filtra automáticamente opciones con bajo costo o público
4. Recibe recomendaciones: Enfermería, Trabajo Social, Psicología (todas públicas o de bajo costo)
5. Al revisar detalles, ve que Enfermería tiene una pensión de S/ 0 a S/ 1800
6. Lucía se siente aliviada de tener opciones realistas y decide conversar con su orientadora escolar

## Acceptance Criteria Summary

| # | Criterio | Prioridad |
|---|----------|-----------|
| AC1 | El Chatbot presenta una introducción amigable al inicio | Alta |
| AC2 | Se recolectan intereses y fortalezas con preguntas abiertas | Alta |
| AC3 | Se generan al menos 3 recomendaciones basadas en datos reales | Alta |
| AC4 | Cada recomendación incluye requisitos, duración, costo y salidas laborales | Alta |
| AC5 | Se permite comparar opciones de forma sencilla | Media |
| AC6 | Se reconocen y validan emociones comunes (presión familiar, indecisión) | Alta |
| AC7 | Se puede compartir un resumen con la familia | Media |
| AC8 | La interfaz es responsive y accesible desde móviles | Alta |
| AC9 | Se respeta la privacidad sin almacenar datos personales | Alta |
| AC10 | El sistema utiliza solo datos de manantial-carreras.csv y manantial-perfiles.csv | Alta |
| AC11 | Los datos y la configuración se cargan y completan desde el panel web | Alta |

## Notes

- El sistema no reemplaza la orientación vocacional profesional; sirve como herramienta de autoexploración
- Las recomendaciones son sugerencias basadas en datos y patrones; la decisión final es del Student y su familia
- El tono de la herramienta es empático, sin juicios, y normaliza la indecisión como parte del proceso
- La versión MVP se enfoca en funcionalidades esenciales; mejoras posteriores pueden incluir geolocalización, comparación con alumni, y seguimiento a egresados
