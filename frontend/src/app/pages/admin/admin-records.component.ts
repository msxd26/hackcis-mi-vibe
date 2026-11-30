import { Component, OnChanges, computed, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { FieldDef, Kind, Row } from '../../core/types';
import { ApiService, errorText } from '../../services/api.service';
import { FieldComponent } from './field.component';
import { fromFormValue, isMissing, toFormValue } from './form-utils';

/** Pestañas «Carreras» y «Perfiles»: subir/exportar CSV, lista con completitud y editor (Req 11). */
@Component({
  selector: 'cr-admin-records',
  imports: [FormsModule, FieldComponent],
  template: `
    <div class="mb-3 flex flex-wrap items-center gap-2">
      <label class="btn cursor-pointer" for="csvfile">⬆️ Subir CSV</label>
      <input id="csvfile" type="file" accept=".csv,text/csv" class="hidden" (change)="onFile($event)" />
      <select class="field-input w-auto" aria-label="Modo de carga" [(ngModel)]="mode">
        <option value="replace">Reemplazar todo</option>
        <option value="merge">Combinar por ID</option>
      </select>
      <button type="button" class="btn" (click)="exportCsv()">⬇️ Exportar CSV</button>
      <button type="button" class="btn btn-primary" (click)="edit(null)">＋ Nuevo</button>
      <label class="flex items-center gap-1.5 text-sm"><input type="checkbox" [(ngModel)]="onlyMissing" /> Solo incompletos</label>
    </div>
    @if (uploadMsg(); as u) {
      <p class="mb-3 whitespace-pre-wrap rounded-lg p-2 text-sm" [class]="u.ok ? 'bg-alta-bg text-alta' : 'bg-baja-bg text-baja'">{{ u.text }}</p>
    }

    <div class="grid gap-4 lg:grid-cols-[1fr_1.3fr]">
      <div class="max-h-[70vh] overflow-y-auto rounded-xl border border-gray-200 dark:border-gray-700">
        @for (r of visible(); track r.id) {
          <button type="button" class="flex min-h-11 w-full items-center justify-between gap-2 border-b border-gray-200 px-3 py-2 text-left text-sm hover:bg-gray-50 dark:border-gray-700 dark:hover:bg-gray-800"
                  [class.bg-brand-50]="selected() === r.id" [attr.aria-current]="selected() === r.id" (click)="edit(r)">
            <span><strong>{{ r.id }}</strong> · {{ r.nombre || '(sin nombre)' }}</span>
            @if (r._errores.length) { <span class="badge badge-baja">error</span> }
            @else if (r._faltantes.length) { <span class="badge badge-media">{{ fields().length - r._faltantes.length }}/{{ fields().length }}</span> }
            @else { <span class="badge badge-alta">completo</span> }
          </button>
        } @empty {
          <p class="p-3 text-sm muted">{{ rows().length ? 'Todo completo 🎉' : 'No hay registros todavía. Sube el CSV o crea uno nuevo.' }}</p>
        }
      </div>

      <div>
        @if (editing()) {
          <form (ngSubmit)="save()" class="rounded-xl border border-gray-200 p-4 dark:border-gray-700">
            <h3 class="mb-2 text-lg font-bold">{{ current() ? 'Editar ' + current()!.id : 'Nuevo registro' }}</h3>
            @if (current()?._faltantes?.length) {
              <p class="mb-3 rounded-lg bg-media-bg p-2 text-sm text-media">Faltan {{ current()!._faltantes.length }} campos (resaltados).</p>
            }
            @for (f of fields(); track f.key) {
              <cr-field [field]="f" [(value)]="form[f.key]" [missing]="!!current() && missingField(f)" />
            }
            @if (current()?.extra) {
              <details class="mb-3"><summary class="text-xs muted">Columnas extra del CSV original</summary>
                <pre class="text-xs muted">{{ extraJson() }}</pre></details>
            }
            @if (formMsg(); as m) {
              <p class="mb-3 whitespace-pre-wrap rounded-lg p-2 text-sm" [class]="m.ok ? 'bg-alta-bg text-alta' : 'bg-baja-bg text-baja'">{{ m.text }}</p>
            }
            <div class="flex gap-2">
              <button type="submit" class="btn btn-primary">Guardar</button>
              @if (current()) { <button type="button" class="btn btn-danger" (click)="remove()">Eliminar</button> }
            </div>
          </form>
        } @else {
          <p class="text-sm muted">Selecciona un registro para completar sus campos, o crea uno nuevo.</p>
        }
      </div>
    </div>
  `,
})
export class AdminRecordsComponent implements OnChanges {
  private api = inject(ApiService);
  readonly kind = input.required<Kind>();
  readonly fields = input.required<FieldDef[]>();

  protected readonly rows = signal<Row[]>([]);
  protected readonly selected = signal<string | null>(null);
  protected readonly current = signal<Row | null>(null);
  protected readonly editing = signal(false);
  protected readonly uploadMsg = signal<{ ok: boolean; text: string } | null>(null);
  protected readonly formMsg = signal<{ ok: boolean; text: string } | null>(null);
  protected mode: 'replace' | 'merge' = 'replace';
  protected form: Record<string, string> = {};
  private readonly onlyMissingSig = signal(false);
  protected get onlyMissing() { return this.onlyMissingSig(); }
  protected set onlyMissing(v: boolean) { this.onlyMissingSig.set(v); }

  protected readonly visible = computed(() =>
    this.rows().filter((r) => !this.onlyMissingSig() || r._faltantes.length || r._errores.length));
  protected readonly extraJson = computed(() => JSON.stringify(this.current()?.extra ?? {}, null, 2));

  ngOnChanges(): void {
    this.editing.set(false);
    this.current.set(null);
    this.selected.set(null);
    this.uploadMsg.set(null);
    void this.load();
  }

  private async load(): Promise<void> {
    try { this.rows.set(await this.api.list(this.kind())); }
    catch (e) { this.uploadMsg.set({ ok: false, text: errorText(e) }); }
  }

  edit(r: Row | null): void {
    this.current.set(r);
    this.selected.set(r?.id ?? null);
    this.form = Object.fromEntries(this.fields().map((f) => [f.key, toFormValue(f, r ? r[f.key] : null)]));
    this.formMsg.set(null);
    this.editing.set(true);
  }

  missingField(f: FieldDef): boolean { return isMissing(f, this.form[f.key]) || (this.current()?._faltantes ?? []).includes(f.key); }

  async save(): Promise<void> {
    const data = Object.fromEntries(this.fields().map((f) => [f.key, fromFormValue(f, this.form[f.key])]));
    const id = this.current()?.id ?? String(data['id'] ?? '_');
    try {
      await this.api.save(this.kind(), id, data);
      await this.load();
      const updated = this.rows().find((r) => r.id === data['id']) ?? null;
      this.edit(updated);
      this.formMsg.set({ ok: true, text: 'Guardado ✔' });
    } catch (e) {
      this.formMsg.set({ ok: false, text: errorText(e) });
    }
  }

  async remove(): Promise<void> {
    const r = this.current();
    if (!r?.id || !confirm(`¿Eliminar ${r.id}?`)) return;
    try {
      await this.api.remove(this.kind(), r.id);
      this.editing.set(false);
      this.current.set(null);
      await this.load();
    } catch (e) { this.formMsg.set({ ok: false, text: errorText(e) }); }
  }

  async onFile(ev: Event): Promise<void> {
    const inputEl = ev.target as HTMLInputElement;
    const file = inputEl.files?.[0];
    inputEl.value = '';
    if (!file) return;
    try {
      const check = await this.api.upload(this.kind(), file, { dryRun: true });
      const msgs = [`${check.rows} filas leídas.`];
      if (check.unmapped_columns.length) msgs.push(`Columnas no reconocidas (se guardan como extra): ${check.unmapped_columns.join(', ')}`);
      if (check.errors.length) {
        msgs.push(`${check.errors.length} filas con errores; se guardarán igual y podrás completarlas aquí:\n`
          + check.errors.slice(0, 10).map((e) => `Fila ${e.fila} (${e.id || '?'}): ${e.errores.join('; ')}`).join('\n'));
      }
      const verb = this.mode === 'merge' ? 'Combinar con' : 'Reemplazar';
      if (!confirm(msgs.join('\n\n') + `\n\n¿${verb} los datos actuales?`)) {
        this.uploadMsg.set({ ok: false, text: 'Carga cancelada.' });
        return;
      }
      const res = await this.api.upload(this.kind(), file, { mode: this.mode });
      this.uploadMsg.set({ ok: true, text: `${res.guardadas} registros guardados.` });
      await this.load();
    } catch (e) {
      this.uploadMsg.set({ ok: false, text: 'Error al subir: ' + errorText(e) });
    }
  }

  async exportCsv(): Promise<void> {
    try {
      const blob = await this.api.exportCsv(this.kind());
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `manantial-${this.kind()}.csv`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) { this.uploadMsg.set({ ok: false, text: 'No se pudo exportar: ' + errorText(e) }); }
  }
}
