import { Component, ElementRef, afterNextRender, computed, effect, inject, signal, viewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { SendRequest } from '../../core/types';
import { SessionService } from '../../services/session.service';
import { CompatCardComponent } from '../../components/compat-card.component';
import { CompatPanelComponent } from '../../components/compat-panel.component';
import { ComparisonComponent } from '../../components/comparison.component';
import { DetailsCardComponent } from '../../components/details-card.component';
import { FamilySummaryComponent } from '../../components/family-summary.component';
import { MarkdownPipe } from '../../components/markdown.pipe';
import { ProgressStepsComponent } from '../../components/progress-steps.component';
import { RecCardsComponent } from '../../components/rec-cards.component';
import { RoadmapComponent } from '../../components/roadmap.component';
import { SobremesaFormComponent } from '../../components/sobremesa-form.component';
import { SobremesaComponent } from '../../components/sobremesa.component';
import { isDemoMode } from '../../core/format';

/** Chat del estudiante (Req 1-10 + spec «versión ganadora»). */
@Component({
  selector: 'cr-chat-page',
  imports: [
    FormsModule, MarkdownPipe, ProgressStepsComponent, CompatPanelComponent, RecCardsComponent, DetailsCardComponent,
    ComparisonComponent, RoadmapComponent, CompatCardComponent, FamilySummaryComponent, SobremesaFormComponent,
    SobremesaComponent,
  ],
  template: `
    <div class="mx-auto flex h-[calc(100dvh-3.5rem)] max-w-3xl flex-col">
      <!-- dónde estás + compatibilidad en vivo -->
      <div class="border-b border-gray-200 bg-white px-4 pb-3 pt-2 dark:border-gray-800 dark:bg-gray-900">
        <div class="relative">
          <div class="[&_p]:truncate [&_p]:pr-28"><cr-progress-steps [progress]="s.progress()" /></div>
          <div class="absolute -top-2.5 right-0 flex">
            <button type="button" class="min-h-11 rounded-lg px-2 text-sm muted hover:bg-gray-100 dark:hover:bg-gray-800"
                    (click)="go({ action: 'back', echo: '← Volver' })" [disabled]="s.busy()" aria-label="Volver un paso">← Atrás</button>
            <button type="button" class="min-h-11 min-w-11 rounded-lg muted hover:bg-gray-100 dark:hover:bg-gray-800"
                    (click)="restart()" aria-label="Empezar de nuevo" title="Empezar de nuevo">↺</button>
          </div>
        </div>
        @if (showCompat()) { <cr-compat-panel [compat]="s.compat()" [thinking]="s.busy()" /> }
      </div>

      @if (s.error(); as err) {
        <div class="mx-4 mt-2 flex flex-wrap items-center justify-between gap-2 rounded-xl bg-baja-bg p-3 text-sm text-baja dark:bg-red-950 dark:text-red-200" role="alert">
          <span>{{ err }}</span>
          <span class="flex gap-2">
            <button type="button" class="btn" (click)="s.retry()">Reintentar</button>
            <button type="button" class="btn" (click)="s.dismissError()">Cerrar</button>
          </span>
        </div>
      }

      <!-- conversación -->
      <div #scroller class="relative flex flex-1 flex-col gap-2.5 overflow-y-auto p-4" aria-live="polite" aria-label="Conversación">
        @for (e of s.log(); track $index; let i = $index) {
          @switch (e.from) {
            @case ('user') {
              <div class="max-w-[88%] self-end whitespace-pre-wrap rounded-2xl rounded-br-sm bg-brand-600 px-4 py-2.5 text-white">{{ e.text }}</div>
            }
            @case ('notice') {
              <div class="self-center rounded-xl bg-brand-50 px-4 py-2 text-sm muted dark:bg-gray-800" role="status">{{ e.text }}</div>
            }
            @case ('bot') {
              @let m = e.msg;
              @if (m.text) {
                <div class="md max-w-[88%] self-start rounded-2xl rounded-bl-sm border border-gray-200 bg-white px-4 py-2.5 shadow-sm dark:border-gray-700 dark:bg-gray-900">
                  <div [innerHTML]="m.text | markdown"></div>
                  @if (demo && m.ia) { <span class="mt-1.5 block text-xs opacity-70" title="Esta respuesta la redactó Gemini con los datos de tus carreras">✨ Respondido con Gemini</span> }
                  @if (demo && m.ia_analisis) { <span class="mt-1.5 block text-xs opacity-70" title="Gemini interpretó lo que escribiste para entender tus intereses">✨ Gemini analizó tu respuesta</span> }
                </div>
              }
              @if (m.payload; as p) {
                @switch (p.type) {
                  @case ('recommendations') { <cr-rec-cards [recs]="$any(p.data)" (send)="go($event)" /> }
                  @case ('details') { <cr-details-card [details]="$any(p.data)" /> }
                  @case ('comparison') { <cr-comparison [data]="$any(p.data)" (send)="go($event)" /> }
                  @case ('roadmap') { <cr-roadmap [data]="$any(p.data)" (send)="go($event)" /> }
                  @case ('compat') { <cr-compat-card [data]="$any(p.data)" /> }
                  @case ('family_summary') { <cr-family-summary [data]="$any(p.data)" /> }
                  @case ('sobremesa_form') { <cr-sobremesa-form [data]="$any(p.data)" (send)="go($event)" /> }
                  @case ('sobremesa') { <cr-sobremesa [data]="$any(p.data)" (send)="go($event)" /> }
                }
              }
              @if (m.buttons?.length) {
                <div class="flex flex-wrap gap-2 self-start">
                  @for (b of m.buttons; track $index) {
                    <button type="button" class="btn" [disabled]="i < s.turnStart() || s.busy()"
                            (click)="go({ action: b.action, value: b.value ?? null, echo: b.label })">{{ b.label }}</button>
                  }
                </div>
              }
              @if (m.chips?.length && i >= s.turnStart()) {
                <div class="flex flex-wrap gap-2 self-start">
                  @for (c of m.chips; track c) {
                    <button type="button" class="chip" [disabled]="s.busy()" (click)="go({ message: c })">{{ c }}</button>
                  }
                </div>
              }
            }
          }
        }
        @if (s.busy()) {
          <div class="flex gap-1 self-start rounded-2xl border border-gray-200 bg-white px-4 py-3 dark:border-gray-700 dark:bg-gray-900" role="status">
            <span class="cr-dot h-2 w-2 rounded-full bg-brand-400"></span>
            <span class="cr-dot h-2 w-2 rounded-full bg-brand-400 [animation-delay:.15s]"></span>
            <span class="cr-dot h-2 w-2 rounded-full bg-brand-400 [animation-delay:.3s]"></span>
            <span class="sr-only">Camino Real está escribiendo…</span>
          </div>
        }
      </div>

      <!-- escribir -->
      <form class="flex gap-2 border-t border-gray-200 bg-white px-4 py-3 pb-[calc(.75rem+env(safe-area-inset-bottom))] dark:border-gray-800 dark:bg-gray-900"
            (ngSubmit)="submit()" autocomplete="off">
        <label for="msg" class="sr-only">Escribe tu mensaje</label>
        <input #input id="msg" name="msg" [(ngModel)]="draft" maxlength="1000" placeholder="Escribe aquí…" [disabled]="s.busy()"
               class="min-h-11 min-w-0 flex-1 rounded-full border-gray-300 bg-surface-bg px-4 dark:border-gray-600 dark:bg-gray-800" />
        <button type="submit" class="btn btn-primary" [disabled]="s.busy() || !draft.trim()">Enviar</button>
      </form>
    </div>
  `,
})
export class ChatPage {
  protected readonly s = inject(SessionService);
  protected draft = '';
  /** ?demo=1 muestra cuándo intervino Gemini (útil ante el jurado, ruido para el estudiante). */
  protected readonly demo = isDemoMode();
  private readonly scroller = viewChild.required<ElementRef<HTMLElement>>('scroller');
  private readonly input = viewChild.required<ElementRef<HTMLInputElement>>('input');
  protected readonly showCompat = computed(() => {
    const step = this.s.progress()?.step ?? 1;
    return !!this.s.compat() && step >= 2 && step <= 4;
  });
  private readonly wasBusy = signal(false);

  constructor() {
    void this.s.start();
    // baja al último mensaje cada vez que cambia la conversación
    effect(() => {
      this.s.log();
      this.s.busy();
      queueMicrotask(() => setTimeout(() => {
        const el = this.scroller().nativeElement;
        el.scrollTop = el.scrollHeight;
      }));
    });
    // devuelve el foco al campo de texto al terminar cada turno
    effect(() => {
      const busy = this.s.busy();
      if (this.wasBusy() && !busy) setTimeout(() => this.input().nativeElement.focus());
      this.wasBusy.set(busy);
    });
    afterNextRender(() => this.input().nativeElement.focus());
  }

  go(req: SendRequest): void { void this.s.send(req); }

  submit(): void {
    const t = this.draft.trim();
    if (!t) return;
    this.draft = '';
    this.go({ message: t });
  }

  restart(): void {
    if (confirm('¿Empezar de nuevo? Se borrará tu conversación de este dispositivo.')) this.s.restart();
  }
}
