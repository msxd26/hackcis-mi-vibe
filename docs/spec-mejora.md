# PathFinder - Evolución del Producto y Alineación Estratégica

## Rol

Actúa como un **Staff Software Engineer**, **Principal Product Manager**, **UX Lead**, **Arquitecto de Sistemas IA** y **experto en orientación vocacional para adolescentes**.

Ya tengo una aplicación funcional llamada **PathFinder**.

NO quiero que diseñes una nueva solución desde cero.

Tu objetivo es revisar mi implementación actual y ayudarme a evolucionarla hacia esta nueva visión del producto.

Primero analiza el código existente.

Después identifica:

- Qué puede mantenerse.
- Qué debe refactorizarse.
- Qué debe eliminarse.
- Qué funcionalidades nuevas deben añadirse.
- Cómo migrar gradualmente a la nueva visión sin romper lo que ya funciona.

---

# Contexto

Estamos participando en una hackathon de orientación vocacional.

El reto pide:

- Conversar con el estudiante.
- Identificar fortalezas e intereses.
- Entregar al menos 3 caminos posibles.
- Mostrar requisitos.
- Mostrar duración.
- Mostrar salidas laborales.
- Explicar claramente por qué se recomienda cada camino.

Disponemos de:

- CSV con 40 carreras y programas técnicos.
- Costos.
- Duración.
- Requisitos.
- Intereses afines.
- Salidas laborales.
- 10 perfiles ficticios de estudiantes.

Usuarios:

- Estudiantes peruanos de 15 a 17 años.
- Sus familias.

Restricciones:

- La herramienta orienta, no decide.
- No usar datos reales de menores.
- Interfaz en español.
- Herramientas gratuitas o créditos educativos.

---

# Insight Principal

Validamos con estudiantes reales algo muy importante:

Los tests vocacionales tradicionales presentan problemas como:

- Preguntas ambiguas.
- Lenguaje abstracto.
- Conceptos difíciles de entender.
- Resultados que no representan realmente al estudiante.
- Poca confianza en las recomendaciones.

Muchos estudiantes sienten:

> "No me sentí identificado con el resultado."

Además, algunos estudiantes prefieren conversar antes que responder formularios.

Prefieren una experiencia más parecida a hablar con alguien que llenar un examen.

---

# Problema que queremos resolver

No:

> No sé qué carrera estudiar.

No:

> No conozco las carreras disponibles.

Sí:

> No me conozco lo suficiente como para tomar una decisión académica con confianza.

Y además:

> No sé cómo explicarle esa decisión a mi familia.

---

# Nueva Visión de PathFinder

PathFinder NO es:

- Un test vocacional.
- Un chatbot vocacional.
- Un recomendador de carreras.
- Una capa encima de ChatGPT.

PathFinder SÍ es:

> Una experiencia de descubrimiento personal guiada por IA.

La orientación vocacional ocurre después.

---

# Concepto Central

Los tests vocacionales tradicionales preguntan:

> ¿Quién eres?

PathFinder ayuda al estudiante a descubrirlo.

Frase principal:

> Los tests vocacionales te preguntan quién eres.
>
> PathFinder te ayuda a descubrirlo.

---

# Rol de la IA

La IA NO debe:

- Elegir carreras.
- Calcular rankings.
- Tomar decisiones por el estudiante.
- Inventar información.
- Convertirse en una caja negra.

La IA SÍ debe:

## Escuchar

Recoger historias reales.

## Interpretar

Transformar experiencias en:

- Fortalezas.
- Intereses.
- Motivaciones.
- Preocupaciones.

## Explorar

Seleccionar dinámicamente la siguiente mejor pregunta.

## Explicar

Convertir datos estructurados en lenguaje natural y humano.

---

# Flujo Objetivo del Producto

## Etapa 1 - Conversación Adaptativa

La interacción principal es por voz.

No existe un cuestionario fijo.

No todos los estudiantes siguen el mismo camino.

La IA actúa como un entrevistador experto.

Ejemplos:

- ¿Qué fue lo último que hiciste que realmente disfrutaste?
- Cuéntame una actividad que podrías hacer durante horas.
- ¿Qué tipo de videos consumes más?
- ¿Qué haces cuando algo te interesa mucho?
- Cuando haces un trabajo grupal, ¿qué terminas haciendo normalmente?

---

### Ejemplo de Adaptación

Si el estudiante dice:

> Me gusta editar videos.

La IA profundiza sobre:

- creatividad
- narrativa
- diseño
- tecnología

---

Si el estudiante dice:

> Me gusta reparar cosas.

La IA profundiza sobre:

- curiosidad técnica
- resolución de problemas
- sistemas
- ingeniería

---

# Etapa 2 - Descubrimiento

La IA interpreta historias reales.

Ejemplo:

Estudiante:

> Organicé el campeonato de fútbol del colegio.

La IA identifica:

- liderazgo
- organización
- comunicación
- coordinación
- toma de decisiones

---

# Etapa 3 - Esto Descubrimos Sobre Ti

Antes de mostrar carreras.

La plataforma devuelve algo sorprendente.

No muestra recomendaciones primero.

Muestra:

# Esto descubrimos sobre ti

✅ Te gusta crear cosas desde cero.

✅ Aprendes mejor haciendo que leyendo.

✅ Sueles asumir responsabilidades cuando trabajas en grupo.

✅ La estabilidad económica es importante para ti.

✅ Te preocupa equivocarte al elegir.

Objetivo:

Que el estudiante diga:

> Sí, eso realmente me representa.

---

# Etapa 4 - PathFinder Moments

Momento emocional clave.

La plataforma muestra momentos específicos que ayudaron a comprender al estudiante.

Ejemplo:

## Momentos que nos ayudaron a entenderte

### Cuando organizaste el campeonato escolar

Descubrimos señales de:

- liderazgo
- organización
- coordinación

---

### Cuando hablaste de editar videos

Descubrimos señales de:

- creatividad
- comunicación visual
- interés digital

---

Objetivo:

Que el estudiante piense:

> Nunca había visto eso de mí.

---

# Etapa 5 - Caminos Compatibles

NO decir:

> Carreras recomendadas

SÍ decir:

> Caminos compatibles contigo

---

Ejemplo:

## Diseño Gráfico

¿Por qué?

Mencionaste varias veces que disfrutas dibujar, crear cosas visuales y expresarte mediante imágenes.

---

## Ingeniería Industrial

¿Por qué?

Mostraste interés por organizar actividades, coordinar personas y resolver problemas prácticos.

---

## Marketing

¿Por qué?

Disfrutas comunicar ideas y comprender cómo piensan otras personas.

---

# Etapa 6 - Detector de Influencias

Identificar:

### Lo que tú valoras

- creatividad
- autonomía
- aprendizaje

---

### Lo que más aparece en tu conversación

- seguridad económica
- presión familiar
- empleabilidad

---

Visualización sugerida:

```text
Tu voz         55%
Familia        30%
Entorno        15%
```

Objetivo:

Generar autoconocimiento.

No juzgar.

---

# Etapa 7 - Reality Check

Por cada camino.

Mostrar:

## Lo atractivo

✅ Lo que suele gustar.

## Lo desafiante

⚠️ Retos reales.

## Antes de elegir pregúntate

Preguntas de reflexión.

Ejemplo:

Diseño Gráfico

- ¿Disfrutarías revisar múltiples versiones de un diseño?
- ¿Te gusta recibir feedback constante?

---

# Etapa 8 - Career GPS

Mostrar múltiples rutas.

No una sola.

Ejemplo:

Objetivo:

Diseñador UX

---

Ruta A

Universidad

↓

Diseño Digital

↓

UX

---

Ruta B

Instituto

↓

Diseño Gráfico

↓

Portafolio

↓

UX

---

Ruta C

Comunicación

↓

Especialización UX

---

# Etapa 9 - Reporte Familiar Inteligente

Botón:

## Compartir con mi familia

Genera:

### Quién soy

### Qué descubrimos

### Qué me preocupa

### Caminos compatibles

### Costos

### Duración

### Opciones públicas

### Preguntas para conversar en casa

Ejemplos:

- ¿Qué valoramos más: estabilidad o vocación?
- ¿Qué restricciones económicas debemos considerar?
- ¿Qué opciones públicas existen?

---

# Funcionalidades Prioritarias

## MVP Imprescindible

- Conversación adaptativa.
- Detección de fortalezas.
- Detección de intereses.
- Detección de preocupaciones.
- Pantalla "Esto descubrimos sobre ti".
- Caminos compatibles.
- Explicaciones personalizadas.
- Reporte familiar.

---

## Importante

- PathFinder Moments.
- Detector de influencias.
- Reality Check.

---

## Nice To Have

- Career GPS.
- Recomendación de próximos pasos.
- Recursos educativos externos.

---

# Arquitectura Deseada

## Motor Determinista

Responsable de:

- Matching de carreras.
- Ranking.
- Costos.
- Requisitos.
- Duración.
- Información verificable.

---

## IA

Responsable de:

### Escuchar

Extraer señales desde lenguaje natural.

### Interpretar

Transformar historias en fortalezas.

### Profundizar

Elegir la siguiente mejor pregunta.

### Explicar

Convertir resultados estructurados en mensajes claros.

---

# Lo Que Quiero Que Hagas

Analiza mi implementación actual y responde:

## 1

Arquitectura actual.

---

## 2

Arquitectura objetivo.

---

## 3

Gap Analysis.

¿Qué falta para llegar ahí?

---

## 4

Roadmap priorizado.

### MVP imprescindible

### Importante

### Nice to have

---

## 5

Cambios por módulo.

Por ejemplo:

- Conversation Engine
- Matching Engine
- State Management
- Base de datos
- UI
- Report Generator
- LLM Layer

---

## 6

Cambios exactos en los prompts.

---

## 7

Nuevos modelos de datos necesarios.

---

## 8

Historias de usuario.

---

## 9

Plan realista para implementar todo en una hackathon de 24-48 horas.

---

## 10

Identifica qué partes de mi implementación actual deberían eliminarse porque ya no están alineadas con PathFinder.

---

No propongas un producto nuevo.

No reinventes el proyecto.

Trabaja como arquitecto principal de PathFinder.

Tu misión es evolucionar el código actual para alinearlo completamente con esta visión.