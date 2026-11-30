import { Component, input, output } from '@angular/core';
import { SendRequest, Sobremesa } from '../core/types';
import { money } from '../core/format';

/**
 * El momento WOW: lo que quiere el estudiante, lo que teme la familia y lo que dicen los datos,
 * en una sola pantalla. Si el favorito no encaja, propone un camino que respeta a ambos.
 */
@Component({
  selector: 'cr-sobremesa',
  template: `
    @let d = data();
    <section class="w-full" aria-label="Conversación en familia">
      <div class="grid gap-3 md:grid-cols-3">
        <div class="card border-t-4 border-t-brand-600 dark:border-t-brand-400">
          <p class="text-xs font-bold uppercase tracking-wider text-brand-700 dark:text-brand-300">💜 {{ d.estudiante.nombre }} quiere</p>
          <p class="mt-1 text-lg font-bold">{{ d.estudiante.carrera }}</p>
          @if (d.estudiante.frase) { <p class="mt-1 text-sm italic">“{{ d.estudiante.frase }}”</p> }
          @if (d.estudiante.evidencia.length) {
            <p class="mt-2 text-xs font-semibold muted">Porque nos contó:</p>
            @for (e of d.estudiante.evidencia; track $index) { <p class="text-sm">“{{ e.frase }}”</p> }
          }
        </div>

        <div class="card border-t-4 border-t-media-bar">
          <p class="text-xs font-bold uppercase tracking-wider text-media dark:text-amber-300">🤔 {{ d.familia.quien }} teme</p>
          <ul class="mt-1 space-y-1 text-sm">
            @for (p of d.familia.preocupaciones; track p) { <li>• {{ p }}</li> }
          </ul>
          @if (d.familia.presupuesto !== null) {
            <p class="mt-2 text-sm">Pueden invertir: <strong>hasta {{ money(d.familia.presupuesto) }}/mes</strong></p>
          }
        </div>

        <div class="card border-t-4 border-t-alta-bar">
          <p class="text-xs font-bold uppercase tracking-wider text-alta dark:text-emerald-300">📊 Los datos dicen</p>
          @for (x of d.datos; track x.tema) {
            <div class="mt-2">
              <p class="text-sm font-semibold">{{ x.icono }} {{ x.tema }}</p>
              <p class="text-sm">{{ x.texto }}</p>
            </div>
          }
        </div>
      </div>

      @if (d.cumple) {
        <p class="mt-3 rounded-xl bg-alta-bg p-3 text-sm text-alta dark:bg-emerald-950 dark:text-emerald-200">
          ✅ <strong>{{ d.estudiante.carrera }}</strong>
          {{ d.familia.presupuesto !== null ? 'entra en lo que pueden invertir' : 'no choca con su presupuesto ni con el tiempo' }}.
          Lo demás se responde conversando con estos datos en la mesa.
        </p>
      } @else if (d.alternativa; as a) {
        <div class="mt-3 rounded-xl border-2 border-dashed border-alta-bar p-4">
          <p class="text-sm font-bold text-alta dark:text-emerald-300">🤝 Un camino que respeta a los dos</p>
          <p class="mt-1 text-lg font-bold">{{ a.nombre }}</p>
          <p class="text-sm muted">{{ a.tipo }} • {{ a.duracion_anios ?? '—' }} años • {{ a.costo }}/mes</p>
          <p class="mt-1 text-sm">
            {{ a.misma_area ? 'Es de la misma área que ' + d.estudiante.carrera : 'Encaja con su perfil' }}{{ a.porque ? ' y conecta con lo que contó: ' + a.porque : '' }}.
          </p>
          <button type="button" class="btn mt-2" (click)="send.emit({ action: 'details', value: a.id, echo: 'Ver detalles de ' + a.nombre })">Ver detalles</button>
        </div>
      } @else {
        <p class="mt-3 rounded-xl bg-media-bg p-3 text-sm text-ink dark:bg-amber-950 dark:text-amber-100">
          No encontramos otro camino de nuestra base que cumpla todo a la vez. Revisen juntos la opción pública y las becas.
        </p>
      }
    </section>
  `,
})
export class SobremesaComponent {
  readonly data = input.required<Sobremesa>();
  readonly send = output<SendRequest>();
  protected readonly money = money;
}
