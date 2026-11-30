import { NgTemplateOutlet } from '@angular/common';
import { Component, input } from '@angular/core';
import { Details } from '../core/types';
import { areaIcon } from '../core/format';

/** Detalle de un camino en 4 secciones: Requisitos, Duración, Costo y Salidas laborales (Req 5). */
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
