import { Component, computed, input, output } from '@angular/core';
import { Comparison, ComparisonColumn, SendRequest } from '../core/types';
import { levelOf } from '../core/format';

type Prio = 'duracion' | 'costo' | 'compatibilidad';

/**
 * Comparar es decidir: «qué ganas y qué sacrificas» con cada camino, en vez de un ranking abstracto.
 * Una sola pregunta de elección («¿qué te pesa más?») reemplaza los sliders de 0 a 5.
 */
@Component({
  selector: 'cr-comparison',
  template: `
    @let c = data();
    <div class="w-full">
      <div class="overflow-x-auto rounded-2xl border border-gray-200 bg-white dark:border-gray-700 dark:bg-gray-900">
        <table class="w-full min-w-[420px] border-collapse text-sm">
          <thead>
            <tr>
              <th class="p-2"></th>
              @for (col of c.columnas; track col.id) {
                <th scope="col" class="p-2 text-left" [class]="best() === col.id ? bestCls : ''">{{ col.nombre }} @if (best() === col.id) { ⭐ }</th>
              }
            </tr>
          </thead>
          <tbody>
            <tr class="border-t border-gray-200 dark:border-gray-700">
              <th scope="row" class="p-2 text-left font-semibold text-alta dark:text-emerald-300">✅ Ganas</th>
              @for (col of c.columnas; track col.id) {
                <td class="p-2 align-top" [class]="best() === col.id ? bestCls : ''">{{ gains(col).join(' · ') || '—' }}</td>
              }
            </tr>
            <tr class="border-t border-gray-200 dark:border-gray-700">
              <th scope="row" class="p-2 text-left font-semibold text-media dark:text-amber-300">⚖️ Sacrificas</th>
              @for (col of c.columnas; track col.id) {
                <td class="p-2 align-top" [class]="best() === col.id ? bestCls : ''">{{ costs(col).join(' · ') || 'Nada frente a las otras' }}</td>
              }
            </tr>
          </tbody>
        </table>
      </div>

      <details class="mt-2 rounded-2xl border border-gray-200 bg-white p-3 dark:border-gray-700 dark:bg-gray-900">
        <summary class="cursor-pointer text-sm font-semibold">Ver los datos lado a lado</summary>
        <div class="mt-2 overflow-x-auto">
          <table class="w-full min-w-[480px] border-collapse text-sm">
            <tbody>
              @for (row of rows; track row.label) {
                <tr class="border-t border-gray-200 first:border-t-0 dark:border-gray-700">
                  <th scope="row" class="whitespace-nowrap p-2 text-left font-semibold muted">{{ row.label }}</th>
                  @for (col of c.columnas; track col.id) {
                    <td class="p-2 align-top">{{ row.fn(col) }}</td>
                  }
                </tr>
              }
            </tbody>
          </table>
        </div>
      </details>

      <div class="card mt-2">
        <p class="font-semibold">¿Qué te pesa más al decidir?</p>
        <div class="mt-2 flex flex-wrap gap-2">
          @for (o of options; track o.id) {
            <button type="button" class="btn" [class.btn-primary]="chosen() === o.id" (click)="choose(o.id, o.label)">{{ o.label }}</button>
          }
        </div>
        @if (c.ajuste?.mejor; as m) {
          <p class="mt-2 text-sm">⭐ Con esa prioridad, <strong>{{ m.nombre }}</strong> es el que mejor se ajusta. Puedes cambiarla cuando quieras.</p>
        }
      </div>
    </div>
  `,
})
export class ComparisonComponent {
  readonly data = input.required<Comparison>();
  readonly send = output<SendRequest>();
  protected readonly bestCls = 'bg-alta-bg dark:bg-emerald-950/60';
  protected readonly options: { id: Prio; label: string }[] = [
    { id: 'duracion', label: '⏱️ Terminar rápido' },
    { id: 'costo', label: '💰 Pagar menos' },
    { id: 'compatibilidad', label: '💚 Hacer lo que más me gusta' },
  ];

  protected readonly best = computed(() => this.data().ajuste?.mejor?.id ?? null);
  protected readonly chosen = computed<Prio | null>(() => {
    const p = this.data().prioridades;
    if (!p) return null;
    return (Object.entries(p).sort((a, b) => b[1] - a[1])[0]?.[0] as Prio) ?? null;
  });

  private stat(fn: (c: ComparisonColumn) => number | null | undefined) {
    const vals = this.data().columnas.map(fn).filter((v): v is number => v !== null && v !== undefined);
    return { min: Math.min(...vals), max: Math.max(...vals), differ: new Set(vals).size > 1 };
  }

  protected gains(col: ComparisonColumn): string[] {
    const cost = this.stat((c) => c.pension_min), dur = this.stat((c) => c.duracion_anios), sc = this.stat((c) => c.score);
    const out: string[] = [];
    if (cost.differ && col.pension_min === cost.min) out.push('Es la más barata');
    if (dur.differ && col.duracion_anios === dur.min) out.push('Terminas antes');
    if (sc.differ && col.score === sc.max) out.push('Es la más afín a ti');
    if (col.opcion_publica === 'Sí') out.push('Tiene opción pública');
    return out;
  }

  protected costs(col: ComparisonColumn): string[] {
    const cost = this.stat((c) => c.pension_min), dur = this.stat((c) => c.duracion_anios), sc = this.stat((c) => c.score);
    const out: string[] = [];
    if (cost.differ && col.pension_min === cost.max) out.push('Es la más cara');
    if (dur.differ && col.duracion_anios === dur.max) out.push('Dura más');
    if (sc.differ && col.score === sc.min) out.push('Se parece menos a lo que contaste');
    return out;
  }

  protected readonly rows: { label: string; fn: (c: ComparisonColumn) => string }[] = [
    { label: 'Tipo', fn: (c) => c.tipo || '—' },
    { label: 'Duración', fn: (c) => `${c.duracion_anios ?? '—'} años` },
    { label: 'Costo/mes', fn: (c) => c.costo },
    { label: 'Afinidad', fn: (c) => levelOf(c.compatibilidad).label },
    { label: 'Salidas', fn: (c) => (c.salidas || []).join(', ') || '—' },
  ];

  choose(id: Prio, label: string): void {
    const value = { costo: 2, duracion: 2, compatibilidad: 2, [id]: 5 };
    this.send.emit({ action: 'priorities', value, echo: `Lo que más me pesa: ${label.replace(/^\S+\s/, '').toLowerCase()}` });
  }
}
