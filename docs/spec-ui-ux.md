# UI/UX Design Document: Camino Real - Versión Ganadora

## Overview

**Camino Real** es un orientador vocacional diseñado para estudiantes de secundaria (15-17 años) en Perú. Esta herramienta normaliza la indecisión y guía a jóvenes mediante un chatbot que identifica fortalezas e intereses, luego recomienda al menos 3 caminos educativos con información clara y amigable.

### Vision Statement

Convertir la ansiedad de la toma de decisiones vocacionales en una experiencia empoderadora, normalizando la indecisión y proporcionando información realista + acción inmediata.

### Key UX Goals

1. **Claro**: El estudiante entiende cada paso sin jerga técnica
2. **Confiable**: Barra de compatibilidad en tiempo real que motiva
3. **Acción**: Roadmap emocional con pasos concretos para la próxima semana
4. **Incluyente**: Tarjeta para convencer a la familia que resuelve la preocupación principal

---

## Core Principles

### 1. Mobile-First Design
- 85% de estudiantes en Perú acceden principalmente desde celular
- Táctiles de 44x44px mínimo
- Diseño fluido que funciona en 3G

### 2. Progressive Disclosure
- Mostrar información gradually, never overwhelming
- Barra de compatibilidad avanza mientras hablas
- Roadmap se muestra solo al final

### 3. Emotional Safety
- Sin juicios en ningún momento
- Normalizar la indecisión
- Validar emociones antes de dar sugerencias

### 4. Visual Feedback
- Cada acción tiene una respuesta visual
- Barra de compatibilidad actualiza en tiempo real
- Animaciones suaves para mantener engagement

---

## User Flow

### Main Journey (5 Steps)

```
Step 1: Welcome (Conociéndote)
├── Bienvenida amigable
├── Pregunta: ¿Cómo te llamas? (2-30 caracteres)
├── Pregunta: ¿Cuántos años tienes? (14-18)
└── Confirmación de rango de edad

Step 2: Exploration (Explorando intereses)
├── Pregunta 1: ¿Qué actividades disfrutas en tu tiempo libre?
├── Pregunta 2: ¿Qué materias te gustan más y por qué?
├── Pregunta 3: ¿En qué situaciones te sientes más competente?
└── Opción: "No estoy seguro(a)" con ejemplos

Step 3: Profile (Tu perfil)
├── Resumen de intereses detectados
├── Pregunta opcional: ¿Cuánto podría invertir su familia al mes?
└── Confirmación: "¿Estás de acuerdo con tu perfil?"

Step 4: Results (Tus caminos)
├── Barra de compatibilidad en tiempo real
├── 3 recomendaciones con tarjetas visuales
├── Roadmap emocional: HOY, ESTA SEMANA, ESTE MES
├── Tarjeta "para convencer a tus papás" en cada recomendación

Step 5: Share (Compartir)
├── Botón "Compartir con mi familia"
├── Generación de resumen con Roadmap y Tarjetas
└── Opciones: Copiar, Imprimir, Descargar .txt
```

### Alternative Flows

```
Flow A: Economic Concerns
├── Student mentions "no tengo presupuesto"
├── System shows: "Entiendo, muchos estudiantes sienten lo mismo"
├── Shows testimonio: "Lucía (16, Puno) también estaba preocupada por el costo..."
├── Filters recommendations by public institutions and scholarships
└── Shows "🏛️ Hay opción pública" badges

Flow B: Family Pressure
├── Student says "mis papás quieren que estudie medicina"
├── System responds: "Es normal sentir presión en esta decisión"
├── Shows testimonio: "Sofía (17, Chiclayo) enfrentó la misma presión..."
├── Provides 3 phrases to explain choices to parents
└── Shows "Tarjeta para convencer a tus papás"

Flow C: Indecision
├── Student says "todavía no sé qué hacer"
├── System responds: "Muchos estudiantes están en la misma situación que tú"
├── Shows testimonio: "Mateo (15, Lima) también dudaba antes de empezar..."
├── Offers to explore interests gradually
└── Asks: "¿Qué te gustaría explorar hoy?"
```

---

## Visual Design System

### Color Palette

| Name | Hex | Usage |
|------|-----|-------|
| Primary | #4F46E5 | Botones principales, barra de compatibilidad (completada) |
| Primary Light | #818CF8 | Barra de compatibilidad (incompletada) |
| Success | #10B981 | "Alta compatibilidad", checkmarks |
| Warning | #F59E0B | "Media compatibilidad" |
| Danger | #EF4444 | "Baja compatibilidad" |
| Text Primary | #1F2937 | Texto principal |
| Text Secondary | #6B7280 | Texto secundario, labels |
| Background | #F9FAFB | Fondo general |
| Card | #FFFFFF | Tarjetas de recomendación |

### Typography

| Element | Font | Size | Weight | Usage |
|---------|------|------|--------|-------|
| H1 | Inter, system-ui | 28px | 700 | Títulos de sección |
| H2 | Inter, system-ui | 24px | 600 | Subtítulos |
| Body | Inter, system-ui | 16px | 400 | Texto principal |
| Caption | Inter, system-ui | 14px | 400 | Labels, tips |
| Code | Monospace | 14px | 400 | Datos técnicos |

### Spacing

| Component | Top | Right | Bottom | Left |
|-----------|-----|-------|--------|------|
| Container | 20px | 16px | 20px | 16px |
| Card | 16px | 16px | 16px | 16px |
| Button | 12px | 24px | 12px | 24px |

### Iconography

| Icon | Usage | Color |
|------|-------|-------|
| 🎯 | Compatibilidad, recomendaciones | Primary |
| 📊 | Comparación, estadísticas | Primary |
| 🚀 | Roadmap, acción | Success |
| 💰 | Costo, presupuesto | Warning |
| ⏱️ | Duración, tiempo | Primary |
| 🏛️ | Opción pública, becas | Success |
| 👨‍👩‍👧 | Familia, compartir | Primary |

---

## Key Components

### 1. Compatibility Bar (GANADOR)

**Purpose**: Visualizar en tiempo real qué tanto se adapta una carrera

**Location**: Top of results screen, above each recommendation

**Visual Design**:
```
┌────────────────────────────────────────────────────┐
│ 🎯 Compatibilidad con tus intereses: 78%           │
│ [███████████████████░░░░░░░░░░░░░░░░░] 78%        │
│ Basado en: Diseño Gráfico, Marketing Digital       │
└────────────────────────────────────────────────────┘
```

**States**:
- 0-30%: Barra roja (baja) - Warning color
- 31-60%: Barra amarilla (media) - Warning color
- 61-100%: Barra verde (alta) - Success color

**Animation**:
- Barra avanza progresivamente mientras hablas
- "Deduciendo..." → "78%" con transición suave (200ms)

**Accessibility**:
- Contrast ratio AA+ (4.5:1 mínimo)
- Screen reader friendly: "Compatibilidad 78 por ciento, alta"
- Keyboard navigable

---

### 2. Roadmap Emocional (GANADOR)

**Purpose**: Transformar recomendaciones en acción concreta

**Location**: Bottom of results screen, below recommendations

**Visual Design**:
```
┌────────────────────────────────────────────────────┐
│ 🚀 Próximos pasos:                                 │
├────────────────────────────────────────────────────┤
│ 1. HOY                                             │
│    → Comparte este resumen con tu familia          │
│    [Compartir con mi familia]                      │
├────────────────────────────────────────────────────┤
│ 2. ESTA SEMANA                                     │
│    → Visita 1 feria virtual gratuita               │
│    → Feria Carreras Perú (24-28 noviembre)        │
├────────────────────────────────────────────────────┤
│ 3. ESTE MES                                        │
│    → Habla con un egresado de tu carrera           │
│    → Te conecto con: Carlos (Sistemas, 2 años)    │
├────────────────────────────────────────────────────┤
│ 💡 Tip: No necesitas decidir HOY. Explora y pregunta.│
└────────────────────────────────────────────────────┘
```

**Content Rules**:
- HOY: Acción instantánea (< 5 minutos)
- ESTA SEMANA: Acción breve (15-30 minutos)
- ESTE MES: Acción profunda (entrevista, investigación)

**Variations**:
- **Económico**: "Busca becas en tu institución"
- **Familiar**: "Habla con tus papás usando esta tarjeta"
- **Indeciso**: "Explora 3 videos de egresados"

---

### 3. Family Card (GANADOR)

**Purpose**: Resolver la preocupación de familias sobre el valor de la carrera

**Location**: Inside each recommendation card, always visible

**Visual Design**:
```
┌────────────────────────────────────────────────────┐
│ 🎨 Diseño Gráfico                                  │
│ ─────────────────────────────────                  │
│ 🏆 Alta compatibilidad (85%)                       │
│                                                    │
│ Carrera universitaria • 5 años                     │
│ S/ 600-2300/mes                                    │
│                                                    │
│ 👨‍👩‍👧 Para convencer a tus papás:                  │
│ "El diseño gráfico tiene 83% de empleabilidad en   │
│  6 meses y salidas en marketing digital, una de   │
│  las áreas que más crece en Perú. Además, puedo    │
│  empezar con un programa técnico de 3 años y $0    │
│  mensual."                                         │
│                                                    │
│ [Ver detalles] [Comparar]                          │
└────────────────────────────────────────────────────┘
```

**Content Rules**:
- Máximo 3 frases
- Datos concretos (empleabilidad, crecimiento)
- Opción técnica como entrada baja
- Lenguaje simple, sin jerga

**Variations by Career**:
- **Carreras técnicas**: "Puedes empezar en 3 años, no 5"
- **Carreras artísticas**: "Tiene 83% de empleabilidad en 6 meses"
- **Carreras costosas**: "Hay opción pública con pensión 0"

---

### 4. Recommendation Card

**Purpose**: Mostrar cada carrera con toda la información relevante

**Visual Design**:
```
┌────────────────────────────────────────────────────┐
│ 🎨 Diseño Gráfico                                  │
│ ─────────────────────────────────                  │
│ 🏆 Alta compatibilidad (85%)                       │
│                                                    │
│ Carrera universitaria • 5 años                     │
│ S/ 600-2300/mes                                    │
│                                                    │
│ 💡 Intereses: diseño, arte, creatividad           │
│ 🎯 Fortalezas: creatividad, comunicación visual   │
│                                                    │
│ [Ver detalles] [Comparar]                          │
└────────────────────────────────────────────────────┘
```

**Info Sections**:
- Badge: Compatible (green) / Medium (yellow) / Low (red)
- Type: Carrera universitaria / Programa técnico
- Duration: X años
- Cost: S/ Y-Z/mes
- Interests matched (2-3)
- Strengths matched (2-3)

---

### 5. Progress Indicator

**Purpose**: Mostrar dónde está el estudiante en el proceso

**Visual Design**:
```
┌────────────────────────────────────────────────────┐
│ Estás en: Paso 2 de 5 - Explorando intereses       │
│ [●] Conociéndote [●] Explorando [○] Tu perfil     │
│      [○] Tus caminos    [○] Compartir             │
└────────────────────────────────────────────────────┘
```

**States**:
- Completed: Circle filled (●)
- Current: Circle filled + bold text
- Pending: Circle empty (○)

---

## Mobile-First Layout

### Screen Breakpoints

| Breakpoint | Width | Usage |
|------------|-------|-------|
| Mobile | < 480px | Teléfono pequeño |
| Mobile Lg | < 600px | Teléfono grande |
| Tablet | < 960px | Tablet pequeña |
| Desktop | >= 960px | Tablet grande, PC |

### Mobile Layout (320-480px)

```
┌─────────────────────────┐
│  Header                 │
│  ─────────────────────  │
│  Progress indicator     │
│  ─────────────────────  │
│  Main content           │
│  (chat or cards)        │
│  ─────────────────────  │
│  Input area             │
│  (if chat)              │
└─────────────────────────┘
```

### Tablet Layout (600-960px)

```
┌──────────────────────────────────────┐
│  Header                              │
│  ──────────────────────────────────  │
│  Main content (centered, wider)      │
│  ──────────────────────────────────  │
│  Input area                          │
└──────────────────────────────────────┘
```

---

## Interaction Patterns

### Chat Interaction

```
User: Me gusta programar
    ↓
[Typing indicator] (300ms)
    ↓
Bot: ¡Excelente! ¿Qué tipo de programas te gustaría crear?
    ↓
[Chips options]
    - Videojuegos
    - Apps móviles
    - Páginas web
    - Software de empresa
```

### Card Interaction

```
User taps card
    ↓
[Expand animation] (200ms)
    ↓
Details modal with 4 sections:
- Requisitos
- Duración
- Costo
- Salidas laborales
    ↓
[Back button] (persistent)
```

### Comparison Interaction

```
User has 2-3 cards selected
    ↓
Tap "Comparar"
    ↓
[Slide in comparison view]
    ↓
Show side-by-side with:
- Column 1: Pathway A
- Column 2: Pathway B
- Column 3: Pathway C
- Column 4: My Priorities
    ↓
[Adjust sliders for priorities]
    ↓
[Show best fit recommendation]
```

---

## Error States

### Network Error

```
┌────────────────────────────────────────────────────┐
│ ❌ Sin conexión                                    │
│ Verifica tu conexión y vuelve a intentar          │
│                                                    │
│ [Reintentar] [Continuar sin datos]                │
└────────────────────────────────────────────────────┘
```

### Empty State (No Recommendations)

```
┌────────────────────────────────────────────────────┐
│ 🤔 Estamos buscando opciones                      │
│ Por ahora no tenemos recomendaciones específicas   │
│ para tu perfil.                                    │
│                                                    │
│ ¿Te gustaría ajustar tus intereses o fortalezas?  │
│                                                    │
│ [Ajustar intereses] [Volver atrás]                │
└────────────────────────────────────────────────────┘
```

### Loading State

```
┌────────────────────────────────────────────────────┐
│ ⏳ Estoy buscando las mejores opciones para ti    │
│                                                    │
│ [━━━━━━━━━━━━━━━━━━━━]                             │
│                                                    │
│ Compatible con: Diseño Gráfico (78%)              │
│                Marketing Digital (72%)             │
│                Desarrollo Web (85%)                │
└────────────────────────────────────────────────────┘
```

---

## Accessibility

### WCAG 2.1 AA Compliance

| Requirement | Implementation |
|-------------|----------------|
| Color contrast | 4.5:1 mínimo (AA) |
| Keyboard navigation | Tab, Enter, Arrow keys support |
| Screen reader | aria-labels, semantic HTML |
| Focus indicators | Visible focus on all interactive elements |
| Responsive text | 200% zoom support |
| Touch targets | 44x44px mínimo |

### Keyboard Navigation

```
Tab: Next interactive element
Shift+Tab: Previous interactive element
Enter/Space: Activate button/card
Arrow Up/Down: Navigate in lists
Escape: Close modals
```

---

## Performance Targets

| Metric | Target | Measurement |
|--------|--------|-------------|
| First Contentful Paint | < 1s | Lighthouse |
| Time to Interactive | < 3s | Lighthouse |
| Lighthouse Score | > 85 | Lighthouse |
| Bundle Size | < 50KB | Network tab |
| Page Load (3G) | < 3s | DevTools |

---

## Testing Checklist

### Functional Testing
- [ ] All 5 user flows work end-to-end
- [ ] Compatibility bar updates in real-time
- [ ] Roadmap shows correct variations
- [ ] Family card shows appropriate text
- [ ] Navigation works with keyboard
- [ ] Mobile layout responsive

### Accessibility Testing
- [ ] All interactive elements keyboard accessible
- [ ] Screen reader reads correctly
- [ ] Color contrast AA compliant
- [ ] Focus indicators visible
- [ ] No time limits on interactions

### Performance Testing
- [ ] Lighthouse score > 85
- [ ] Bundle size < 50KB
- [ ] Works on 3G (slow network)
- [ ] Caches assets for offline

### Cross-Browser Testing
- [ ] Chrome (desktop + mobile)
- [ ] Safari (iOS)
- [ ] Firefox (desktop)
- [ ] Samsung Internet (Android)

---

## Mockups (Text-Based)

### Step 1: Welcome Screen

```
┌────────────────────────────────────────────────────┐
│  Camino Real 🧭                                     │
│  ─────────────────────────────────                 │
│                                                    │
│  Hola, ¿cómo te llamas?                            │
│                                                    │
│  [Nombre ____________________]                     │
│                                                    │
│  [Siguiente]                                       │
└────────────────────────────────────────────────────┘
```

### Step 4: Results Screen (Main View)

```
┌────────────────────────────────────────────────────┐
│  Estás en: Paso 4 de 5 - Tus caminos              │
│  ─────────────────────────────────                 │
│                                                    │
│  🎯 Compatibilidad con tus intereses: 85%         │
│  [████████████████████░░░░░░░░░░░░░░░░] 85%       │
│  Basado en: Diseño Gráfico, Marketing Digital     │
│                                                    │
│  ┌────────────────────────────────────────────┐   │
│  │ 🎨 Diseño Gráfico                          │   │
│  │ ───────────────────────────                │   │
│  │ 🏆 Alta compatibilidad (85%)               │   │
│  │                                            │   │
│  │ Carrera universitaria • 5 años             │   │
│  │ S/ 600-2300/mes                            │   │
│  │                                            │   │
│  │ 👨‍👩‍👧 Para convencer a tus papás:           │   │
│  │ "El diseño gráfico tiene 83% de empleabili...│   │
│  │                                            │   │
│  │ [Ver detalles] [Comparar]                  │   │
│  └────────────────────────────────────────────┘   │
│                                                    │
│  ┌────────────────────────────────────────────┐   │
│  │ 🚀 Próximos pasos:                         │   │
│  │ 1. HOY → Compartir con tu familia          │   │
│  │ 2. ESTA SEMANA → Visita feria virtual      │   │
│  │ 3. ESTE MES → Habla con egresado           │   │
│  └────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────┘
```

---

## Future Enhancements (Post-Hackathon)

1. **Geolocalización**: Filtrar carreras por ciudad
2. **Chatbot con IA**: Preguntas más dinámicas
3. **Seguimiento**: Track de decisiones y cambios
4. **Alumni network**: Conectarse con egresados
5. **Gamificación**: Badges por exploración completa

---

## Resources

### Design Tools
- Figma: For high-fidelity mockups
- Adobe Color: For color palette testing
- Lighthouse: For performance testing

### Components
- Inter font: Google Fonts
- Heroicons: For SVG icons
-Normalize.css: For consistent styling

### Accessibility
- axe-devtools: For automated testing
- WAVE: For manual testing
- Screen Reader: NVDA (Windows), VoiceOver (Mac)
