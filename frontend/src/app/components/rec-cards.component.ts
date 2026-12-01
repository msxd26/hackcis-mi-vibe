import { Component, input, output } from '@angular/core';
import { Recommendation, SendRequest } from '../core/types';
import { areaIcon, levelOf, range } from '../core/format';

/**
 * Acto 3 «Exploro»: caminos compactos. Lo primero es «Porque tú…», anclado en lo que contó el estudiante
 * (el mismo hilo que los momentos). Los datos duros quedan en una línea; el detalle vive en «Cómo sería mi vida aquí».
 */
@Component({
  selector: 'cr-rec-cards',
  template: `
    <div class="grid w-full gap-3">
      @for (r of recs(); track r.id) {
        <article class="card" [class.ring-2]="r.favorito" [class.ring-brand-600]="r.favorito">
          <div class="flex items-start justify-between gap-2">
            <h3 class="text-lg font-bold">{{ icon(r.area) }} {{ r.nombre }}</h3>
            <span class="badge shrink-0" [class]="'badge-' + r.compatibilidad">{{ lv(r.compatibilidad).label }}</span>
          </div>

          <p class="mt-2">
            <span class="font-semibold text-brand-700 dark:text-brand-300">Porque tú… </span>
            {{ r.porque || r.razones?.join(' · ') || 'Se parece poco a lo que me contaste: la incluyo para que explores algo distinto.' }}
          </p>
          @if (r.evidencia?.[0]; as e) {
            <p class="mt-1 text-sm italic muted">“{{ e.frase }}”</p>
          }

          <p class="mt-2 text-sm muted">
            {{ r.tipo }} · {{ r.duracion_anios ?? '—' }} años · {{ range(r.pension_min, r.pension_max) }}/mes{{ r.opcion_publica === 'Sí' ? ' · hay opción pública' : '' }}
          </p>
          @if (r.dentro_presupuesto === false) { <p class="text-sm muted">Puede superar tu presupuesto.</p> }

          <div class="mt-3 flex flex-wrap gap-2">
            <button type="button" class="btn btn-primary" (click)="send.emit({ action: 'details', value: r.id, echo: 'Cómo sería mi vida en ' + r.nombre })">Cómo sería mi vida aquí</button>
            <button type="button" class="btn" [attr.aria-pressed]="!!r.favorito"
                    (click)="send.emit({ action: 'favorite', value: r.id, echo: '⭐ ' + r.nombre + ' me entusiasma' })">
              {{ r.favorito ? '⭐ Tu favorito' : '☆ Me entusiasma' }}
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
