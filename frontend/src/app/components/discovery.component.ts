import { Component, input, output } from '@angular/core';
import { Discovery, SendRequest } from '../core/types';

/**
 * «Esto descubrimos sobre ti» (antes de hablar de carreras) + «Momentos que nos ayudaron a entenderte».
 * Cada hallazgo cita lo que dijo el estudiante, y puede marcar «No soy yo»: él se conoce mejor que nadie.
 */
@Component({
  selector: 'cr-discovery',
  template: `
    @let d = data();
    <section class="card w-full" aria-label="Esto descubrimos sobre ti">
      <h3 class="text-lg font-bold">✨ Esto descubrimos sobre ti</h3>
      <ul class="mt-2 space-y-2">
        @for (x of d.descubrimientos; track x.id) {
          <li class="flex items-start gap-2 rounded-xl p-3"
              [class]="x.tipo === 'preocupacion' ? 'bg-media-bg dark:bg-amber-950' : 'bg-brand-50 dark:bg-gray-800'">
            <span aria-hidden="true">{{ x.tipo === 'preocupacion' ? '💭' : '✅' }}</span>
            <div class="min-w-0 flex-1">
              <p class="font-semibold">{{ x.texto }}</p>
              @if (x.frase) { <p class="mt-0.5 text-xs muted">Lo noté cuando dijiste: “{{ x.frase }}”</p> }
            </div>
            @if (active()) {
              <button type="button" class="min-h-11 shrink-0 rounded-lg px-2 text-xs underline muted hover:bg-white/60 dark:hover:bg-gray-700"
                      (click)="send.emit({ action: 'reject_discovery', value: x.id, echo: 'Eso no soy yo: ' + x.texto })">No soy yo</button>
            }
          </li>
        }
      </ul>

      @if (d.momentos.length) {
        <h4 class="mt-5 font-bold">💡 Momentos que nos ayudaron a entenderte</h4>
        @for (m of d.momentos; track $index) {
          <div class="mt-3 border-l-4 border-brand-600 pl-3 dark:border-brand-400">
            <p class="font-semibold">{{ m.titulo }}</p>
            <p class="text-sm">Descubrimos señales de: <strong>{{ m.senales.join(', ') }}</strong></p>
          </div>
        }
      }
    </section>
  `,
})
export class DiscoveryComponent {
  readonly data = input.required<Discovery>();
  /** Solo el último turno permite marcar «No soy yo». */
  readonly active = input(false);
  readonly send = output<SendRequest>();
}
