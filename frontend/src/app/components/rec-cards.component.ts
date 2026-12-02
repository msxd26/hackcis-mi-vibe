import { Component, input, output } from '@angular/core';
import { Recommendation, SendRequest } from '../core/types';
import { areaIcon, levelOf, pension, years } from '../core/format';

/**
 * Opciones de estudio recomendadas. Cada tarjeta muestra primero lo esencial —qué es y por qué podría encajar
 * (interpretación de PathFinder, con las palabras del estudiante)— y luego tres datos del catálogo con el mismo
 * orden en todas, para compararlas de un vistazo. El detalle completo se abre con «Ver detalles de esta opción».
 */
@Component({
  selector: 'cr-rec-cards',
  template: `
    <section class="w-full" aria-label="Opciones de estudio recomendadas">
      <header class="mb-2 rounded-xl bg-brand-50 px-3 py-2 dark:bg-gray-800">
        <h2 class="text-base font-bold">Opciones para explorar</h2>
        <p class="mt-0.5 text-sm">Son {{ recs().length }} posibilidades según lo que me contaste, no una elección definitiva: la decisión es tuya.</p>
        <p class="mt-0.5 text-sm muted">Las «coincidencias» indican cuánto se relaciona cada opción con lo que contaste. Es una interpretación de PathFinder, no un diagnóstico.</p>
      </header>

      <ol class="grid gap-3">
        @for (r of recs(); track r.id; let i = $index) {
          <li>
            <article class="card" [class.ring-2]="r.favorito" [class.ring-brand-600]="r.favorito" [attr.aria-labelledby]="'rec-' + r.id">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <p class="text-xs font-semibold uppercase tracking-wide muted">Opción {{ i + 1 }}@if (r.tipo) { · {{ r.tipo }} }</p>
                <span class="badge" [class]="'badge-' + r.compatibilidad">{{ lv(r.compatibilidad).icon }} {{ lv(r.compatibilidad).label }}</span>
              </div>
              <h3 [id]="'rec-' + r.id" class="mt-1 text-lg font-bold leading-snug">
                {{ icon(r.area) }} {{ r.nombre }}@if (r.favorito) { <span class="sr-only">(tu favorita)</span> ⭐ }
              </h3>

              <div class="mt-2 border-l-4 border-brand-600 pl-3 dark:border-brand-400">
                <p class="text-xs font-semibold text-brand-700 dark:text-brand-300">Por qué podría encajar contigo</p>
                <p class="mt-0.5">{{ r.porque || r.razones?.join(' · ') || 'Tiene pocas coincidencias con lo que contaste; la incluimos para que explores algo distinto antes de descartarlo.' }}</p>
                @if (r.evidencia?.[0]; as e) {
                  <p class="mt-1 text-sm italic muted">Dijiste: “{{ e.frase }}”</p>
                }
              </div>

              <dl class="mt-3 grid grid-cols-2 gap-2 text-sm sm:grid-cols-3">
                <div class="rounded-lg bg-surface-bg p-2 dark:bg-gray-800">
                  <dt class="text-xs muted">Duración</dt>
                  <dd class="font-semibold">{{ years(r.duracion_anios) }}</dd>
                </div>
                <div class="rounded-lg bg-surface-bg p-2 dark:bg-gray-800">
                  <dt class="text-xs muted">Pensión al mes</dt>
                  <dd class="font-semibold">{{ pension(r.pension_min, r.pension_max) }}</dd>
                </div>
                <div class="col-span-2 rounded-lg bg-surface-bg p-2 sm:col-span-1 dark:bg-gray-800">
                  <dt class="text-xs muted">Opción pública</dt>
                  <dd class="font-semibold">{{ publica(r.opcion_publica) }}</dd>
                </div>
              </dl>
              <p class="mt-1 text-xs muted">Datos referenciales del catálogo; pueden variar según la institución.</p>
              @if (r.dentro_presupuesto === false) {
                <p class="mt-1 text-sm">La pensión más baja supera el presupuesto que indicaste.</p>
              }

              <div class="mt-3 flex items-center justify-between gap-2">
                <!-- acción principal: única CTA prominente por tarjeta -->
                <button type="button" class="btn btn-primary"
                        (click)="send.emit({ action: 'details', value: r.id, echo: 'Quiero ver los detalles de ' + r.nombre })">
                  Ver detalles de esta opción
                </button>
                <!-- favorito: compacto, solo ícono con etiqueta accesible; no compite con la acción principal -->
                <button type="button"
                        class="min-h-11 min-w-11 rounded-full text-xl transition hover:bg-gray-100 dark:hover:bg-gray-700"
                        [attr.aria-pressed]="!!r.favorito"
                        [attr.aria-label]="r.favorito ? 'Quitar ' + r.nombre + ' de favoritas' : 'Marcar ' + r.nombre + ' como favorita'"
                        [title]="r.favorito ? 'Quitar de favoritas' : 'Marcar como favorita'"
                        (click)="send.emit({ action: 'favorite', value: r.id, echo: (r.favorito ? 'Quito ' : 'Marco ') + r.nombre + (r.favorito ? ' de favoritas' : ' como favorita') })">
                  {{ r.favorito ? '⭐' : '☆' }}
                </button>
              </div>
            </article>
          </li>
        }
      </ol>
    </section>
  `,
})
export class RecCardsComponent {
  readonly recs = input.required<Recommendation[]>();
  readonly send = output<SendRequest>();
  protected readonly icon = areaIcon;
  protected readonly lv = levelOf;
  protected readonly pension = pension;
  protected readonly years = years;

  protected publica(v: string | null | undefined): string {
    if (v === 'Sí') return 'Sí';
    if (v === 'No') return 'No';
    return 'Dato no disponible';
  }
}
