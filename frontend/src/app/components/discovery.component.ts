import { Component, input, output } from '@angular/core';
import { Discovery, SendRequest } from '../core/types';

/**
 * Acto 2 «Me descubro». Primero los momentos (la historia que contó, revelada uno a uno: es el momento
 * emocional del producto), después el retrato en primera persona y, al final, de quién es la voz.
 * Cada rasgo puede marcarse «No me representa»: el estudiante se conoce mejor que nadie.
 */
@Component({
  selector: 'cr-discovery',
  template: `
    @let d = data();
    <section class="card w-full" aria-label="Lo que vi en ti">
      @if (d.momentos.length) {
        <h3 class="text-lg font-bold">Momentos que me ayudaron a entenderte</h3>
        <ol class="mt-3 space-y-4">
          @for (m of d.momentos; track $index) {
            <li class="cr-reveal border-l-4 border-brand-600 pl-4 dark:border-brand-400" [style.animation-delay.ms]="$index * 700">
              <p class="text-lg font-semibold leading-snug">{{ m.titulo }}</p>
              @if (!sameAsTitle(m)) { <p class="mt-1 text-sm muted">“{{ m.frase }}”</p> }
              <p class="mt-1.5">Ahí vi <strong class="text-brand-700 dark:text-brand-300">{{ join(m.senales) }}</strong>.</p>
            </li>
          }
        </ol>
      }

      <h3 class="text-lg font-bold cr-reveal" [class.mt-6]="d.momentos.length" [style.animation-delay.ms]="d.momentos.length * 700">
        Así te veo{{ d.nombre ? ', ' + d.nombre : '' }}
      </h3>
      <ul class="mt-2 space-y-1.5 cr-reveal" [style.animation-delay.ms]="d.momentos.length * 700 + 200">
        @for (x of d.descubrimientos; track x.id) {
          <li class="flex items-start gap-2 rounded-xl bg-brand-50 px-3 py-2 dark:bg-gray-800">
            <div class="min-w-0 flex-1">
              <p class="font-semibold">{{ x.texto }}</p>
              @if (x.frase && !d.momentos.length) { <p class="mt-0.5 text-xs muted">Lo noté cuando dijiste: “{{ x.frase }}”</p> }
            </div>
            @if (active()) {
              <button type="button" class="min-h-11 shrink-0 rounded-lg px-2 text-xs underline muted hover:bg-white/60 dark:hover:bg-gray-700"
                      (click)="send.emit({ action: 'reject_discovery', value: x.id, echo: 'Eso no me representa: ' + x.texto })">No me representa</button>
            }
          </li>
        }
      </ul>

      @if (d.voz) {
        <p class="mt-4 text-sm muted cr-reveal" [style.animation-delay.ms]="d.momentos.length * 700 + 400">
          <strong>¿De quién es la voz?</strong> {{ d.voz }}
        </p>
      }

      <!-- R7: cuando el resumen se ve en modo solo lectura, indica que se puede editar y ofrece el camino -->
      @if (!active()) {
        <div class="mt-4 rounded-xl border border-gray-200 bg-surface-bg px-3 py-2 text-sm dark:border-gray-700 dark:bg-gray-800">
          <p class="muted">Esta vista es informativa. Si algo no te representa, puedes corregirlo.</p>
          <button type="button" class="btn mt-2"
                  (click)="send.emit({ action: 'edit_profile', echo: 'Quiero corregir mi perfil' })">
            Corregir mi perfil
          </button>
        </div>
      }
    </section>
  `,
})
export class DiscoveryComponent {
  readonly data = input.required<Discovery>();
  /** Solo el último turno permite marcar «No me representa». */
  readonly active = input(false);
  readonly send = output<SendRequest>();

  /** Si el título ya es la frase del estudiante («Cuando diseñé…»), no la repetimos. */
  protected sameAsTitle(m: { titulo: string; frase: string }): boolean {
    const k = (t: string) => t.toLowerCase().replace(/[^a-záéíóúñü ]/g, '').slice(0, 25);
    return k(m.frase).startsWith(k(m.titulo).replace(/…$/, '').slice(0, 20));
  }

  protected join(items: string[]): string {
    return items.length <= 1 ? (items[0] ?? '') : items.slice(0, -1).join(', ') + ' y ' + items[items.length - 1];
  }
}
