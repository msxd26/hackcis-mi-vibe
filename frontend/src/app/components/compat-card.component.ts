import { Component, input } from '@angular/core';
import { Compat } from '../core/types';

/** Respuesta a «¿Qué tanto me adapta?»: señales que tenemos y caminos que se perfilan, sin porcentajes. */
@Component({
  selector: 'cr-compat-card',
  template: `
    @let c = data();
    <div class="card w-full">
      <p class="font-semibold">🎯 Lo que sé de ti hasta ahora</p>
      @if (c.senales?.length) {
        <div class="mt-2 flex flex-wrap gap-1.5">
          @for (s of c.senales; track s) { <span class="rounded-full bg-brand-50 px-2.5 py-0.5 text-sm dark:bg-gray-800">{{ s }}</span> }
        </div>
      }
      @if (c.top.length) {
        <p class="mt-3 text-sm font-semibold">Caminos que se perfilan</p>
        <ol class="mt-1 list-decimal pl-5 text-sm">@for (t of c.top; track t.nombre) { <li>{{ t.nombre }}</li> }</ol>
      }
      <p class="mt-2 text-sm muted">Mientras más me cuentes, mejor puedo explicarte por qué te recomiendo cada uno.</p>
    </div>
  `,
})
export class CompatCardComponent {
  readonly data = input.required<Compat>();
}
