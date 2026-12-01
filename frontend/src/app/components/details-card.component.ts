import { NgTemplateOutlet } from '@angular/common';
import { Component, input } from '@angular/core';
import { Details } from '../core/types';
import { areaIcon } from '../core/format';

/**
 * Un camino contado como una vida, no como una ficha: cómo sería tu día → lo que te va a pedir
 * (reality check) → cómo llegar (career GPS) → datos prácticos (plegados, para quien los quiera).
 */
@Component({
  selector: 'cr-details-card',
  template: `
    @let d = details();
    <article class="card w-full">
      <h3 class="text-lg font-bold">{{ icon(d.area) }} {{ d.nombre }}</h3>
      <p class="text-sm muted">{{ d.tipo }} · {{ d.duracion }} · {{ d.costo.rango }}/mes</p>

      @if (d.vida; as v) {
        <section class="mt-4" aria-label="Cómo sería tu vida aquí">
          <h4 class="font-bold">Cómo sería tu vida aquí</h4>
          @if (v.dia) { <p class="mt-1">{{ v.dia }}</p> }
          @if (v.problemas) { <p class="mt-2 text-sm"><strong>Qué problemas resuelves:</strong> {{ v.problemas }}</p> }
          @if (v.personas) { <p class="mt-1 text-sm"><strong>Quiénes lo disfrutan:</strong> {{ v.personas }}</p> }
          @if (v.trabajos.length) { <p class="mt-1 text-sm"><strong>Dónde podrías trabajar:</strong> {{ v.trabajos.join(', ') }}</p> }
        </section>
      }

      @if (d.reality; as rc) {
        <section class="mt-4 rounded-xl bg-brand-50 p-3 dark:bg-gray-800" aria-label="Lo que te va a pedir">
          <h4 class="font-bold">Lo que te va a pedir</h4>
          <div class="mt-1 grid gap-3 sm:grid-cols-2">
            <div>
              <p class="text-sm font-semibold text-alta dark:text-emerald-300">Lo que engancha</p>
              <ul class="list-disc pl-5 text-sm">@for (x of rc.atractivo; track $index) { <li>{{ x }}</li> }</ul>
            </div>
            <div>
              <p class="text-sm font-semibold text-media dark:text-amber-300">Lo que cuesta</p>
              <ul class="list-disc pl-5 text-sm">@for (x of rc.desafiante; track $index) { <li>{{ x }}</li> }</ul>
            </div>
          </div>
          @if (rc.preguntas.length) {
            <p class="mt-2 text-sm"><strong>Pregúntate:</strong> {{ rc.preguntas[0] }}</p>
          }
        </section>
      }

      @if (d.gps; as g) {
        <section class="mt-4" aria-label="Cómo llegar">
          <h4 class="font-bold">Cómo llegar a {{ g.meta.toLowerCase() }}</h4>
          <p class="text-xs muted">No hay una sola ruta:</p>
          <div class="mt-2 grid gap-2 sm:grid-cols-2">
            @for (r of g.rutas; track r.letra) {
              <div class="rounded-xl border border-gray-200 p-3 dark:border-gray-700">
                <p class="text-sm font-bold">Ruta {{ r.letra }}</p>
                <p class="mt-1 text-sm">{{ r.pasos.join(' → ') }}</p>
                @if (r.duracion || r.desde) {
                  <p class="mt-1 text-xs muted">{{ r.duracion ?? '' }}{{ r.duracion && r.desde ? ' · ' : '' }}{{ r.desde ?? '' }}</p>
                }
              </div>
            }
          </div>
        </section>
      }

      <details class="mt-4 rounded-xl border border-gray-200 p-3 dark:border-gray-700">
        <summary class="cursor-pointer font-semibold">Datos prácticos: requisitos, costos y becas</summary>
        <h4 class="mt-2 text-sm font-semibold">Requisitos</h4>
        <ng-container *ngTemplateOutlet="list; context: { $implicit: d.requisitos }" />
        @if (d.costo.examen_admision) { <p class="text-sm">Examen de admisión: <strong>{{ d.costo.examen_admision }}</strong></p> }
        <h4 class="mt-2 text-sm font-semibold">Costo</h4>
        <p class="text-sm">Pensión mensual: <strong>{{ d.costo.rango }}</strong></p>
        @if (d.costo.explicacion) { <p class="text-sm muted">{{ d.costo.explicacion }}</p> }
        @if (d.costo.ejemplos) { <p class="text-sm muted">Ejemplos: {{ d.costo.ejemplos }}</p> }
        @if (d.costo.costos_adicionales) { <p class="text-sm muted">Otros gastos: {{ d.costo.costos_adicionales }}</p> }
        @if (d.opcion_publica === 'Sí') { <p class="text-sm">Existe opción pública.</p> }
        @if (d.becas) { <p class="text-sm">Becas: {{ d.becas }}</p> }
        @if (!d.vida && d.salidas.length) {
          <h4 class="mt-2 text-sm font-semibold">Salidas laborales</h4>
          <ng-container *ngTemplateOutlet="list; context: { $implicit: d.salidas }" />
        }
        @if (d.reality?.nota) { <p class="mt-2 text-xs muted">{{ d.reality?.nota }}</p> }
      </details>
    </article>

    <ng-template #list let-items>
      @if (items?.length) {
        <ul class="mt-1 list-disc pl-5 text-sm">@for (x of items; track $index) { <li>{{ x }}</li> }</ul>
      } @else {
        <p class="text-sm italic muted">Dato no disponible. Consulta con la institución.</p>
      }
    </ng-template>
  `,
  imports: [NgTemplateOutlet],
})
export class DetailsCardComponent {
  readonly details = input.required<Details>();
  protected readonly icon = areaIcon;
}
