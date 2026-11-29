# Design Document

## Overview

**Camino Real** es un orientador vocacional con IA diseñado para estudiantes de secundaria (15-17 años) en Perú. Esta herramienta guía a estudiantes indecisos sobre su futuro académico y profesional mediante un chatbot conversacional que identifica fortalezas, intereses y valores, luego recomienda al menos 3 caminos educativos con información clara y amigable.

### Vision Statement

Convertir la ansiedad de la toma de decisiones vocacionales en una experiencia empoderadora, normalizando la indecisión y proporcionando información realista basada en datos de 40 carreras y programas técnicos disponibles en Perú.

### Key Goals

1. **Accesibilidad**: Interfaz usable desde cualquier dispositivo, priorizando móviles
2. **Empatía**: Tono amigable que valida emociones comunes (presión familiar, indecisión)
3. **Claridad**: Información estructurada sobre carreras sin jerga técnica
4. **Acción**: Proceso que lleva al estudiante desde la exploración hasta la toma de decisiones informada

---

## Decisiones de diseño (revisión)

| # | Decisión | Motivo |
|---|---|---|
| D1 | **Un solo proceso Flask** sirve el frontend estático, la API y el panel `/admin` | Sin CORS, un solo despliegue y sin el doble arranque en frío de GitHub Pages + Render |
| D2 | **Chatbot híbrido**: máquina de estados con reglas (siempre funciona) + Gemini **opcional**, configurable desde `/admin` | Los Req 2.2, 2.3 y 7.1 se cumplen sin IA y mejoran con ella; la API key nunca llega al navegador |
| D3 | **El motor de recomendación es determinista** y solo usa las carreras cargadas; la IA nunca elige carreras ni inventa datos | Req 10 / Property 7 |
| D4 | **Servidor sin estado de sesión**: el estado de la conversación viaja en cada petición y se guarda solo en `localStorage` (vence a los 30 min) | Restricción 6 (privacidad) y Req 9.1, 9.2 y 9.4 |
| D5 | **Los datos y la configuración se completan desde la web** (`/admin`): se suben los CSV y los campos faltantes se editan en formularios generados desde `schema.py` | Los CSV no están en el repo y les faltan campos (Req 11) |
| D6 | Filtro de presupuesto por **pensión mínima ≤ presupuesto** (configurable a máxima) | Con la pensión máxima, Diseño Gráfico (S/ 600–2300) quedaría fuera para Sofía (S/ 1000) |
| D7 | `manantial-perfiles.csv` aporta testimonios para normalizar la indecisión | Req 7.2; antes no tenía uso definido |

> El diagrama original de abajo se conserva como referencia de capas. La implementación sigue las decisiones D1–D7: el "API Layer" es Gemini opcional y el "Storage Layer" es `localStorage` en el cliente más JSON en el servidor (solo catálogo y configuración).

### Implementación (módulos)

```
src/frontend/index.html + js/app.js   → chat, tarjetas, detalle, comparación, resumen familiar, localStorage
src/frontend/admin.html + js/admin.js → carga de CSV, formularios "Por completar", configuración, estado
src/backend/app.py                    → rutas Flask (API pública + /api/admin/*) y archivos estáticos
src/backend/chatbot_engine.py         → máquina de estados, detección de preocupaciones (Req 7), resumen familiar
src/backend/recommendation_engine.py  → puntaje, compatibilidad, filtro de presupuesto, best_fit (Req 6.6)
src/backend/taxonomy.py               → vocabulario de áreas y fortalezas para texto libre
src/backend/csv_loader.py             → parseo, alias de columnas y validación de CSV
src/backend/schema.py                 → única definición de campos (carreras, perfiles, configuración)
src/backend/llm.py                    → cliente Gemini opcional (sin nombre ni edad)
src/backend/storage.py                → JSON en DATA_DIR (carreras, perfiles, config)
```

## Architecture

### System Components

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend Layer (Client)                   │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐    │
│  │   View       │  │   State      │  │   Navigation    │    │
│  │   Layer      │  │   Management │  │   Layer         │    │
│  │ - Welcome    │  │ - Session    │  │ - Progress      │    │
│  │ - Onboarding │  │ - Profile    │  │ - Breadcrumbs   │    │
│  │ - Exploration│  │ - Recommendations│  │ - Back/Next   │    │
│  │ - Results    │  │ - Comparison │  │ - Hash routing  │    │
│  │ - Details    │  │ - Family share│  └─────────────────┘    │
│  │ - Compare    │  └──────────────┘                         │
│  └──────────────┘                                            │
│                                                              │
│  ┌────────────────────────────────────────────────────┐     │
│  │              UI Components                         │     │
│  │ - Chat interface (primary)                        │     │
│  │ - Cards (recommendations)                         │     │
│  │ - Forms (inputs, chips, radio, checkboxes)       │     │
│  │ - Progress indicators                             │     │
│  │ - Modals (info, family summary)                   │     │
│  └────────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                    Business Logic Layer                      │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐    │
│  │   Chatbot    │  │   Analysis   │  │   Recommendation│    │
│  │   Engine     │  │   Logic      │  │   Engine        │    │
│  │ - Conversation│  │ - Interest  │  │ - Matching    │    │
│  │ - Question   │  │ - Profile   │  │ - Filtering   │    │
│  │ - Flow       │  │ - Budget    │  │ - Sorting     │    │
│  │   management │  │   analysis  │  │ - Top 3       │    │
│  └──────────────┘  └──────────────┘  └─────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                    Data Layer                                │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐    │
│  │   Storage    │  │   Data       │  │   API           │    │
│  │   Layer      │  │   Source     │  │   Layer         │    │
│  │ - Local      │  │ - CSV (40    │  │ - Gemini API    │    │
│  │   storage    │  │   carreras)  │  │   (chatbot)     │    │
│  │ - Session    │  │ - CSV (10    │  │ - Future:       │    │
│  │   persistence│  │   perfiles)  │  │   Database      │    │
│  └──────────────┘  └──────────────┘  └─────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

### Data Flow

```
User Input → Chatbot Engine → Analysis Logic → Recommendation Engine → Results
     ↑                                                                            ↓
     └──────────────────────── State Management ────────────────────────────────┘
```

### Component Dependencies

- **View Layer** depends on State Management for data
- **Navigation Layer** depends on View Layer for route definitions
- **Chatbot Engine** depends on Analysis Logic for question generation
- **Recommendation Engine** depends on Data Source for career data

---

## Components and Interfaces

### Core Components

#### 1. Chat Interface (Primary UI)

**Purpose**: Main interaction channel for all user flows

**Components**:
- Message history (scrollable)
- Input field (text/chips)
- Typing indicator
- Quick action buttons
- Progress indicator

**Interface**:
```
┌─────────────────────────────────┐
│  Header: Camino Real            │
│  ─────────────────────────────  │
│  Message 1                      │
│  Bot: Bienvenido...             │
│                                 │
│  Message 2                      │
│  User: Hola, me llamo Sofía     │
│                                 │
│  [Loading...]"Analizando..."   │
│                                 │
│  ┌───────────────────────────┐  │
│  │ Input: _________________  │  │
│  │ [Chips] [Btn Send]        │  │
│  └───────────────────────────┘  │
└─────────────────────────────────┘
```

**API**:
```javascript
// Send user message
chat.sendMessage(message, { type: 'text' | 'chip' })

// Show typing indicator
chat.showTyping()

// Display bot response
chat.addMessage({ sender: 'bot', content: string, buttons?: [] })

// Update progress
chat.updateProgress(step, total)
```

#### 2. Recommendation Card

**Purpose**: Display pathway recommendations

**Props**:
- `pathway`: Pathway object
- `compatibility`: 'alta' | 'media' | 'baja'
- `onViewDetails`: Callback
- `onCompare`: Callback

**Interface**:
```
┌──────────────────────────────┐
│  🎨 Diseño Gráfico            │
│  ─────────────────────────    │
│  Badge: Alta compatibilidad   │
│                               │
│  Carrera universitaria        │
│  5 años • S/ 600-2300/mes     │
│                               │
│  [Ver detalles]               │
└──────────────────────────────┘
```

#### 3. Progress Indicator

**Purpose**: Show workflow position (Req 9.3)

**Props**:
- `step`: number (1-5)
- `total`: 5
- `label`: nombre del paso

**Pasos fijos** y fases internas del chatbot que corresponden a cada uno:

| Paso | Nombre | Fases internas |
|---|---|---|
| 1 | Conociéndote | welcome, ask_name, ask_age, age_out |
| 2 | Explorando intereses | q1 (actividades), q1_follow (repregunta), q2 (cursos), q3 (situaciones), add_more |
| 3 | Tu perfil | summary (confirmar), edit, ask_budget |
| 4 | Tus caminos | results (tarjetas, detalles, comparación), no_data |
| 5 | Compartir | share |

**Interface**:
```
Estás en: Paso 2 de 5 - Explorando intereses
[■■□□□]
```

#### 5. Admin Panel (`/admin`, Req 11)

**Purpose**: Cargar y completar desde la web los datos que faltan y la configuración.

- **Estado**: carreras y perfiles cargados, completitud por campo y filas con errores
- **Carreras / Perfiles**: subir CSV (validación previa, reemplazar o combinar por ID), exportar CSV, lista con filtro "solo incompletos" y formulario generado desde `schema.py`; los campos vacíos se resaltan como "Por completar"
- **Configuración**: IA sí/no, API key (enmascarada), modelo, filtro de presupuesto, umbrales, cantidad de recomendaciones, rango de edad, minutos de sesión, textos
- Protegido por la cabecera `X-Admin-Token` cuando existe la variable `ADMIN_TOKEN`

#### 4. Comparison Table

**Purpose**: Compare multiple pathways side-by-side

**Props**:
- `pathways`: array of 3 pathways
- `priorities`: object (cost, duration importance)
- `onAdjustPriority`: Callback

**Interface**:
```
              │ Diseño Gráfico │ Marketing Digital │ Diseño Web
──────────────┼────────────────┼──────────────────┼─────────────
Tipo          │ Carrera        │ Carrera          │ Técnico
Duración      │ 5 años         │ 5 años           │ 3 años
Costo         │ S/ 600-2300    │ S/ 700-2400      │ S/ 350-900
Compatibilidad│ Alta ✅        │ Alta ✅          │ Alta ✅
```

### Data Models

#### Pathway (from CSV + completed in /admin)

Fuente de verdad: `src/backend/schema.py`. Los campos con `*` son obligatorios; el resto puede quedar vacío y mostrarse como "Por completar" en el panel y como "Dato no disponible" al estudiante.

```typescript
interface Pathway {
  id: string;                              // * C26
  nombre: string;                          // * Diseño Gráfico
  tipo: 'Carrera universitaria' | 'Programa técnico';   // *
  area: string;                            // * Arte y diseño
  duracion_anios: number;                  // * 5
  pension_mensual_min_soles_ref: number;   // * 600 (0 = existe opción gratuita)
  pension_mensual_max_soles_ref: number;   // * 2300
  requisitos?: string[];                   // ["Secundaria completa", ...]
  examen_admision?: 'Sí' | 'No' | 'Depende de la institución';  // Req 5.3, 10.3
  costos_adicionales?: string;             // uniformes, materiales (Req 5.3)
  intereses_relacionados?: string[];       // ["diseño", "arte", ...]
  fortalezas_relacionadas?: string[];      // ["creatividad", ...]
  salidas_laborales?: string[];            // Req 5.5, 10.2
  opcion_publica?: 'Sí' | 'No';            // Req 7.4
  becas?: string;                          // Req 7.4
  ejemplos_instituciones?: string;         // Req 5.4
  insercion_laboral_meses?: number;        // Req 7.3
  extra?: Record<string, string>;          // columnas del CSV no reconocidas
}

interface Perfil {           // manantial-perfiles.csv (formato real)
  id: string; edad?: number; grado?: string; ciudad?: string;
  intereses?: string[]; fortalezas?: string[];
  presupuesto_mensual_soles?: number; preferencia?: string;
  preocupacion?: string;       // → ejemplo "No eres la única persona..." (Req 7.2)
  nombre?: string; testimonio?: string;   // opcionales, se completan en /admin
  extra?: { "nota_Matemática": "AD", ... };  // notas por curso
}
```

En el CSV real, la carrera trae además `cursos_relacionados` (en el CSV), que se cruza con los cursos que el estudiante dice que le gustan (peso 0.1). `intereses_afines` se mapea a `intereses_relacionados`. Al cargar se deducen de la misma fila `examen_admision`, `costos_adicionales` y `opcion_publica` (pensión mínima 0); el resto queda "Por completar".

El cargador acepta separador `,` o `;`, BOM de Excel y alias de columnas (por ejemplo `carrera` → `nombre`, `costo_min` → `pension_mensual_min_soles_ref`).

#### Algoritmo de compatibilidad

```
areas_carrera  = taxonomía(area + nombre + intereses_relacionados)
area_score     = |areas_estudiante ∩ areas_carrera| / min(|areas_estudiante|, 2)
keyword_score  = min(coincidencias de palabras clave / 2, 1)
strength_score = min(coincidencias de fortalezas / 2, 1)      (si la carrera tiene fortalezas_relacionadas)
puntaje        = 100 · (0.5·area + 0.25·keyword + 0.25·strength)   ó   100 · (0.6·area + 0.4·keyword)
nivel          = alta ≥ umbral_alta (60) · media ≥ umbral_media (30) · baja
orden          = [asequible si hay presupuesto o preocupación económica] → puntaje + bonos
                 (+10 pública/beca y +5 pensión 0 con preocupación económica; +10 si dura ≤ 3 años y prefiere corta)
selección      = alta/media asequibles; si hay menos de 3, se completa con el resto (Req 4.2)
```

#### Student Profile

```typescript
interface StudentProfile {
  name: string;
  age: number;
  region: string;
  educationLevel: string;
  interests: {
    primary: string[];
    secondary: string[];
  };
  strengths: string[];
  budget: number | null;
  familyConcerns: string[];
  progress: {
    completedSteps: string[];
    currentStep: string;
  };
}
```

#### Session State

```typescript
interface SessionState {
  profile: StudentProfile | null;
  currentRecommendations: Pathway[] | null;
  comparisonPaths: Pathway[] | null;
  comparisonPriorities: {
    cost: number;  // 1-5
    duration: number; // 1-5
  };
}
```

### API Interfaces

#### REST API (implementada)

| Método | Ruta | Uso |
|---|---|---|
| GET | `/health` | Verificación |
| GET | `/api/public-config` | Minutos de sesión, si hay datos suficientes y los pasos |
| POST | `/api/chat` | `{state, message?, action?, value?}` → `{state, messages[], progress}` |
| POST | `/api/recommendations` | `{profile}` → recomendaciones (uso directo del motor) |
| GET | `/api/carreras/{id}` | Detalle en 4 secciones |
| POST | `/api/compare` | `{recommendations, priorities}` → ranking y mejor ajustado |
| GET | `/api/admin/schema` · `/api/admin/status` | Esquema de campos y completitud |
| GET · PUT · DELETE | `/api/admin/{carreras\|perfiles}[/{id}]` | Listar y editar filas |
| POST | `/api/admin/{kind}/upload?mode=replace\|merge&dry_run=1` | Subir CSV |
| GET | `/api/admin/{kind}/export` | Descargar CSV |
| GET · PUT | `/api/admin/config` | Configuración (API key enmascarada) |

Acciones de `/api/chat`: `init, start, age_continue, general_tips, confirm_profile, edit_profile, redo, budget, show_results, recalc, details, compare, priorities, share, back, restart`. Los mensajes pueden traer `buttons`, `chips` y un `payload` de tipo `recommendations | details | comparison | family_summary`.

#### Chatbot API (opcional - Google Gemini, se activa desde /admin)

```typescript
interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

interface ChatResponse {
  text: string;
  suggestedButtons?: ChatButton[];
}

interface ChatButton {
  title: string;
  value: string;
}

async function chatWithAI(messages: ChatMessage[]): Promise<ChatResponse>
```

#### Recommendation API (local logic)

```typescript
interface RecommendationRequest {
  interests: string[];
  strengths: string[];
  budget: number | null;
}

interface RecommendationResponse {
  recommendations: Pathway[];
  compatibilityScores: Record<string, number>;
}

function generateRecommendations(req: RecommendationRequest): RecommendationResponse
```

---

## Data Models

### User Profile (Complete)

```json
{
  "name": "Sofía",
  "age": 16,
  "region": "Lima",
  "educationLevel": "5.° de secundaria",
  "interests": {
    "primary": ["diseño", "redes sociales", "videos"],
    "secondary": ["ayudar a personas"]
  },
  "strengths": ["creatividad", "comunicación visual", "curiosidad"],
  "budget": 1000,
  "familyConcerns": ["diseño no da trabajo", "presión familiar"],
  "progress": {
    "completedSteps": ["welcome", "profile", "exploration"],
    "currentStep": "analysis"
  }
}
```

### Pathway Data (from manantial-carreras.csv)

```json
{
  "id": "C26",
  "name": "Diseño Gráfico",
  "type": "Carrera universitaria",
  "area": "Arte y diseño",
  "durationYears": 5,
  "costMin": 600,
  "costMax": 2300,
  "requirements": [
    "Secundaria completa",
    "Algunas instituciones piden prueba de aptitud"
  ],
  "coursesRelated": [],
  "interestsMatch": [
    "diseño",
    "arte",
    "creatividad",
    "tecnología"
  ],
  "careerOutcomes": [
    "Diseñador de marca",
    "Diseñador digital",
    "Ilustrador",
    "Diseñador de interfaces"
  ]
}
```

### Comparison Data

```json
{
  "pathway1": {
    "id": "C26",
    "name": "Diseño Gráfico",
    "compatibilityScore": 92,
    "priorityMatch": "costo: media, duración: media"
  },
  "pathway2": {
    "id": "C19",
    "name": "Marketing",
    "compatibilityScore": 88,
    "priorityMatch": "costo: alta, duración: media"
  },
  "pathway3": {
    "id": "C30",
    "name": "Diseño y Desarrollo Web",
    "compatibilityScore": 95,
    "priorityMatch": "costo: alta, duración: alta"
  }
}
```

### State Persistence (localStorage)

```json
{
  "sessionId": "uuid-v4",
  "profile": {
    "name": "Sofía",
    "age": 16,
    "region": "Lima",
    "interests": { ... },
    "strengths": [ ... ]
  },
  "recommendations": [ ... ],
  "comparison": { ... },
  "lastActive": "2024-01-15T10:30:00Z"
}
```

---

## Error Handling

### Network Errors

**Connection Lost**:
```
❌ Sin conexión
Verifica tu conexión y vuelve a intentar
[Reintentar]
```

**Timeout**:
```
⏱️ Tardó demasiado
El servidor está lento. ¿Intentar de nuevo?
[Reintentar] [Continuar sin datos en línea]
```

### Validation Errors

**Empty Name**:
```
El nombre debe tener al menos 2 caracteres
```

**Invalid Age**:
```
Este sistema está diseñado para estudiantes de 15-17 años,
pero puedo darte orientación general
```

### Business Logic Errors

**No Recommendations Found**:
```
🤔 Estamos buscando opciones
Por ahora no tenemos recomendaciones específicas para tu perfil.
¿Te gustaría ajustar tus intereses o fortalezas?
```

### User Experience Errors

**Progress Lost**:
```
⚠️ Parece que tu sesión expiró
No te preocupes, guardamos tu progreso
[Reanudar sesión]
```

### Error Handling Strategy

1. **Prevent**: Validate inputs before sending
2. **Catch**: Try-catch blocks around all async operations
3. **Recover**: Provide recovery paths for common errors
4. **Log**: Simple console logging for debugging
5. **User**: Clear, actionable error messages in Spanish

---

## Testing Strategy

### Unit Testing

**Component Tests**:
- Chat interface rendering
- Card display with different compatibility levels
- Progress indicator updates
- Form validation

**Logic Tests**:
- Recommendation algorithm (matching interests to pathways)
- Budget filtering logic
- Progress persistence
- Comparison prioritization

### Integration Testing

**User Flow Tests**:
- Complete onboarding flow
- Exploration with dynamic questions
- Recommendation generation
- Pathway comparison with priorities
- Family summary generation

**State Persistence**:
- Session recovery after refresh
- Progress saved across navigation
- Data consistency checks

### End-to-End Testing

**Scenario Tests**:
- Student completes full journey
- Student with economic concerns
- Student with family pressure
- Student with indecision

### Accessibility Testing

- Keyboard navigation (Tab, Enter, Arrow keys)
- Screen reader compatibility
- Color contrast (AA minimum)
- Focus indicators visible

### Performance Testing

- First Contentful Paint < 1s (3G)
- Time to Interactive < 3s (3G)
- Lighthouse score > 85
- Bundle size < 50KB

---

## Correctness Properties

A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.

### Property 1: Recommendation Relevance

*For any* student profile with documented interests and strengths, the system should generate at least 3 recommended pathways, ranked so that pathways matching at least one documented interest or strength come first. When fewer than 3 match, the list is completed with "baja" compatibility pathways (Req 4.2). Pathways outside the stated budget appear only to complete the 3 and are flagged as such.

**Validates: Requirements 4.1, 4.2, 4.3**

### Property 2: Cost Filtering Consistency

*For any* student profile where the student expresses economic concerns or provides a budget value, the system should rank first the pathways whose **minimum** monthly cost (configurable to maximum in /admin) is at or below the budget, should complete the list with others only when fewer than 3 qualify (flagging them as "puede superar tu presupuesto"), and should clearly indicate when budget filtering has been applied.

**Validates: Requirements 4.3, 7.4**

### Property 3: Progress Persistence

*For any* student session that is interrupted (close browser, timeout, network disconnect), the system should persist the student's progress state up to the last completed step, and when the same student returns within 30 minutes of inactivity, the system should restore their exact position in the workflow without requiring them to repeat previously completed steps.

**Validates: Requirements 9.2, 9.4**

### Property 4: Emotional Validation

*For any* student statement expressing uncertainty, pressure, or concern about their decision, the system should provide an empathetic response that validates the emotion (using language like "Es normal sentir...", "Muchos estudiantes...") **before** any other reply in that same turn, and then continue the flow without asking for extra confirmation.

**Validates: Requirements 7.1, 7.2**

### Property 5: Information Completeness

*For any* recommended pathway, when a student requests or views detailed information, the system should present all four core data sections (Requisitos, Duración, Costo, Salidas Laborales) using language appropriate for a 15-17 year old audience, and the system should not omit any data fields that are available in the source dataset for that pathway.

**Validates: Requirements 5.1, 5.2, 5.3, 5.4, 5.5, 5.6**

### Property 6: Comparison Context Awareness

*For any* comparison view initiated by a student, the system should dynamically highlight pathway differences based on the student's expressed priorities (cost, duration, etc.) and provide a clear indication of which pathway best matches their prioritized preferences, and the system should allow the student to adjust their priorities at any time during the comparison without losing their current comparison selection.

**Validates: Requirements 6.1, 6.2, 6.3, 6.4, 6.5, 6.6**

### Property 7: Data Source Fidelity

*For any* pathway recommendation, the system should use only the 40 pathways defined in the manantial-carreras.csv file, and for each recommended pathway, all displayed information (name, type, area, duration, costs, requirements, outcomes) should match exactly the values in the corresponding CSV row, with no interpolation or fabrication of data fields not present in the source.

**Validates: Requirements 10.1, 10.2, 10.3, 10.4**

### Property 8: Budget-Specific Recommendations

*For any* student profile that expresses economic concern, the system should prioritize pathways marked `opcion_publica = Sí`, with `becas` registered, or with a minimum pension of S/ 0, should show "🏛️ Hay opción pública" when applicable, and should explain that budget was considered. Without those fields completed in /admin, the property falls back to cost-based ordering only.

**Validates: Requirements 4.2, 7.4**

### Property 9: User Control and Navigation

*For any* step in the workflow, the system should provide clear navigation options to return to previous steps, modify responses, and skip to later steps if desired, and the system should maintain a persistent progress indicator that accurately reflects the student's current position in the 5-step workflow (Conociéndote → Explorando intereses → Tu perfil → Tus caminos → Compartir).

**Validates: Requirements 2.6, 9.3, 9.6**

### Property 10: Family-Friendly Output Quality

*For any* summary document generated for family sharing, the system should produce a well-structured document that includes the student's identified interests, the three recommended pathways with key details (type, duration, cost range, outcomes), and at least three reflective questions for family discussion, and the system should include a disclaimer that the document is informational and not a substitute for professional career counseling.

**Validates: Requirements 8.1, 8.2, 8.3, 8.4, 8.5**

### Property 11: Web-Completable Data

*For any* field defined in the schema that is missing from an uploaded CSV, the system should store it as empty, list it as "Por completar" in /admin, never show an invented value to the student, and keep any value completed by hand when a CSV is later merged by ID.

**Validates: Requirements 11.1, 11.2, 11.3, 11.4, 5.3, 10.3**
