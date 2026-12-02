import { Component, input, signal } from '@angular/core';
import { Details } from '../core/types';
import { areaIcon, capitalize, pension, years } from '../core/format';

/**
 * Detalle de una opción de estudio, de lo esencial a lo complementario. Cada bloque dice de dónde viene:
 * - «Datos del catálogo»: duración, pensión, examen, requisitos y posibles trabajos (referenciales).
 * - «Por qué podría encajar contigo»: interpretación de PathFinder a partir de lo que contó el estudiante.
 * - «Ventajas y desafíos» y «Cómo es el trabajo» y «Otras rutas»: orientación general del área, no de una institución.
 * Lo que el catálogo no tiene se dice con claridad; nunca se rellena.
 *
 * Las tres secciones complementarias son acordeones semánticos: <button> con aria-expanded, aria-controls,
 * chevrón animado y estado visible. Se pueden abrir varias al mismo tiempo.
 */
@Component({
  selector: 'cr-details-card',
  template: `
    @let d = details();
    <article class="card w-full" [attr.aria-label]="'Detalles de ' + d.nombre">
      <p class="text-xs font-semibold uppercase tracking-wide muted">{{ d.tipo || 'Opción de estudio' }}@if (d.area) { · {{ d.area }} }</p>
      <h3 class="mt-0.5 text-lg font-bold leading-snug">{{ icon(d.area) }} {{ d.nombre }}</h3>

      <!-- 1. datos del catálogo -->
      <section class="mt-3" aria-labelledby="det-datos">
        <h4 id="det-datos" class="text-sm font-bold">Datos del catálogo <span class="font-normal muted">(referenciales)</span></h4>
        <dl class="mt-1.5 grid grid-cols-2 gap-2 text-sm">
          <div class="rounded-lg bg-surface-bg p-2 dark:bg-gray-800">
            <dt class="text-xs muted">Duración</dt>
            <dd class="font-semibold">{{ d.duracion_anios !== undefined ? years(d.duracion_anios) : d.duracion }}</dd>
          </div>
          <div class="rounded-lg bg-surface-bg p-2 dark:bg-gray-800">
            <dt class="text-xs muted">Pensión al mes</dt>
            <dd class="font-semibold">{{ d.pension_min !== undefined ? pension(d.pension_min, d.pension_max) : d.costo.rango }}</dd>
          </div>
          <div class="rounded-lg bg-surface-bg p-2 dark:bg-gray-800">
            <dt class="text-xs muted">Examen de admisión</dt>
            <dd class="font-semibold">{{ d.costo.examen_admision || 'Dato no disponible' }}</dd>
          </div>
          <div class="rounded-lg bg-surface-bg p-2 dark:bg-gray-800">
            <dt class="text-xs muted">Opción pública</dt>
            <dd class="font-semibold">{{ d.opcion_publica === 'Sí' ? 'Sí' : d.opcion_publica === 'No' ? 'No' : 'Dato no disponible' }}</dd>
          </div>
        </dl>
        @if (d.costo.explicacion) { <p class="mt-1.5 text-xs muted">{{ d.costo.explicacion }}</p> }
      </section>

      <!-- 2. interpretación de PathFinder -->
      @if (d.encaje; as e) {
        <section class="mt-4 border-l-4 border-brand-600 pl-3 dark:border-brand-400" aria-labelledby="det-encaje">
          <h4 id="det-encaje" class="text-sm font-bold text-brand-700 dark:text-brand-300">Por qué podría encajar contigo</h4>
          <p class="mt-0.5">{{ e.porque }}</p>
          @if (e.evidencia.length) {
            <ul class="mt-1 space-y-0.5 text-sm muted">
              @for (x of e.evidencia.slice(0, 2); track $index) { <li>Dijiste: "{{ x.frase }}"</li> }
            </ul>
          }
          <p class="mt-1 text-xs muted">Es una interpretación de PathFinder a partir de lo que contaste, no una certeza.</p>
        </section>
      }

      <!-- 3. requisitos y posibles trabajos (catálogo) -->
      <div class="mt-4 grid gap-4 sm:grid-cols-2">
        <section aria-labelledby="det-req">
          <h4 id="det-req" class="text-sm font-bold">Requisitos</h4>
          @if (d.requisitos.length) {
            <ul class="mt-1 list-disc pl-5 text-sm">@for (x of d.requisitos; track $index) { <li>{{ cap(x) }}</li> }</ul>
          } @else {
            <p class="mt-1 text-sm italic muted">Dato no disponible. Consúltalo con cada institución.</p>
          }
        </section>
        <section aria-labelledby="det-trabajos">
          <h4 id="det-trabajos" class="text-sm font-bold">Posibles trabajos</h4>
          @if (d.salidas.length) {
            <ul class="mt-1 list-disc pl-5 text-sm">@for (x of d.salidas; track $index) { <li>{{ x }}</li> }</ul>
            <p class="mt-1 text-xs muted">Son ejemplos de dónde podrías trabajar, no una garantía de empleo.</p>
          } @else {
            <p class="mt-1 text-sm italic muted">Dato no disponible.</p>
          }
        </section>
      </div>

      <!-- 4. siguiente paso -->
      @if (d.siguientes_pasos?.length) {
        <section class="mt-4 rounded-xl bg-brand-50 p-3 dark:bg-gray-800" aria-labelledby="det-pasos">
          <h4 id="det-pasos" class="text-sm font-bold">Siguiente paso para investigar</h4>
          <ol class="mt-1 list-decimal space-y-0.5 pl-5 text-sm">
            @for (x of d.siguientes_pasos; track $index) { <li>{{ x }}</li> }
          </ol>
        </section>
      }

      <!-- 5. secciones complementarias: acordeones semánticos con button explícito -->

      @if (d.reality; as rc) {
        <div class="mt-3 rounded-xl border border-gray-200 dark:border-gray-700">
          <!-- botón de control: semántico, con aria-expanded y aria-controls -->
          <button type="button"
                  class="flex min-h-11 w-full items-center justify-between gap-2 rounded-xl px-3 font-semibold
                         hover:bg-gray-50 focus-visible:outline-brand-600 dark:hover:bg-gray-800"
                  [attr.aria-expanded]="openReality()"
                  aria-controls="det-reality-body"
                  (click)="openReality.set(!openReality())">
            <span>{{ openReality() ? 'Ocultar ventajas y desafíos' : 'Ver ventajas y desafíos' }}</span>
            <span aria-hidden="true" class="text-lg transition-transform duration-200"
                  [class.rotate-180]="openReality()">⌄</span>
          </button>
          @if (openReality()) {
            <div id="det-reality-body" class="px-3 pb-3">
              <div class="grid gap-3 sm:grid-cols-2">
                <div>
                  <p class="text-sm font-semibold text-alta dark:text-emerald-300">Ventajas</p>
                  <ul class="list-disc pl-5 text-sm">@for (x of rc.atractivo; track $index) { <li>{{ x }}</li> }</ul>
                </div>
                <div>
                  <p class="text-sm font-semibold text-media dark:text-amber-300">Desafíos</p>
                  <ul class="list-disc pl-5 text-sm">@for (x of rc.desafiante; track $index) { <li>{{ x }}</li> }</ul>
                </div>
              </div>
              @if (rc.preguntas.length) { <p class="mt-2 text-sm"><strong>Pregúntate:</strong> {{ rc.preguntas[0] }}</p> }
              <p class="mt-2 text-xs muted">{{ rc.nota }}</p>
            </div>
          }
        </div>
      }

      @if (d.vida; as v) {
        <div class="mt-2 rounded-xl border border-gray-200 dark:border-gray-700">
          <button type="button"
                  class="flex min-h-11 w-full items-center justify-between gap-2 rounded-xl px-3 font-semibold
                         hover:bg-gray-50 focus-visible:outline-brand-600 dark:hover:bg-gray-800"
                  [attr.aria-expanded]="openVida()"
                  aria-controls="det-vida-body"
                  (click)="openVida.set(!openVida())">
            <span>{{ openVida() ? 'Ocultar cómo es el trabajo' : 'Ver cómo es el trabajo' }}</span>
            <span aria-hidden="true" class="text-lg transition-transform duration-200"
                  [class.rotate-180]="openVida()">⌄</span>
          </button>
          @if (openVida()) {
            <div id="det-vida-body" class="px-3 pb-3 text-sm">
              @if (v.dia) { <p><strong>Qué se hace:</strong> {{ v.dia }}</p> }
              @if (v.problemas) { <p class="mt-1"><strong>Para qué sirve:</strong> {{ v.problemas }}</p> }
              @if (v.personas) { <p class="mt-1"><strong>A quiénes suele gustarles:</strong> {{ v.personas }}</p> }
              <p class="mt-2 text-xs muted">Descripción general del área, no de una institución ni de un puesto concreto.</p>
            </div>
          }
        </div>
      }

      @if (d.gps; as g) {
        <div class="mt-2 rounded-xl border border-gray-200 dark:border-gray-700">
          <button type="button"
                  class="flex min-h-11 w-full items-center justify-between gap-2 rounded-xl px-3 font-semibold
                         hover:bg-gray-50 focus-visible:outline-brand-600 dark:hover:bg-gray-800"
                  [attr.aria-expanded]="openGps()"
                  aria-controls="det-gps-body"
                  (click)="openGps.set(!openGps())">
            <span>{{ openGps() ? 'Ocultar otras rutas para trabajar en ' + g.meta.toLowerCase()
                               : 'Ver otras rutas para trabajar en ' + g.meta.toLowerCase() }}</span>
            <span aria-hidden="true" class="text-lg transition-transform duration-200"
                  [class.rotate-180]="openGps()">⌄</span>
          </button>
          @if (openGps()) {
            <div id="det-gps-body" class="px-3 pb-3">
              <p class="text-xs muted">Opciones del catálogo que también llevan a ese tipo de trabajo:</p>
              <ul class="mt-2 grid gap-2 sm:grid-cols-2">
                @for (r of g.rutas; track r.letra) {
                  <li class="rounded-xl border border-gray-200 p-3 dark:border-gray-700">
                    <p class="text-sm">{{ r.pasos.join(' → ') }}</p>
                    @if (r.duracion || r.desde) {
                      <p class="mt-1 text-xs muted">{{ r.duracion ?? '' }}{{ r.duracion && r.desde ? ' · ' : '' }}{{ r.desde ?? '' }}</p>
                    }
                  </li>
                }
              </ul>
            </div>
          }
        </div>
      }

      @if (d.costo.costos_adicionales || d.becas || d.costo.ejemplos) {
        <section class="mt-3 text-sm" aria-label="Otros datos del catálogo">
          @if (d.costo.costos_adicionales) { <p><strong>Otros gastos:</strong> {{ d.costo.costos_adicionales }}</p> }
          @if (d.becas) { <p><strong>Becas:</strong> {{ d.becas }}</p> }
          @if (d.costo.ejemplos) { <p><strong>Ejemplos de instituciones:</strong> {{ d.costo.ejemplos }}</p> }
        </section>
      }
      @if (d.faltan?.length) {
        <p class="mt-3 text-xs muted"><strong>Aún no tenemos estos datos:</strong> {{ d.faltan!.join(', ') }}. Consúltalos directamente con cada institución.</p>
      }
    </article>
  `,
})
export class DetailsCardComponent {
  readonly details = input.required<Details>();
  protected readonly icon = areaIcon;
  protected readonly pension = pension;
  protected readonly years = years;
  protected readonly cap = capitalize;

  /** Estado de cada acordeón: cerrado por defecto, independientes entre sí. */
  readonly openReality = signal(false);
  readonly openVida = signal(false);
  readonly openGps = signal(false);
}
