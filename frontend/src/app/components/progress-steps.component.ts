import { Component, input } from '@angular/core';
import { Progress } from '../core/types';

/** «Dónde estás»: 5 pasos fijos (Req 9.3, spec-ui-ux §5). ● completado, ◉ actual, ○ pendiente. */
@Component({
  selector: 'cr-progress-steps',
  template: `
    @if (progress(); as p) {
      <div aria-live="polite">
        <p class="text-xs muted">Estás en: Paso {{ p.step }} de {{ p.total }} - {{ p.label }}</p>
        <ol class="mt-1.5 grid grid-cols-5 gap-1">
          @for (name of p.steps; track name; let i = $index) {
            <li class="relative flex flex-col items-center gap-0.5 text-center text-[11px]"
                [attr.aria-current]="i + 1 === p.step ? 'step' : null">
              @if (i > 0) {
                <span class="absolute right-1/2 top-[11px] h-0.5 w-full"
                      [class]="i + 1 <= p.step ? 'bg-brand-600 dark:bg-brand-400' : 'bg-gray-200 dark:bg-gray-700'"></span>
              }
              <span class="relative z-10 grid h-6 w-6 place-items-center rounded-full border-2 text-[11px] font-bold"
                    [class]="i + 1 < p.step ? 'border-brand-600 bg-brand-600 text-white dark:border-brand-400 dark:bg-brand-400 dark:text-gray-950'
                           : i + 1 === p.step ? 'border-brand-600 bg-white text-brand-700 ring-4 ring-brand-50 dark:bg-gray-900 dark:text-brand-300 dark:ring-brand-900'
                           : 'border-gray-200 bg-white text-gray-400 dark:border-gray-700 dark:bg-gray-900'">
                {{ i + 1 < p.step ? '✓' : i + 1 }}
              </span>
              <span [class]="i + 1 === p.step ? 'font-bold' : 'muted max-[420px]:hidden'">{{ name }}</span>
            </li>
          }
        </ol>
      </div>
    }
  `,
})
export class ProgressStepsComponent {
  readonly progress = input<Progress | null>(null);
}
