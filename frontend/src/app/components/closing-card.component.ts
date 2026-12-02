import { Component, input, output } from '@angular/core';
import { ClosingCard, SendRequest } from '../core/types';

/**
 * Cierre del recorrido PathFinder. Aparece siempre después de completar el paso familiar
 * (guía o sobremesa) o cuando el estudiante decide no participar.
 *
 * Transmite tres ideas: (1) ya terminaste por ahora, (2) no tienes que decidir nada hoy,
 * (3) aquí está lo que puedes hacer si quieres seguir explorando.
 *
 * Tres acciones jerarquizadas:
 *   - Principal:  «Ver mis opciones de estudio» — vuelve a las tarjetas sin borrar nada.
 *   - Secundaria: «Seguir explorando con PathFinder» — el chat queda activo.
 *   - Terciaria:  «Reiniciar desde cero» — solo si el usuario busca esa opción, con advertencia.
 */
@Component({
  selector: 'cr-closing-card',
  template: `
    @let d = data();
    <section class="w-full rounded-2xl border-2 border-alta-bar bg-alta-bg p-5 dark:bg-emerald-950"
             aria-label="Recorrido completado">
      <!-- encabezado -->
      <p class="text-lg font-bold text-alta dark:text-emerald-200">✅ ¡Listo por ahora!</p>
      <p class="mt-1 text-sm">
        {{ d.resumen }}
        <span class="muted"> No tienes que elegir una carrera hoy: esto es solo el comienzo.</span>
      </p>

      <!-- próximos pasos del roadmap, si los hay -->
      @if (d.pasos?.length) {
        <ul class="mt-3 space-y-1 text-sm">
          @for (p of d.pasos; track $index) {
            <li class="flex items-start gap-2">
              <span class="mt-0.5 shrink-0 text-alta" aria-hidden="true">→</span>
              <span>{{ p }}</span>
            </li>
          }
        </ul>
      }

      <!-- acciones jerarquizadas -->
      <div class="mt-4 flex flex-col gap-2">
        <!-- P1: acción principal — volver a las tarjetas -->
        <button type="button" class="btn btn-primary w-full"
                (click)="send.emit({ action: 'back_to_options', echo: 'Ver mis opciones de estudio' })">
          Ver mis opciones de estudio
        </button>

        <!-- P2: seguir con el chat activo -->
        <button type="button" class="btn w-full"
                (click)="send.emit({ action: 'back_to_options', echo: 'Quiero seguir explorando' })">
          Seguir explorando
        </button>

        <!-- P3: reinicio — rojo tenue para distinguirlo de las acciones de exploración -->
        <button type="button"
                class="mt-1 w-full rounded-lg px-3 py-2 text-sm text-baja hover:bg-baja-bg dark:text-red-400 dark:hover:bg-red-950"
                (click)="send.emit({ action: 'restart', echo: 'Empezar de nuevo' })">
          Reiniciar desde cero ↺
          <span class="block text-xs opacity-70">Se borrará la conversación de este dispositivo</span>
        </button>
      </div>
    </section>
  `,
})
export class ClosingCardComponent {
  readonly data = input.required<ClosingCard>();
  readonly send = output<SendRequest>();
}
