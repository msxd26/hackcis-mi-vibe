import { Component, input, output } from '@angular/core';
import { Recommendation, SendRequest } from '../core/types';
import { areaIcon, levelOf, range } from '../core/format';

/**
 * «Caminos compatibles contigo». El «¿Por qué?» va primero, en lenguaje natural y con las palabras del
 * propio estudiante (explicabilidad), sin porcentajes. Luego los datos duros y la tarjeta para la familia.
 */
@Component({
  selector: 'cr-rec-cards',
  template: `
    <div class="grid w-full gap-3">
      @for (r of recs(); track r.id; let i = $index) {
        <article class="card" [class.ring-2]="r.favorito" [class.ring-brand-600]="r.favorito">
          <div class="flex items-start justify-between gap-2">
            <h3 class="text-lg font-bold">{{ icon(r.area) }} {{ r.nombre }}</h3>
            <span class="badge shrink-0" [class]="'badge-' + r.compatibilidad">{{ lv(r.compatibilidad).icon }} {{ lv(r.compatibilidad).label }}</span>
          </div>
          <p class="text-sm muted">{{ r.tipo }} • ⏱️ {{ r.duracion_anios ?? '—' }} años • 💰 {{ range(r.pension_min, r.pension_max) }}/mes</p>
          @if (r.opcion_publica === 'Sí') { <p class="text-sm font-semibold text-alta dark:text-emerald-300">🏛️ Hay opción pública</p> }
          @if (r.dentro_presupuesto === false) { <p class="text-sm muted">⚠️ Puede superar tu presupuesto</p> }

          <!-- ¿POR QUÉ?: en lenguaje natural, con sus palabras -->
          <div class="mt-3 rounded-xl bg-brand-50 p-3 dark:bg-gray-800">
            <p class="text-sm font-bold text-brand-700 dark:text-brand-300">💬 ¿Por qué?</p>
            <p class="mt-1 text-sm">{{ r.porque || r.razones?.join(' · ') || 'Coincide poco con lo que me contaste: la incluyo para que explores una opción distinta.' }}</p>
            @if (r.evidencia?.length) {
              <details class="mt-1.5">
                <summary class="cursor-pointer text-xs muted">Ver lo que dijiste</summary>
                @for (e of r.evidencia ?? []; track $index) {
                  <p class="mt-1 text-sm">“{{ e.frase }}” <span class="muted">→ {{ e.senales.join(', ') }}</span></p>
                }
              </details>
            }
          </div>

          @if (r.tarjeta_familia) {
            <details class="mt-2 rounded-xl border-l-4 border-brand-600 p-3 dark:border-brand-400">
              <summary class="cursor-pointer text-sm font-semibold">👨‍👩‍👧 Para conversar en casa</summary>
              <p class="mt-1 text-sm">“{{ r.tarjeta_familia }}”</p>
            </details>
          }

          <div class="mt-3 flex flex-wrap gap-2">
            <button type="button" class="btn btn-primary" (click)="send.emit({ action: 'details', value: r.id, echo: 'Ver más de ' + r.nombre })">Ver más</button>
            <button type="button" class="btn" [attr.aria-pressed]="!!r.favorito"
                    (click)="send.emit({ action: 'favorite', value: r.id, echo: '⭐ ' + r.nombre + ' es mi favorito' })">
              {{ r.favorito ? '⭐ Tu favorito' : '☆ Es mi favorito' }}
            </button>
          </div>
        </article>
      }
    </div>
  `,
})
export class RecCardsComponent {
  readonly recs = input.required<Recommendation[]>();
  readonly send = output<SendRequest>();
  protected readonly icon = areaIcon;
  protected readonly lv = levelOf;
  protected readonly range = range;
}
