# Requirements Document: Camino Real - Versión Ganadora

## Introduction

**Camino Real** es un orientador vocacional con IA diseñado para estudiantes de secundaria (15-17 años) en Perú. Esta herramienta normaliza la indecisión y guía a jóvenes mediante un chatbot que identifica fortalezas e intereses, luego recomienda al menos 3 caminos educativos con información clara y amigable.

**Diferencial ganador**: Visualización de compatibilidad en tiempo real + roadmap emocional + tarjeta para convencer a la familia.

### Vision Statement

Convertir la ansiedad de la toma de decisiones vocacionales en una experiencia empoderadora, normalizando la indecisión y proporcionando información realista + **acción inmediata** basada en datos de 40 carreras y programas técnicos disponibles en Perú.

### Key Goals

1. **Accesibilidad**: Interfaz usable desde cualquier dispositivo, priorizando móviles
2. **Empatía**: Tono amigable que valida emociones comunes (presión familiar, indecisión)
3. **Claridad**: Información estructurada sobre carreras sin jerga técnica
4. **Acción**: Roadmap con pasos concretos para la próxima semana (HOY, ESTA SEMANA, ESTE MES)
5. **Impacto visual**: Barra de compatibilidad en tiempo real que motiva al estudiante

---

## Glossary

- **Student**: Estudiante de 4.° o 5.° de secundaria (15-17 años) en proceso de decisión vocacional
- **Family**: Padres, madres o apoderados que acompañan al Student en su decisión
- **Camino**: Carrera universitaria o programa técnico recomendado al Student
- **Strength**: Capacidad natural o desarrollada del Student identificada por la herramienta
- **Interest**: Actividad o área que al Student le gusta explorar o desarrollar
- **Compatibility Score**: Porcentaje que mide qué tanto se ajusta una carrera a los intereses y fortalezas del Student
- **Roadmap Emocional**: Plan de acción con pasos concretos para la próxima semana (HOY, ESTA SEMANA, ESTE MES)

---

## Requirements

### Requirement 1: User Onboarding and Profile Creation

**User Story:** Como estudiante, quiero comenzar una conversación con Camino Real de forma amigable y sin presión, para sentirme cómodo desde el inicio.

#### Acceptance Criteria

1. WHEN el Student accede al sistema por primera vez, THE Chatbot SHALL presentar una introducción breve en lenguaje amigable que explique el propósito del proceso
2. WHEN el Student decide comenzar, THE Chatbot SHALL preguntar nombre y edad para personalizar la conversación
3. IF el Student tiene menos de 15 o más de 17 años, THEN THE Chatbot SHALL informar que el sistema está diseñado para ese rango y ofrecer dos opciones: continuar de todos modos o ver consejos generales
4. WHILE el Student completa el proceso, THE Chatbot SHALL mantener un tono cercano, empático y sin evaluaciones juzgantes

---

### Requirement 2: Exploration of Interests and Strengths

**User Story:** Como estudiante, quiero compartir mis intereses y fortalezas de forma natural sin sentirme examinado, para que la herramienta me conozca mejor.

#### Acceptance Criteria

1. WHEN el Student inicia la exploración, THE Chatbot SHALL hacer preguntas abiertas sobre sus actividades favoritas, materias que le gustan y situaciones en las que se siente competente
2. WHEN el Student responde sobre intereses, THE Chatbot SHALL categorizar las respuestas en áreas (tecnología, salud, arte, negocios, etc.) usando terminología accesible
3. WHILE el Student comparte información, THE Chatbot SHALL hacer preguntas de seguimiento suaves para profundizar en intereses específicos
4. WHERE el Student no está seguro de una respuesta, THE Chatbot SHALL ofrecer ejemplos concretos o preguntas alternativas
5. WHEN el Student completa la exploración básica, THE Chatbot SHALL resumir sus intereses y fortalezas detectadas en lenguaje simple y preguntar si está de acuerdo
6. WHERE el Student desea cambiar alguna respuesta, THE Chatbot SHALL permitir retroceder y modificar respuestas anteriores
7. WHEN el Student confirma su perfil, THE Chatbot SHALL preguntar (opcional) cuánto podría invertir su familia al mes

---

### Requirement 3: Processing and Analysis with Real-Time Compatibility Score

**User Story:** Como estudiante, quiero ver cuánto me adapta cada carrera EN TIEMPO REAL, para sentirme seguro de mi progreso.

#### Acceptance Criteria

1. WHILE el Student comparte sus intereses y fortalezas, THE System SHALL calcular y mostrar una barra de compatibilidad en tiempo real
2. WHEN el análisis identifica coincidencias entre intereses del Student y carreras, THE System SHALL calcular un puntaje 0-100 y asignar un nivel de compatibilidad: alta (≥ 60), media (≥ 30) o baja
3. WHILE el análisis se ejecuta, THE Chatbot SHALL informar al Student con mensajes como "Estoy buscando las mejores opciones para ti" y mostrar el progreso de compatibilidad
4. WHEN el análisis considera factores no académicos (personalidad, estilo de trabajo), THE System SHALL integrar estos datos en la compatibilidad sin usar términos técnicos
5. IF el Student pregunta "¿Qué tanto me adapta?", THEN THE System SHALL mostrar la barra de compatibilidad actualizada con su progreso

---

### Requirement 4: Generation of Career Recommendations

**User Story:** Como estudiante, quiero recibir al menos 3 caminos recomendados que se ajusten a mí, para tener opciones reales y concretas a considerar.

#### Acceptance Criteria

1. WHEN el análisis del Student finaliza, THE System SHALL generar al menos 3 caminos con nivel de compatibilidad "alta" o "media"
2. IF menos de 3 caminos tienen compatibilidad "alta" o "media", THEN THE System SHALL incluir opciones de compatibilidad "baja" hasta completar 3 recomendaciones
3. WHEN las 3 recomendaciones se generan, THE Chatbot SHALL presentar cada camino con: nombre, tipo, área principal, nivel de compatibilidad Y una barra visual de compatibilidad
4. WHILE el Student revisa las recomendaciones, THE Chatbot SHALL estar disponible para responder preguntas sobre cualquier camino
5. WHEN el Student solicita más información sobre un camino específico, THE Chatbot SHALL mostrar: requisitos, duración, costo estimado mensual y salidas laborales

---

### Requirement 5: Detailed Pathway Information

**User Story:** Como estudiante y familia, queremos información clara sobre cada camino recomendado para tomar una decisión informada.

#### Acceptance Criteria

1. WHEN el Student selecciona un Camino para ver detalles, THE Chatbot SHALL presentar información estructurada en 4 secciones: Requisitos, Duración, Costo y Salidas Laborales
2. WHEN se presentan los requisitos, THE Chatbot SHALL usar lenguaje simple (por ejemplo, "Secundaria completa")
3. WHEN se presentan los costos, THE Chatbot SHALL distinguir entre pensión mínima y máxima, exámenes de admisión y otros gastos
4. WHERE un Camino tiene rango de pensión, THEN THE Chatbot SHALL explicar que los precios varían según la institución
5. WHEN se presentan las salidas laborales, THE Chatbot SHALL dar 3-5 ejemplos específicos de profesiones o roles

---

### Requirement 6: Comparison of Recommendations

**User Story:** Como estudiante, quiero comparar mis opciones side-by-side para ver diferencias y similitudes sin tener que navegar entre pantallas.

#### Acceptance Criteria

1. WHEN el Student ha revisado al menos 2 caminos, THE Chatbot SHALL preguntar si desea compararlos
2. WHEN el Student acepta comparar, THE Chatbot SHALL presentar una vista con 3-5 columnas: Camino 1, Camino 2, Camino 3 y "Mis Prioridades"
3. WHILE se muestra la comparación, THE Chatbot SHALL resaltar diferencias clave en colores o símbolos
4. WHEN el Student selecciona "Mis Prioridades", THE Chatbot SHALL hacer preguntas como "¿Cuánto te importa el costo?" y adaptar la comparación
5. WHEN el Student completa la comparación, THE Chatbot SHALL proponer un camino "mejor ajustado"

---

### Requirement 7: Emotional and Practical Support Guidance

**User Story:** Como estudiante, quiero que la herramienta reconozca preocupaciones comunes (presión familiar, indecisión, costo) para sentirme acompañado, no evaluado.

#### Acceptance Criteria

1. WHEN el Student menciona preocupaciones como "mi familia quiere que estudie medicina", THEN THE Chatbot SHALL validar la emoción y ofrecer estrategias simples
2. WHEN el Student expresa indecisión, THE Chatbot SHALL normalizar la experiencia y compartir un testimonio breve de manantial-perfiles.csv
3. WHEN el Student pregunta sobre retorno de inversión, THE Chatbot SHALL presentar el tiempo promedio de inserción laboral solo si el campo está completado
4. WHEN el Student menciona preocupaciones económicas, THE System SHALL priorizar caminos con baja pensión o públicos
5. WHILE el Student revisa caminos, THE Chatbot SHALL proponer preguntas reflexivas como "¿Te imaginás trabajando en esto en 5 años?"

---

### Requirement 8: Family-Friendly Information Sharing

**User Story:** Como familiar, quiero acceder a resúmenes claros de las recomendaciones para acompañar al estudiante con información fiable.

#### Acceptance Criteria

1. WHEN el Student completa el proceso, THE Chatbot SHALL ofrecer la opción "Compartir con mi familia" que genere un resumen en PDF o texto
2. WHEN el Student elige compartir, THE Chatbot SHALL crear un documento con: resumen de intereses, las 3 recomendaciones y la "Tarjeta para convencer a tus papás"
3. WHEN el documento se genera, THE Chatbot SHALL incluir una nota que diga "Este resumen es una guía informativa"
4. WHEN el Familiar accede al resumen, THE Chatbot SHALL permitir copiarlo, imprimirlo y descargarlo como texto

---

### Requirement 9: Navigation and Accessibility

**User Story:** Como estudiante, quiero navegar por la herramienta sin complicaciones técnicas para no perder el hilo de la conversación.

#### Acceptance Criteria

1. THE System SHALL conservar la sesión en el navegador hasta que pasen 30 minutos sin actividad
2. WHEN el Student cierra la pestaña o recarga y vuelve dentro de ese período, THE Chatbot SHALL recuperar el progreso
3. WHILE el Student navega, THE Chatbot SHALL mostrar "Dónde estás" con 5 pasos fijos: 1 Conociéndote, 2 Explorando intereses, 3 Tu perfil, 4 Tus caminos, 5 Compartir
4. IF el Student experimenta errores técnicos, THEN THE System SHALL guardar su progreso y permitir continuar sin reiniciar
5. WHILE el Student accede desde diferentes dispositivos, THE Chatbot SHALL adaptar la interfaz manteniendo la consistencia

---

### Requirement 10: Data-Driven Recommendations

**User Story:** Como estudiante, quiero que las recomendaciones se basen en información real de carreras disponibles en Perú.

#### Acceptance Criteria

1. WHEN el System filtra carreras, THE System SHALL considerar únicamente las carreras cargadas desde manantial-carreras.csv
2. WHEN se analizan las salidas laborales de un Camino, THE Chatbot SHALL usar únicamente los datos indicados en la columna "salidas_laborales" del CSV
3. WHEN se presenta un Camino, THE Chatbot SHALL mencionar el examen de admisión solo si el campo "examen_admision" está completado
4. WHEN el costo de un Camino se presenta, THE Chatbot SHALL usar el rango definido

---

### Requirement 11: Web Data and Configuration Management

**User Story:** Como integrante del equipo, quiero cargar y completar desde una interfaz web los datos de carreras, perfiles y la configuración.

#### Acceptance Criteria

1. THE System SHALL ofrecer un panel web (`/admin`) para subir manantial-carreras.csv y manantial-perfiles.csv
2. WHEN un CSV no trae un campo, THE System SHALL guardarlo vacío y mostrarlo en el panel como "Por completar"
3. THE System SHALL permitir crear, editar y eliminar carreras y perfiles con formularios
4. THE System SHALL permitir configurar: uso de IA, API key, modelo, filtros, umbrales, rango de edad, etc.

---

## Constraints

1. **Budget**: Solo herramientas gratuitas o con crédito educativo
2. **Data Source**: Basado en 40 carreras de manantial-carreras.csv y 10 perfiles de manantial-perfiles.csv
3. **Language**: Todo en español, accesible para jóvenes de 15-17 años
4. **Privacy**: No se almacenarán datos personales identificables más allá de la sesión activa

---

## User Persona

**Nombre**: Sofía

**Edad**: 16 años

**Grado**: 5.° de secundaria

**Ciudad**: Lima

**Intereses**: Diseño, redes sociales, videos, creatividad visual

**Fortalezas**: Creatividad, comunicación visual, curiosidad

**Presupuesto Familiar**: S/ 1000 mensuales

**Preocupaciones**: 
- "Siento que todos ya decidieron lo que van a estudiar, menos yo"
- "Mis papás piensan que el diseño no da trabajo estable"

---

## Scenarios of Use

### Scenario 1: Student Discovering Interests with Visual Feedback

1. Sofía ingresa a Camino Real
2. Comparte que le gusta "ver videos, dibujar y crear cosas en computadora"
3. Mientras habla, ve una barra de compatibilidad que avanza: 45% → 62% → 78%
4. Recibe 3 recomendaciones con barras visuales de compatibilidad
5. Revisa detalles de cada uno y decide compartir con su familia usando la "Tarjeta para convencer a tus papás"

### Scenario 2: Roadmap Emocional Acción

1. Sofía completa su perfil y recibe 3 recomendaciones
2. En lugar de solo ver las opciones, ve una "Roadmap emocional":
   - HOY: Compartir con familia
   - ESTA SEMANA: Visitar feria virtual
   - ESTE MES: Hablar con egresado
3. Usa la tarjeta especial para explicar a sus papás por qué Diseño Gráfico vale la pena

---

## Acceptance Criteria Summary

| # | Criterio | Prioridad |
|---|----------|-----------|
| AC1 | Chatbot introduce el proceso amigablemente | Alta |
| AC2 | Se recolectan intereses y fortalezas con preguntas abiertas | Alta |
| AC3 | Barra de compatibilidad en tiempo real visible | Alta (GANADOR) |
| AC4 | Se generan al menos 3 recomendaciones basadas en datos reales | Alta |
| AC5 | Roadmap emocional con pasos concretos (HOY, ESTA SEMANA, ESTE MES) | Alta (GANADOR) |
| AC6 | Tarjeta "para convencer a tus papás" en cada recomendación | Alta (GANADOR) |
| AC7 | Cada recomendación incluye requisitos, duración, costo y salidas laborales | Alta |
| AC8 | Se permite comparar opciones de forma sencilla | Media |
| AC9 | La interfaz es responsive y accesible desde móviles | Alta |
| AC10 | Se respeta la privacidad sin almacenar datos personales | Alta |
| AC11 | Los datos y la configuración se cargan y completan desde el panel web | Alta |

---

## Notes

- El sistema no reemplaza la orientación vocacional profesional; sirve como herramienta de autoexploración
- Las recomendaciones son sugerencias basadas en datos y patrones
- El tono es empático, sin juicios, y normaliza la indecisión como parte del proceso
- Los diferenciales visuales (barra de compatibilidad, roadmap, tarjeta papás) son lo que hace ganador este producto
