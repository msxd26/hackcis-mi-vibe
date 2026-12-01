import { Component, computed, input } from '@angular/core';

/**
 * «Lo que voy descubriendo de ti» en tiempo real: señales reales extraídas de lo que cuenta el estudiante.
 * No muestra carreras ni porcentajes: la orientación vocacional ocurre después del descubrimiento.
 */
@Component({
  selector: 'cr-signals-panel',
  template: `
    @if (senales(); as s) {
      <div class="mt-2 rounded-xl bg-brand-50 px-3 py-2 dark:bg-gray-800" role="group" aria-label="Lo que voy descubriendo de ti">
        <div class="mb-1 flex justify-between gap-2 text-sm">
          <span>✨ Lo que voy descubriendo de ti</span>
          <strong class="text-brand-700 dark:text-brand-300">{{ thinking() ? 'Escuchando…' : s.length + (s.length === 1 ? ' señal' : ' señales') }}</strong>
        </div>
        <div class="h-2 w-full overflow-hidden rounded-full bg-brand-400/25" role="progressbar" aria-valuemin="0" aria-valuemax="10"
             [attr.aria-valuenow]="s.length" [attr.aria-label]="s.length + ' señales sobre ti'">
          <span class="block h-full rounded-full bg-brand-600 transition-[width] duration-300 dark:bg-brand-400" [style.width.%]="fill()"></span>
        </div>
        @if (latest().length) {
          <div class="mt-1.5 flex flex-wrap gap-1">
            @for (x of latest(); track x) { <span class="rounded-full bg-white px-2 py-0.5 text-xs dark:bg-gray-900">{{ x }}</span> }
          </div>
        }
      </div>
    }
  `,
})
export class SignalsPanelComponent {
  readonly senales = input<string[] | null>(null);
  readonly thinking = input(false);
  protected readonly fill = computed(() => Math.min(100, ((this.senales()?.length ?? 0) / 10) * 100));
  protected readonly latest = computed(() => (this.senales() ?? []).slice(-6));
}
