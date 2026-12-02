import { Component, computed, inject, input, output, signal } from '@angular/core';
import { AdminStatus } from '../../core/types';
import { ApiService, errorText } from '../../services/api.service';

/** Semáforo de Gemini: ¿el chatbot está usando IA de verdad? + botón «Probar conexión». */
@Component({
  selector: 'cr-gemini-card',
  template: `
    @let st = state();
    <div class="mb-4 rounded-xl border-2 p-4" [class]="cls()[st.cls]">
      <div class="flex flex-wrap items-center gap-3 text-lg">
        <span class="h-3.5 w-3.5 shrink-0 rounded-full" [class]="dot()[st.cls]" aria-hidden="true"></span>
        <b>{{ st.title }}</b>
        <button type="button" class="btn ml-auto" (click)="test()" [disabled]="testing()">{{ testing() ? 'Probando…' : 'Probar conexión con Gemini' }}</button>
      </div>
      <p class="mt-1.5 text-sm">{{ st.text }}</p>
      @if (config().llm_ultima.cuando; as when) {
        <p class="mt-1 text-xs muted">Última llamada: {{ when }} · modelo <code>{{ config().llm_ultima.modelo }}</code> · {{ config().llm_ultima.uso }}@if (config().llm_ultima.segundos != null) { · {{ config().llm_ultima.segundos }} s }</p>
      }
      @if (result(); as r) {
        <p class="mt-2 whitespace-pre-wrap rounded-lg p-2 text-sm" [class]="r.ok ? 'bg-alta-bg text-alta' : 'bg-baja-bg text-baja'">{{ r.text }}</p>
      }
    </div>
  `,
})
export class GeminiCardComponent {
  private api = inject(ApiService);
  readonly config = input.required<AdminStatus['config']>();
  readonly changed = output<void>();
  protected readonly testing = signal(false);
  protected readonly result = signal<{ ok: boolean; text: string } | null>(null);

  protected readonly cls = computed(() => ({
    good: 'border-alta-bar bg-alta-bg dark:bg-emerald-950/50',
    bad: 'border-baja-bar bg-baja-bg dark:bg-red-950/50',
    unknown: 'border-media-bar bg-media-bg dark:bg-amber-950/50',
    off: 'border-gray-300 dark:border-gray-600',
  }));
  protected readonly dot = computed(() => ({
    good: 'bg-alta-bar ring-4 ring-alta-bar/25', bad: 'bg-baja-bar', unknown: 'bg-media-bar', off: 'bg-gray-400',
  }));

  protected readonly state = computed((): { cls: 'good' | 'bad' | 'unknown' | 'off'; title: string; text: string } => {
    const c = this.config();
    const last = c.llm_ultima;
    if (!c.llm_activo) return { cls: 'off', title: 'IA apagada', text: '«Usar IA» está en No: el chatbot responde en modo básico (reglas).' };
    if (!c.llm_listo) return { cls: 'bad', title: 'IA sin configurar', text: 'Falta la API key o el nombre del modelo.' };
    if (last.ok === true) return { cls: 'good', title: 'Gemini guiando la conversación', text: last.detalle ?? '' };
    if (last.ok === false) return { cls: 'bad', title: 'Gemini falla — el chatbot sigue en modo básico', text: last.detalle ?? '' };
    return { cls: 'unknown', title: 'Gemini sin probar', text: 'Aún no hubo llamadas desde que arrancó el servidor. Pulsa «Probar conexión».' };
  });

  async test(): Promise<void> {
    this.testing.set(true);
    try {
      const r = await this.api.llmTest();
      this.result.set(r.ok
        ? { ok: true, text: `✔ Gemini respondió: «${r.respuesta || 'ok'}»` + (r.aviso ? '\n' + r.aviso : '') }
        : { ok: false, text: '✘ ' + (r.detalle ?? 'Error') });
      this.changed.emit();
    } catch (e) {
      this.result.set({ ok: false, text: 'Error: ' + errorText(e) });
    } finally {
      this.testing.set(false);
    }
  }
}
