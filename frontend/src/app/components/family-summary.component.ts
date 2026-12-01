import { Component, ElementRef, input, signal, viewChild } from '@angular/core';
import { FamilySummary } from '../core/types';

/** Resumen para la familia: copiar, imprimir/PDF, descargar .txt y compartir (Req 8). */
@Component({
  selector: 'cr-family-summary',
  template: `
    <div #box class="w-full">
      <pre class="whitespace-pre-wrap rounded-2xl border border-gray-200 bg-white p-4 font-sans text-sm dark:border-gray-700 dark:bg-gray-900">{{ data().text }}</pre>
      <div class="no-print mt-2 flex flex-wrap gap-2">
        <button type="button" class="btn btn-primary" (click)="copy()">📋 {{ copied() }}</button>
        <button type="button" class="btn" (click)="print()">🖨️ Imprimir / PDF</button>
        <button type="button" class="btn" (click)="download()">⬇️ Descargar .txt</button>
        @if (canShare) { <button type="button" class="btn" (click)="share()">📤 Compartir</button> }
      </div>
    </div>
  `,
})
export class FamilySummaryComponent {
  readonly data = input.required<FamilySummary>();
  private readonly box = viewChild.required<ElementRef<HTMLElement>>('box');
  protected readonly copied = signal('Copiar');
  protected readonly canShare = typeof navigator !== 'undefined' && 'share' in navigator;

  async copy(): Promise<void> {
    try { await navigator.clipboard.writeText(this.data().text); this.copied.set('¡Copiado!'); }
    catch { this.copied.set('Selecciona el texto y cópialo'); }
  }

  print(): void {
    document.querySelectorAll('.print-target').forEach((n) => n.classList.remove('print-target'));
    this.box().nativeElement.classList.add('print-target');
    window.print();
  }

  download(): void {
    const url = URL.createObjectURL(new Blob([this.data().text], { type: 'text/plain;charset=utf-8' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'pathfinder-reporte-familiar.txt';
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  share(): void {
    navigator.share({ title: 'Mi reporte PathFinder', text: this.data().text }).catch(() => undefined);
  }
}
