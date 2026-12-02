import { Nivel } from './types';

export function money(v: number | null | undefined): string {
  return v === null || v === undefined ? '—' : 'S/ ' + Number(v).toLocaleString('es-PE');
}

export function range(a: number | null | undefined, b: number | null | undefined): string {
  if (a == null && b == null) return 'Dato no disponible';
  if (a === b || b == null) return money(a);
  return `${money(a)} – ${money(b)}`;
}

const AREA_ICON: Record<string, string> = {
  tecnolog: '💻', arte: '🎨', 'diseñ': '🎨', salud: '🩺', negocio: '📈', comunic: '📣', ingenier: '🛠️',
  cienc: '🔬', educ: '📚', social: '🤝', derecho: '⚖️', turism: '✈️', gastronom: '🍳', natur: '🌱',
  ambient: '🌱', deport: '⚽',
};

export function areaIcon(area?: string | null): string {
  const a = (area || '').toLowerCase();
  for (const k of Object.keys(AREA_ICON)) if (a.includes(k)) return AREA_ICON[k];
  return '🎓';
}

/**
 * Niveles en palabras, sin porcentajes: describen cuántas señales de lo que contó el estudiante coinciden con la
 * opción. No son una medición científica ni una predicción.
 */
export const LEVEL: Record<Nivel, { icon: string; label: string }> = {
  alta: { icon: '🎯', label: 'Muchas coincidencias' },
  media: { icon: '👍', label: 'Algunas coincidencias' },
  baja: { icon: '🔍', label: 'Pocas coincidencias' },
};

/**
 * Pensión mensual referencial. S/ 0 significa que existe una opción pública sin pensión (no que estudiar no cueste
 * nada: puede haber matrícula, materiales o transporte).
 */
export function pension(min: number | null | undefined, max: number | null | undefined): string {
  if (min == null && max == null) return 'Dato no disponible';
  if (min === 0 && (max == null || max === 0)) return 'S/ 0 (opción pública)';
  if (min === 0) return `S/ 0 (pública) a ${money(max)}`;
  return range(min, max);
}

export function years(n: number | null | undefined): string {
  return n == null ? 'Dato no disponible' : `${n} ${n === 1 ? 'año' : 'años'}`;
}

/** «examen de admisión» → «Examen de admisión» (los requisitos del catálogo vienen en minúscula). */
export function capitalize(s: string): string {
  return s ? s.charAt(0).toUpperCase() + s.slice(1) : s;
}

/** Modo demo (?demo=1): muestra las etiquetas de IA que al estudiante no le aportan. */
export function isDemoMode(): boolean {
  try {
    if (new URLSearchParams(location.search).get('demo') === '1') sessionStorage.setItem('cr.demo', '1');
    return sessionStorage.getItem('cr.demo') === '1';
  } catch { return false; }
}

export function levelOf(n: Nivel | string | null | undefined) {
  return LEVEL[(n as Nivel)] ?? LEVEL.baja;
}
