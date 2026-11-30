import { Component, computed, input } from '@angular/core';
import { Compat } from '../core/types';

/**
 * «Lo que voy entendiendo de ti» en tiempo real: señales reales extraídas de lo que dice el estudiante
 * (no un porcentaje). La barra crece con cada señal nueva; debajo, los caminos que se perfilan.
 */
@Component({
  selector: 'cr-compat-panel',
  template: `
    @if (compat(); as c) {
      <div class="mt-2 rounded-xl bg-brand-50 px-3 py-2 dark:bg-gray-800" role="group" aria-label="Lo que voy entendiendo de ti">
        <div class="mb-1 flex justify-between gap-2 text-sm">
          <span>🎯 Lo que voy entendiendo de ti</span>
          <strong class="text-brand-700 dark:text-brand-300">{{ thinking() ? 'Escuchando…' : count() + (count() === 1 ? ' señal' : ' señales') }}</strong>
        </div>
        <div class="h-2 w-full overflow-hidden rounded-full bg-brand-400/25" role="progressbar" aria-valuemin="0" aria-valuemax="8"
             [attr.aria-valuenow]="count()" [attr.aria-label]="count() + ' señales sobre ti'">
          <span class="block h-full rounded-full bg-brand-600 transition-[width] duration-300 dark:bg-brand-400" [style.width.%]="fill()"></span>
        </div>
        @if (latest().length) {
          <div class="mt-1.5 flex flex-wrap gap-1">
            @for (s of latest(); track s) { <span class="rounded-full bg-white px-2 py-0.5 text-xs dark:bg-gray-900">{{ s }}</span> }
          </div>
        }
        @if (c.top.length) { <p class="mt-1 truncate text-xs muted">Se perfilan: {{ names() }}</p> }
      </div>
    }
  `,
})
export class CompatPanelComponent {
  readonly compat = input<Compat | null>(null);
  readonly thinking = input(false);
  protected readonly count = computed(() => this.compat()?.senales?.length ?? 0);
  protected readonly fill = computed(() => Math.min(100, (this.count() / 8) * 100));
  protected readonly latest = computed(() => (this.compat()?.senales ?? []).slice(-5));
  protected readonly names = computed(() => (this.compat()?.top ?? []).map((t) => t.nombre).join(', '));
}
