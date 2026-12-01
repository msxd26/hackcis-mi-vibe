import { Component, ElementRef, computed, input, signal, viewChild } from '@angular/core';
import { FamilySummary } from '../core/types';

/**
 * Guía para conversar en casa: la continuación de lo vivido, escrita en primera persona por el estudiante.
 * Se muestra como una carta por secciones (no como un bloque de texto) y se comparte, copia o imprime.
 */
@Component({
  selector: 'cr-family-summary',
  template: `
    <div #box class="w-full">
      <article class="rounded-2xl border border-gray-200 bg-white p-5 shadow-sm dark:border-gray-700 dark:bg-gray-900">
        @for (s of sections(); track $index) {
          @if (s.title) {
            <h4 class="mt-4 text-xs font-bold uppercase tracking-wider text-brand-700 first:mt-0 dark:text-brand-300">{{ s.title }}</h4>
          }
          @for (l of s.lines; track $index) {
            <p class="mt-1 text-sm leading-relaxed" [class.font-bold]="!s.title && $first" [class.text-lg]="!s.title && $first">{{ l }}</p>
          }
        }
      </article>
      <div class="no-print mt-2 flex flex-wrap gap-2">
        @if (canShare) { <button type="button" class="btn btn-primary" (click)="share()">Compartir con mi familia</button> }
        <button type="button" class="btn" [class.btn-primary]="!canShare" (click)="copy()">{{ copied() }}</button>
        <button type="button" class="btn" (click)="print()">Imprimir / PDF</button>
      </div>
    </div>
  `,
})
export class FamilySummaryComponent {
  readonly data = input.required<FamilySummary>();
  private readonly box = viewChild.required<ElementRef<HTMLElement>>('box');
  protected readonly copied = signal('Copiar');
  protected readonly canShare = typeof navigator !== 'undefined' && 'share' in navigator;

  /** El texto del servidor usa títulos en MAYÚSCULAS; los convertimos en secciones legibles. */
  protected readonly sections = computed(() => {
    const out: { title: string | null; lines: string[] }[] = [{ title: null, lines: [] }];
    for (const raw of this.data().text.split('\n')) {
      const line = raw.trim();
      if (!line || /^[=\-─_]{3,}$/.test(line)) continue;
      // «QUIÉN SOY» o «EL CAMINO QUE MÁS ENCAJA CONMIGO: Diseño Gráfico» → título (+ resto como primera línea)
      const m = /^([^•a-záéíóúñü]{8,}?)(?::\s*(.*))?$/.exec(line);
      if (m && /[A-ZÁÉÍÓÚÑ]{3}/.test(m[1])) {
        out.push({ title: m[1].trim(), lines: m[2] ? [m[2]] : [] });
      } else {
        out[out.length - 1].lines.push(line);
      }
    }
    return out.filter((s) => s.lines.length || s.title);
  });

  async copy(): Promise<void> {
    try { await navigator.clipboard.writeText(this.data().text); this.copied.set('¡Copiado!'); }
    catch { this.copied.set('Selecciona el texto y cópialo'); }
  }

  print(): void {
    document.querySelectorAll('.print-target').forEach((n) => n.classList.remove('print-target'));
    this.box().nativeElement.classList.add('print-target');
    window.print();
  }

  share(): void {
    navigator.share({ title: 'Mi guía PathFinder', text: this.data().text }).catch(() => undefined);
  }
}
