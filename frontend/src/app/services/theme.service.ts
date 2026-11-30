import { Injectable, signal } from '@angular/core';

const KEY = 'cr.theme';

/** Modo claro/oscuro manual (patrón de Prompto), respetando la preferencia del sistema al inicio. */
@Injectable({ providedIn: 'root' })
export class ThemeService {
  readonly dark = signal(document.documentElement.classList.contains('dark'));

  toggle(): void {
    const next = !this.dark();
    document.documentElement.classList.toggle('dark', next);
    try { localStorage.setItem(KEY, next ? 'dark' : 'light'); } catch { /* modo privado */ }
    this.dark.set(next);
  }
}
