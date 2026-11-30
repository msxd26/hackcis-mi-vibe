import { Component, OnInit, computed, inject, input, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { AdminStatus, FieldDef } from '../../core/types';
import { ApiService, errorText } from '../../services/api.service';
import { FieldComponent } from './field.component';
import { GeminiCardComponent } from './gemini-card.component';
import { fromFormValue, toFormValue } from './form-utils';

/**
 * Pestaña «Configuración»: IA (Gemini), filtros, umbrales, textos y roadmap.
 * El modelo de Gemini se elige de una lista con los modelos reales de la cuenta.
 */
@Component({
  selector: 'cr-admin-config',
  imports: [FormsModule, FieldComponent, GeminiCardComponent],
  template: `
    @if (status(); as st) { <cr-gemini-card [config]="st.config" (changed)="refresh.emit()" /> }
    @if (loaded()) {
      <form (ngSubmit)="save()">
        @for (f of fields(); track f.key) {
          @if (f.key === 'gemini_model') {
            <div class="mb-3">
              <label for="f_gemini_model" class="block text-sm font-semibold">{{ f.label }}</label>
              <select id="f_gemini_model" class="field-input mt-1" [(ngModel)]="form['gemini_model']" name="gemini_model">
                <option value="">— Elige un modelo —</option>
                @for (m of modelOptions(); track m) {
                  <option [value]="m">{{ m }}{{ m === recommended() ? ' (recomendado)' : '' }}{{ m === form['gemini_model'] && !models().includes(m) ? ' ⚠ no válido' : '' }}</option>
                }
              </select>
              <p class="mt-0.5 text-xs muted">{{ modelsMsg() }}</p>
            </div>
          } @else {
            <cr-field [field]="f" [(value)]="form[f.key]" [missing]="f.type !== 'choice' && !form[f.key]" />
          }
        }
        @if (msg(); as m) {
          <p class="mb-3 whitespace-pre-wrap rounded-lg p-2 text-sm" [class]="m.ok ? 'bg-alta-bg text-alta' : 'bg-baja-bg text-baja'">{{ m.text }}</p>
        }
        <button type="submit" class="btn btn-primary">Guardar configuración</button>
      </form>
    }
  `,
})
export class AdminConfigComponent implements OnInit {
  private api = inject(ApiService);
  readonly fields = input.required<FieldDef[]>();
  readonly status = input<AdminStatus | null>(null);
  readonly refresh = output<void>();

  protected form: Record<string, string> = {};
  protected readonly loaded = signal(false);
  protected readonly msg = signal<{ ok: boolean; text: string } | null>(null);
  protected readonly models = signal<string[]>(['gemini-3.8-flash', 'gemini-flash-latest', 'gemini-flash-lite-latest']);
  protected readonly recommended = signal('gemini-3.8-flash');
  protected readonly modelsMsg = signal('Cargando modelos de tu cuenta…');
  private readonly savedModel = signal('');
  protected readonly modelOptions = computed(() => [...new Set([...(this.savedModel() ? [this.savedModel()] : []), ...this.models()])]);

  async ngOnInit(): Promise<void> {
    try {
      const cfg = await this.api.getConfig();
      this.form = Object.fromEntries(this.fields().map((f) => [f.key, toFormValue(f, cfg[f.key])]));
      this.savedModel.set(this.form['gemini_model'] ?? '');
      this.loaded.set(true);
    } catch (e) {
      this.msg.set({ ok: false, text: errorText(e) });
    }
    try {
      const r = await this.api.llmModels();
      this.models.set(r.modelos);
      if (r.recomendado) this.recommended.set(r.recomendado);
      this.modelsMsg.set(r.ok ? '✔ ' + r.detalle : 'Lista sugerida. ' + r.detalle);
    } catch {
      this.modelsMsg.set('Lista sugerida (no se pudo consultar Google).');
    }
  }

  async save(): Promise<void> {
    const data: Record<string, unknown> = {};
    for (const f of this.fields()) {
      const v = fromFormValue(f, this.form[f.key]);
      data[f.key] = v === null ? (f.type === 'list' ? [] : '') : v;
    }
    try {
      await this.api.putConfig(data);
      this.savedModel.set(this.form['gemini_model'] ?? '');
      this.msg.set({ ok: true, text: 'Configuración guardada ✔' });
      this.refresh.emit();
    } catch (e) {
      this.msg.set({ ok: false, text: errorText(e) });
    }
  }
}
