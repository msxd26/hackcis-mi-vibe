import { FieldDef } from '../../core/types';

/** Valor del backend → texto del formulario (listas: una entrada por línea). */
export function toFormValue(f: FieldDef, v: unknown): string {
  if (v === null || v === undefined) return '';
  if (f.type === 'list') return Array.isArray(v) ? v.join('\n') : String(v);
  return String(v);
}

/** Texto del formulario → valor para el backend (vacío = null, igual que el panel original). */
export function fromFormValue(f: FieldDef, raw: string): unknown {
  const t = String(raw ?? '').trim();
  if (f.type === 'list') return t ? t.split('\n').map((s) => s.trim()).filter(Boolean) : null;
  if (f.type === 'number') return t === '' ? null : Number(t);
  return t === '' ? null : t;
}

export function isMissing(f: FieldDef, raw: string): boolean {
  return f.type !== 'choice' && String(raw ?? '').trim() === '';
}
