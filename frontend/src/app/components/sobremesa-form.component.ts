import { Component, computed, input, output, signal } from '@angular/core';
import { SendRequest, SobremesaForm } from '../core/types';
import { money } from '../core/format';

/**
 * MODO SOBREMESA (la familia participa): el estudiante le pasa el celular a su mamá/papá,
 * que en 3 toques dice quién es, qué le preocupa y cuánto pueden invertir. Todo queda en este
 * dispositivo: no hay cuentas ni datos en el servidor.
 */
@Component({
  selector: 'cr-sobremesa-form',
  template: `
    @let d = data();
    <section class="card w-full border-2 border-brand-600 dark:border-brand-400" aria-label="Modo sobremesa">
      <p class="text-xs font-bold uppercase tracking-wider text-brand-700 dark:text-brand-300">📱 Modo sobremesa · para la familia</p>

      <p class="mt-3 font-semibold">1. ¿Quién está respondiendo?</p>
      <div class="mt-1.5 flex flex-wrap gap-2">
        @for (q of d.quien; track q) {
          <button type="button" class="btn" [class.btn-primary]="who() === q" [attr.aria-pressed]="who() === q" (click)="who.set(q)">{{ q }}</button>
        }
      </div>

      <p class="mt-4 font-semibold">2. ¿Qué les preocupa de {{ d.carrera || 'este camino' }}? <span class="text-sm font-normal muted">(puedes marcar varias)</span></p>
      <div class="mt-1.5 grid gap-2 sm:grid-cols-2">
        @for (w of d.preocupaciones; track w.id) {
          <button type="button" class="btn justify-start" [class.btn-primary]="worries().includes(w.id)" [attr.aria-pressed]="worries().includes(w.id)"
                  (click)="toggle(w.id)">{{ w.icono }} {{ w.label }}</button>
        }
      </div>

      <p class="mt-4 font-semibold">3. ¿Cuánto podrían invertir al mes?</p>
      <div class="mt-1.5 flex flex-wrap gap-2">
        @for (b of d.presupuestos; track $index) {
          <button type="button" class="btn" [class.btn-primary]="budget() === b && budgetSet()" [attr.aria-pressed]="budget() === b && budgetSet()"
                  (click)="budget.set(b); budgetSet.set(true)">{{ b === null ? 'Prefiero no decir' : 'Hasta ' + money(b) }}</button>
        }
      </div>

      <button type="button" class="btn btn-primary mt-5 w-full" [disabled]="!ready() || sent()" (click)="submit()">
        Ver lo que dicen los datos →
      </button>
      <p class="mt-2 text-xs muted">Sus respuestas se quedan en este celular. Camino Real no guarda datos personales.</p>
    </section>
  `,
})
export class SobremesaFormComponent {
  readonly data = input.required<SobremesaForm>();
  readonly send = output<SendRequest>();
  protected readonly who = signal<string | null>(null);
  protected readonly worries = signal<string[]>([]);
  protected readonly budget = signal<number | null>(null);
  protected readonly budgetSet = signal(false);
  protected readonly sent = signal(false);
  protected readonly ready = computed(() => !!this.who() && this.worries().length > 0 && this.budgetSet());
  protected readonly money = money;

  toggle(id: string): void {
    this.worries.update((w) => (w.includes(id) ? w.filter((x) => x !== id) : [...w, id]));
  }

  submit(): void {
    const d = this.data();
    const labels = d.preocupaciones.filter((w) => this.worries().includes(w.id)).map((w) => w.label.toLowerCase());
    this.sent.set(true);
    this.send.emit({
      action: 'sobremesa_result',
      value: { quien: this.who(), preocupaciones: this.worries(), presupuesto: this.budget() },
      echo: `(${this.who()}) Nos preocupa: ${labels.join(', ')}.`
        + (this.budget() !== null ? ` Podemos invertir hasta ${money(this.budget())} al mes.` : ''),
    });
  }
}
