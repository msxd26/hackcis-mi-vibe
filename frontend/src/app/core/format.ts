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

/** Niveles en palabras (sin porcentajes: un % alto en 3 carreras no ayuda a decidir). */
export const LEVEL: Record<Nivel, { icon: string; label: string }> = {
  alta: { icon: '🎯', label: 'Muy compatible' },
  media: { icon: '👍', label: 'Compatible' },
  baja: { icon: '🔍', label: 'Para explorar' },
};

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
