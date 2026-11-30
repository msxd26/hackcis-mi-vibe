/** Contratos con el backend Flask de Camino Real (Hackaton/src/backend/app.py). */

export type Nivel = 'alta' | 'media' | 'baja';

export interface ChatButton { label: string; action: string; value?: unknown; }

export interface Recommendation {
  id: string; nombre: string; tipo?: string; area?: string;
  duracion_anios?: number | null; pension_min?: number | null; pension_max?: number | null;
  opcion_publica?: string | null; score: number; compatibilidad: Nivel; razones?: string[];
  intereses_match?: string[]; fortalezas_match?: string[]; dentro_presupuesto?: boolean;
  tarjeta_familia?: string;
  /** «Por lo que dijiste»: frases del estudiante que sostienen la recomendación. */
  evidencia?: Evidence[]; senales?: number; favorito?: boolean;
}

export interface Evidence { frase: string; senales: string[]; }

export interface Worry { id: string; label: string; icono: string; }
export interface SobremesaForm {
  nombre: string; carrera?: string; quien: string[]; preocupaciones: Worry[]; presupuestos: (number | null)[];
}
export interface Sobremesa {
  estudiante: { nombre?: string; carrera?: string; frase?: string | null; evidencia: Evidence[] };
  familia: { quien: string; preocupaciones: string[]; presupuesto: number | null };
  datos: { tema: string; icono: string; texto: string }[];
  cumple: boolean;
  alternativa: {
    id: string; nombre: string; tipo?: string; duracion_anios?: number | null; costo: string;
    porque?: string | null; misma_area: boolean;
  } | null;
}

export interface Details {
  id: string; nombre: string; tipo?: string; area?: string; requisitos: string[]; duracion: string;
  costo: {
    rango: string; examen_admision?: string | null; costos_adicionales?: string | null;
    ejemplos?: string | null; explicacion?: string;
  };
  salidas: string[]; opcion_publica?: string | null; becas?: string | null;
}

export interface ComparisonColumn {
  id: string; nombre: string; tipo?: string; duracion_anios?: number | null; costo: string;
  pension_min?: number | null; compatibilidad: Nivel; score: number; opcion_publica?: string | null; salidas: string[];
}
export interface Priorities { costo: number; duracion: number; compatibilidad: number; }
export interface Comparison {
  columnas: ComparisonColumn[]; prioridades?: Priorities | null;
  ajuste?: {
    ranking: { id: string; nombre: string; ajuste: number }[]; mejor: { id: string; nombre: string } | null;
    motivo?: string; pesos?: Priorities;
  };
}

export interface Roadmap { hoy: string[]; semana: string[]; mes: string[]; tip: string; variante?: string | null; }

export interface FamilySummary {
  text: string; preguntas: string[]; disclaimer?: string; nombre?: string; roadmap?: Roadmap;
  recomendaciones: { nombre: string; tipo: string; duracion: string; costo: string; salidas: string; compatibilidad: Nivel }[];
}

export interface Compat {
  score: number; nivel: Nivel; senales?: string[];
  top: { nombre: string; score: number; nivel: Nivel }[];
}

export type Payload =
  | { type: 'recommendations'; data: Recommendation[] }
  | { type: 'details'; data: Details }
  | { type: 'comparison'; data: Comparison }
  | { type: 'family_summary'; data: FamilySummary }
  | { type: 'roadmap'; data: Roadmap }
  | { type: 'compat'; data: Compat }
  | { type: 'sobremesa_form'; data: SobremesaForm }
  | { type: 'sobremesa'; data: Sobremesa };

export interface BotMessage {
  text?: string; buttons?: ChatButton[]; chips?: string[]; payload?: Payload;
  ia?: boolean; ia_analisis?: boolean;
}

export interface Progress { step: number; total: number; label: string; steps: string[]; }

export interface ChatResponse {
  state: unknown; messages: BotMessage[]; progress: Progress; compat: Compat | null;
}

export type LogEntry =
  | { from: 'user'; text: string }
  | { from: 'notice'; text: string }
  | { from: 'bot'; msg: BotMessage };

export interface PublicConfig { session_timeout_min: number; total_carreras: number; data_ready: boolean; steps: string[]; }

/** Envío desde un componente hijo hacia el chat. */
export interface SendRequest { message?: string | null; action?: string | null; value?: unknown; echo?: string | null; }

// ---------------------------------------------------------------- admin
export type FieldType = 'text' | 'longtext' | 'number' | 'list' | 'choice' | 'secret';
export interface FieldDef {
  key: string; label: string; type: FieldType; required?: boolean; help?: string; options?: string[];
  default?: unknown;
}
export interface Schema { carreras: FieldDef[]; perfiles: FieldDef[]; config: FieldDef[]; }
export type Kind = 'carreras' | 'perfiles';
export type Row = Record<string, unknown> & { id?: string; nombre?: string; _faltantes: string[]; _errores: string[]; extra?: unknown };

export interface LlmStatus { ok: boolean | null; cuando: string | null; modelo: string | null; uso: string | null; detalle: string | null; }
export interface KindStatus {
  total: number; faltantes_por_campo: Record<string, number>; filas_con_errores: { id?: string; errores: string[] }[];
}
export interface AdminStatus {
  carreras: KindStatus; perfiles: KindStatus;
  config: { llm_listo: boolean; llm_activo: boolean; llm_ultima: LlmStatus };
}
export interface UploadCheck { rows: number; unmapped_columns: string[]; errors: { fila: number; id?: string; errores: string[] }[]; }
export interface LlmTest extends LlmStatus { respuesta?: string; aviso?: string; }
export interface LlmModels { ok: boolean; modelos: string[]; detalle: string; recomendado?: string; }
