import { NgTemplateOutlet } from '@angular/common';
import { Component, input } from '@angular/core';
import { Details } from '../core/types';
import { areaIcon } from '../core/format';

/** Detalle de un camino: Requisitos, Duración, Costo, Salidas laborales, Reality Check y Career GPS. */
@Component({
  selector: 'cr-details-card',
  template: `
    @let d = details();
    <article class="card w-full">
      <h3 class="text-lg font-bold">{{ icon(d.area) }} {{ d.nombre }}</h3>
      <p class="text-sm muted">{{ d.tipo }} · {{ d.area }}</p>

      <section class="mt-3">
        <h4 class="font-semibold">📋 Requisitos</h4>
        <ng-container *ngTemplateOutlet="list; context: { $implicit: d.requisitos }" />
        @if (d.costo.examen_admision) { <p class="text-sm">Examen de admisión: <strong>{{ d.costo.examen_admision }}</strong></p> }
      </section>

      <section class="mt-3">
        <h4 class="font-semibold">⏱️ Duración</h4>
        <p class="text-sm">{{ d.duracion }}</p>
      </section>

      <section class="mt-3">
        <h4 class="font-semibold">💰 Costo</h4>
        <p class="text-sm">Pensión mensual: <strong>{{ d.costo.rango }}</strong></p>
        @if (d.costo.explicacion) { <p class="text-sm muted">{{ d.costo.explicacion }}</p> }
        @if (d.costo.ejemplos) { <p class="text-sm muted">Ejemplos: {{ d.costo.ejemplos }}</p> }
        @if (d.costo.costos_adicionales) { <p class="text-sm muted">Otros gastos: {{ d.costo.costos_adicionales }}</p> }
        @if (d.opcion_publica === 'Sí') { <p class="text-sm">🏛️ Existe opción pública</p> }
        @if (d.becas) { <p class="text-sm">🎓 Becas: {{ d.becas }}</p> }
      </section>

      <section class="mt-3">
        <h4 class="font-semibold">💼 Salidas laborales</h4>
        <ng-container *ngTemplateOutlet="list; context: { $implicit: d.salidas }" />
      </section>

      @if (d.reality; as rc) {
        <section class="mt-4 rounded-xl border border-gray-200 p-3 dark:border-gray-700" aria-label="Reality check">
          <h4 class="font-bold">🔍 Reality check</h4>
          <p class="mt-2 text-sm font-semibold">Lo atractivo</p>
          <ul class="text-sm">@for (x of rc.atractivo; track $index) { <li>✅ {{ x }}</li> }</ul>
          <p class="mt-2 text-sm font-semibold">Lo desafiante</p>
          <ul class="text-sm">@for (x of rc.desafiante; track $index) { <li>⚠️ {{ x }}</li> }</ul>
          <p class="mt-2 text-sm font-semibold">Antes de elegir, pregúntate</p>
          <ul class="text-sm">@for (x of rc.preguntas; track $index) { <li>🤔 {{ x }}</li> }</ul>
          <p class="mt-2 text-xs muted">{{ rc.nota }}</p>
        </section>
      }

      @if (d.gps; as g) {
        <section class="mt-4" aria-label="Career GPS">
          <h4 class="font-bold">🗺️ Career GPS · Meta: {{ g.meta }}</h4>
          <p class="text-xs muted">No hay una sola ruta. Estas salen de los caminos de nuestra base:</p>
          <div class="mt-2 grid gap-2 sm:grid-cols-2">
            @for (r of g.rutas; track r.letra) {
              <div class="rounded-xl bg-brand-50 p-3 dark:bg-gray-800">
                <p class="text-sm font-bold">Ruta {{ r.letra }}</p>
                <ol class="mt-1 text-sm">
                  @for (p of r.pasos; track $index; let last = $last) {
                    <li>{{ p }}</li>
                    @if (!last) { <li aria-hidden="true" class="muted">↓</li> }
                  }
                </ol>
                @if (r.duracion || r.desde) {
                  <p class="mt-1 text-xs muted">{{ r.duracion ?? '' }}{{ r.duracion && r.desde ? ' · ' : '' }}{{ r.desde ?? '' }}</p>
                }
              </div>
            }
          </div>
        </section>
      }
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
