import { Component, computed, input } from '@angular/core';
import { Influences } from '../core/types';

/** Detector de influencias: cuánto de la conversación es tu voz, tu familia o tu entorno. Sin juzgar. */
@Component({
  selector: 'cr-influences',
  template: `
    @let d = data();
    <section class="card w-full" aria-label="Detector de influencias">
      <h3 class="text-lg font-bold">🧭 ¿De quién es la voz en tu decisión?</h3>
      @for (b of bars(); track b.label) {
        <div class="mt-2">
          <div class="flex justify-between text-sm"><span>{{ b.label }}</span><strong>{{ b.pct }}%</strong></div>
          <div class="h-2 w-full overflow-hidden rounded-full bg-brand-400/25" role="progressbar" aria-valuemin="0"
               aria-valuemax="100" [attr.aria-valuenow]="b.pct" [attr.aria-label]="b.label">
            <span class="block h-full rounded-full bg-brand-600 dark:bg-brand-400" [style.width.%]="b.pct"></span>
          </div>
        </div>
      }
      <div class="mt-4 grid gap-3 sm:grid-cols-2">
        @if (d.valoras.length) {
          <div>
            <p class="text-sm font-semibold">💚 Lo que tú valoras</p>
            <ul class="list-disc pl-5 text-sm">@for (v of d.valoras; track v) { <li>{{ v }}</li> }</ul>
          </div>
        }
        @if (d.aparece.length) {
          <div>
            <p class="text-sm font-semibold">🔁 Lo que más aparece en tu conversación</p>
            <ul class="list-disc pl-5 text-sm">@for (v of d.aparece; track v) { <li>{{ v }}</li> }</ul>
          </div>
        }
      </div>
      <p class="mt-3 text-sm muted">{{ d.lectura }}</p>
    </section>
  `,
})
export class InfluencesComponent {
  readonly data = input.required<Influences>();
  protected readonly bars = computed(() => {
    const r = this.data().reparto;
    return [
      { label: 'Tu voz', pct: r.tu_voz },
      { label: 'Familia', pct: r.familia },
      { label: 'Entorno', pct: r.entorno },
    ];
  });
}
