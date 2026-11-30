import { NgTemplateOutlet } from '@angular/common';
import { Component, input, output } from '@angular/core';
import { AdminStatus, FieldDef, KindStatus, Schema } from '../../core/types';
import { GeminiCardComponent } from './gemini-card.component';

/** Pestaña «Estado»: carreras/perfiles cargados, completitud por campo y semáforo de Gemini. */
@Component({
  selector: 'cr-admin-status',
  imports: [GeminiCardComponent, NgTemplateOutlet],
  template: `
    @let s = status();
    <div class="mb-4 grid grid-cols-[repeat(auto-fit,minmax(160px,1fr))] gap-3">
      <div class="rounded-xl border border-gray-200 p-3 dark:border-gray-700"><b class="block text-2xl">{{ s.carreras.total }}</b>carreras cargadas <span class="text-xs muted">(se esperan 40)</span></div>
      <div class="rounded-xl border border-gray-200 p-3 dark:border-gray-700"><b class="block text-2xl">{{ s.perfiles.total }}</b>perfiles cargados <span class="text-xs muted">(se esperan 10)</span></div>
      <div class="rounded-xl border border-gray-200 p-3 dark:border-gray-700">
        <b class="block text-2xl">{{ s.config.llm_activo ? (s.config.llm_listo ? 'IA activa' : 'IA sin configurar') : 'Reglas' }}</b>modo del chatbot
      </div>
    </div>
    <cr-gemini-card [config]="s.config" (changed)="refresh.emit()" />
    @if (s.carreras.total < 3) {
      <p class="mb-4 rounded-lg bg-baja-bg p-3 text-sm text-baja">El chatbot necesita al menos 3 carreras para recomendar. Sube manantial-carreras.csv o agrégalas en la pestaña Carreras.</p>
    }
    <ng-container *ngTemplateOutlet="block; context: { st: s.carreras, label: 'Carreras', fields: schema().carreras }" />
    <ng-container *ngTemplateOutlet="block; context: { st: s.perfiles, label: 'Perfiles', fields: schema().perfiles }" />

    <ng-template #block let-st="st" let-label="label" let-fields="fields">
      <h3 class="mb-2 mt-5 text-lg font-bold">{{ label }}</h3>
      <table class="w-full text-sm">
        <thead><tr class="text-left muted"><th class="py-1">Campo</th><th class="py-1">Completitud</th><th></th></tr></thead>
        <tbody>
          @for (f of asFields(fields); track f.key) {
            <tr class="border-t border-gray-200 dark:border-gray-700">
              <td class="py-1.5 pr-2">{{ f.label }} @if (f.required) { <span class="text-baja">*</span> }</td>
              <td class="w-2/5 py-1.5"><div class="h-2 overflow-hidden rounded bg-gray-200 dark:bg-gray-700"><span class="block h-full bg-brand-600" [style.width.%]="pct(asStatus(st), f)"></span></div></td>
              <td class="py-1.5 pl-2">
                @if (!asStatus(st).total) { — }
                @else if (miss(asStatus(st), f)) { <span class="badge badge-media">{{ miss(asStatus(st), f) }} por completar</span> }
                @else { <span class="badge badge-alta">completo</span> }
              </td>
            </tr>
          }
        </tbody>
      </table>
      @if (asStatus(st).filas_con_errores.length) {
        <p class="mt-2 rounded-lg bg-baja-bg p-2 text-sm text-baja">
          {{ asStatus(st).filas_con_errores.length }} filas con errores: {{ errorsText(asStatus(st)) }}
        </p>
      }
    </ng-template>
  `,
})
export class AdminStatusComponent {
  readonly status = input.required<AdminStatus>();
  readonly schema = input.required<Schema>();
  readonly refresh = output<void>();

  protected asFields(f: unknown) { return f as FieldDef[]; }
  protected asStatus(s: unknown) { return s as KindStatus; }
  protected miss(st: KindStatus, f: FieldDef) { return st.faltantes_por_campo[f.key] || 0; }
  protected pct(st: KindStatus, f: FieldDef) { return st.total ? Math.round(((st.total - this.miss(st, f)) / st.total) * 100) : 0; }
  protected errorsText(st: KindStatus) {
    return st.filas_con_errores.map((r) => `${r.id || '?'} (${r.errores.join('; ')})`).join(' · ');
  }
}
