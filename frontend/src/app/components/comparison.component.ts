import { Component, computed, input, output } from '@angular/core';
import { Comparison, ComparisonColumn, Nivel, SendRequest } from '../core/types';
import { levelOf, pension, years } from '../core/format';

type Prio = 'duracion' | 'costo' | 'compatibilidad';
const LEVEL_RANK: Record<Nivel, number> = { alta: 3, media: 2, baja: 1 };

/**
 * Comparación pensada para el teléfono: una tarjeta por opción, con los mismos datos en el mismo orden, en vez
 * de una tabla que obliga a desplazarse de lado. Debajo de los datos del catálogo, qué tiene a favor y en contra
 * cada opción frente a las demás. Al final, una sola pregunta («¿qué te importa más?») para ordenar la decisión.
 */
@Component({
  selector: 'cr-comparison',
  template: `
    @let c = data();
    <section class="w-full" aria-label="Comparación de tus opciones">
      <ul class="grid gap-3 sm:grid-cols-2">
        @for (col of c.columnas; track col.id; let i = $index) {
          <li>
            <article class="card h-full" [class.ring-2]="best() === col.id" [class.ring-brand-600]="best() === col.id"
                     [attr.aria-labelledby]="'cmp-' + col.id">
              <p class="text-xs font-semibold uppercase tracking-wide muted">Opción {{ i + 1 }}@if (col.tipo) { · {{ col.tipo }} }</p>
              <h3 [id]="'cmp-' + col.id" class="mt-0.5 font-bold leading-snug">
                {{ col.nombre }}@if (best() === col.id) { <span class="sr-only">(la que mejor se ajusta a tu prioridad)</span> ⭐ }
              </h3>

              <dl class="mt-2 divide-y divide-gray-200 text-sm dark:divide-gray-700">
                @for (row of rows; track row.label) {
                  <div class="flex justify-between gap-3 py-1.5">
                    <dt class="muted">{{ row.label }}</dt>
                    <dd class="text-right font-semibold">{{ row.fn(col) }}</dd>
                  </div>
                }
              </dl>
              @if (col.salidas.length) {
                <p class="mt-2 text-sm"><span class="muted">Posibles trabajos:</span> {{ col.salidas.join(', ') }}</p>
              }

              <div class="mt-3 grid gap-2 text-sm">
                <div class="rounded-lg bg-alta-bg p-2 dark:bg-emerald-950/60">
                  <p class="font-semibold text-alta dark:text-emerald-300">A favor frente a las demás</p>
                  <p>{{ gains(col).join(' · ') || 'Nada destacado frente a las otras' }}</p>
                </div>
                <div class="rounded-lg bg-media-bg p-2 dark:bg-amber-950/50">
                  <p class="font-semibold text-media dark:text-amber-300">En contra frente a las demás</p>
                  <p>{{ costs(col).join(' · ') || 'Nada destacado frente a las otras' }}</p>
                </div>
              </div>
            </article>
          </li>
        }
      </ul>
      <p class="mt-2 text-xs muted">
        Datos referenciales del catálogo; pueden variar según la institución. «Coincidencias» es una orientación de
        PathFinder según lo que contaste, no una medición exacta.
      </p>

      <div class="card mt-3">
        <p class="font-semibold" id="cmp-prio">¿Qué te importa más al decidir?</p>
        <p class="text-sm muted">Elige una y te digo cuál de tus opciones se ajusta mejor según los datos del catálogo.</p>
        <div class="mt-2 flex flex-col gap-2 sm:flex-row sm:flex-wrap" role="group" aria-labelledby="cmp-prio">
          @for (o of options; track o.id) {
            <button type="button" class="btn" [class.btn-primary]="chosen() === o.id" [attr.aria-pressed]="chosen() === o.id"
                    (click)="choose(o.id, o.label)">{{ o.label }}</button>
          }
        </div>
        @if (c.ajuste?.mejor; as m) {
          <p class="mt-2 text-sm">⭐ Con esa prioridad, la que mejor se ajusta es <strong>{{ m.nombre }}</strong>. Puedes cambiar de prioridad cuando quieras.</p>
        }
      </div>
    </section>
  `,
})
export class ComparisonComponent {
  readonly data = input.required<Comparison>();
  readonly send = output<SendRequest>();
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

  protected readonly rows: { label: string; fn: (c: ComparisonColumn) => string }[] = [
    { label: 'Duración', fn: (c) => years(c.duracion_anios) },
    { label: 'Pensión al mes', fn: (c) => (c.pension_min !== undefined ? pension(c.pension_min, c.pension_max) : c.costo) },
    { label: 'Opción pública', fn: (c) => (c.opcion_publica === 'Sí' || c.opcion_publica === 'No' ? c.opcion_publica : 'Dato no disponible') },
    { label: 'Examen de admisión', fn: (c) => c.examen_admision || 'Dato no disponible' },
    // M3: etiqueta cualitativa completa (evita que parezca un puntaje exacto)
    { label: 'Qué tan cercana', fn: (c) => levelOf(c.compatibilidad).icon + ' ' + levelOf(c.compatibilidad).label },
  ];

  /** Mínimo, máximo y si hay diferencias reales (ignorando datos faltantes). */
  private stat(fn: (c: ComparisonColumn) => number | null | undefined) {
    const vals = this.data().columnas.map(fn).filter((v): v is number => v !== null && v !== undefined);
    return { min: Math.min(...vals), max: Math.max(...vals), differ: new Set(vals).size > 1 };
  }

  private readonly stats = computed(() => ({
    cost: this.stat((c) => c.pension_min),
    dur: this.stat((c) => c.duracion_anios),
    lvl: this.stat((c) => LEVEL_RANK[c.compatibilidad]),
  }));

  protected gains(col: ComparisonColumn): string[] {
    const { cost, dur, lvl } = this.stats();
    const out: string[] = [];
    if (cost.differ && col.pension_min === cost.min) out.push(col.pension_min === 0 ? 'Tiene opción sin pensión' : 'Pensión más baja');
    if (dur.differ && col.duracion_anios === dur.min) out.push('Terminas antes');
    if (lvl.differ && LEVEL_RANK[col.compatibilidad] === lvl.max) out.push('Tiene más coincidencias con lo que contaste');
    return out;
  }

  protected costs(col: ComparisonColumn): string[] {
    const { cost, dur, lvl } = this.stats();
    const out: string[] = [];
    if (cost.differ && col.pension_min === cost.max) out.push('Pensión más alta');
    if (dur.differ && col.duracion_anios === dur.max) out.push('Dura más');
    if (lvl.differ && LEVEL_RANK[col.compatibilidad] === lvl.min) out.push('Tiene menos coincidencias con lo que contaste');
    return out;
  }

  choose(id: Prio, label: string): void {
    const value = { costo: 2, duracion: 2, compatibilidad: 2, [id]: 5 };
    this.send.emit({ action: 'priorities', value, echo: `Lo que más me importa: ${label.replace(/^\S+\s/, '').toLowerCase()}` });
  }
}
