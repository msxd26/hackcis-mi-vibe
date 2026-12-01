import { Component, computed, input } from '@angular/core';

/**
 * «Te escucho»: las últimas señales reales que salen de lo que cuenta el estudiante.
 * Sin contadores ni barras (no es un test ni un puntaje) y sin carreras: eso llega después del descubrimiento.
 */
@Component({
  selector: 'cr-signals-panel',
  template: `
    @if (latest().length) {
      <div class="mt-2 flex flex-wrap items-center gap-1 text-xs" role="status" aria-label="Lo que voy notando de ti">
        <span class="muted">{{ thinking() ? 'Escuchando…' : 'Te escucho:' }}</span>
        @for (x of latest(); track x) { <span class="rounded-full bg-brand-50 px-2 py-0.5 dark:bg-gray-800">{{ x }}</span> }
      </div>
    }
  `,
})
export class SignalsPanelComponent {
  readonly senales = input<string[] | null>(null);
  readonly thinking = input(false);
  protected readonly latest = computed(() => (this.senales() ?? []).slice(-4));
}
