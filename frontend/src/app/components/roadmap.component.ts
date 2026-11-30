import { Component, computed, input, output } from '@angular/core';
import { Roadmap, SendRequest } from '../core/types';

/** Roadmap emocional HOY / ESTA SEMANA / ESTE MES (spec-req AC5, spec-ui-ux §2). */
@Component({
  selector: 'cr-roadmap',
  template: `
    <section class="card w-full" aria-label="Próximos pasos">
      <h3 class="mb-2 text-lg font-bold">🚀 Próximos pasos</h3>
      <ol>
        @for (s of steps(); track s.when; let i = $index) {
          <li class="border-t border-gray-200 py-3 dark:border-gray-700">
            <div class="flex items-center gap-2 font-extrabold tracking-wide text-brand-700 dark:text-brand-300">
              <span class="grid h-6 w-6 place-items-center rounded-full bg-brand-600 text-xs text-white dark:bg-brand-400 dark:text-gray-950">{{ i + 1 }}</span>
              {{ s.when }}
            </div>
            <ul class="mt-1 space-y-0.5 pl-8 text-sm">
              @for (t of s.items; track $index) { <li>→ {{ t }}</li> }
            </ul>
            @if (s.when === 'HOY') {
              <div class="mt-2 pl-8">
                <button type="button" class="btn btn-primary" (click)="send.emit({ action: 'share', echo: 'Compartir con mi familia' })">👨‍👩‍👧 Compartir con mi familia</button>
              </div>
            }
          </li>
        }
      </ol>
      @if (data().tip) {
        <p class="mt-1 rounded-xl bg-media-bg p-3 text-sm text-ink dark:bg-amber-950 dark:text-amber-100">💡 Tip: {{ data().tip }}</p>
      }
    </section>
  `,
})
export class RoadmapComponent {
  readonly data = input.required<Roadmap>();
  readonly send = output<SendRequest>();
  protected readonly steps = computed(() => {
    const d = this.data();
    return [
      { when: 'HOY', items: d.hoy },
      { when: 'ESTA SEMANA', items: d.semana },
      { when: 'ESTE MES', items: d.mes },
    ].filter((s) => s.items?.length);
  });
}
