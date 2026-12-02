import { Component, ElementRef, afterNextRender, computed, effect, inject, signal, untracked, viewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { BotMessage, Discovery, SendRequest } from '../../core/types';
import { SessionService } from '../../services/session.service';
import { ClosingCardComponent } from '../../components/closing-card.component';
import { ComparisonComponent } from '../../components/comparison.component';
import { DetailsCardComponent } from '../../components/details-card.component';
import { DiscoveryComponent } from '../../components/discovery.component';
import { SignalsPanelComponent } from '../../components/signals-panel.component';
import { VoiceService } from '../../services/voice.service';
import { FamilySummaryComponent } from '../../components/family-summary.component';
import { MarkdownPipe } from '../../components/markdown.pipe';
import { ProgressStepsComponent } from '../../components/progress-steps.component';
import { RecCardsComponent } from '../../components/rec-cards.component';
import { RoadmapComponent } from '../../components/roadmap.component';
import { SobremesaFormComponent } from '../../components/sobremesa-form.component';
import { SobremesaComponent } from '../../components/sobremesa.component';
import { isDemoMode } from '../../core/format';

/**
 * Conversación de PathFinder en 4 actos: me escucha → me descubro → exploro opciones → converso en casa.
 * Por voz (la persona decide cuándo terminó y revisa el texto antes de enviarlo) o por texto.
 */
@Component({
  selector: 'cr-chat-page',
  imports: [
    FormsModule, MarkdownPipe, ProgressStepsComponent, SignalsPanelComponent, RecCardsComponent, DetailsCardComponent,
    ComparisonComponent, RoadmapComponent, FamilySummaryComponent, SobremesaFormComponent, SobremesaComponent,
    DiscoveryComponent, ClosingCardComponent,
  ],
  template: `
    <div class="mx-auto flex h-[calc(100dvh-3.5rem)] max-w-3xl flex-col">
      <!-- dónde estás + lo que voy descubriendo de ti -->
      <div class="border-b border-gray-200 bg-white px-4 pb-3 pt-2 dark:border-gray-800 dark:bg-gray-900">
        <div class="relative">
          <div class="[&_p]:truncate [&_p]:pr-28"><cr-progress-steps [progress]="s.progress()" /></div>
          <div class="absolute -top-2.5 right-0 flex items-center">
            @if (s.modo(); as modo) {
              <span class="mr-1 inline-flex items-center rounded-full px-2 py-0.5 text-xs"
                    [class]="modo === 'ia' ? 'bg-brand-50 text-brand-700 dark:bg-gray-800 dark:text-brand-300' : 'bg-media-bg text-ink dark:bg-amber-950 dark:text-amber-100'"
                    [title]="modo === 'ia' ? 'Gemini te está acompañando: entiende lo que cuentas y te responde' : 'La IA no está disponible: sigo en modo básico sin perder tu progreso'"
                    role="status" aria-live="polite">
                @if (modo === 'ia') {
                  <span aria-hidden="true">✨</span><span class="hidden sm:inline"> IA</span><span class="sr-only">Modo IA activo</span>
                } @else {
                  <span class="hidden sm:inline">Modo básico</span><span class="sm:hidden" aria-hidden="true">⚡</span><span class="sr-only">Modo básico activo (sin IA)</span>
                }
              </span>
            }
            @if (v.canSpeak) {
              <button type="button" class="min-h-11 min-w-11 rounded-lg muted hover:bg-gray-100 dark:hover:bg-gray-800"
                      (click)="v.toggleSpeak()" [attr.aria-pressed]="v.speakReplies()"
                      [attr.aria-label]="v.speakReplies() ? 'Dejar de leer en voz alta' : 'Leer respuestas en voz alta'"
                      [title]="v.speakReplies() ? 'Dejar de leer en voz alta' : 'Leer respuestas en voz alta'">{{ v.speakReplies() ? '🔊' : '🔈' }}</button>
            }
            <button type="button" class="min-h-11 rounded-lg px-2 text-sm muted hover:bg-gray-100 dark:hover:bg-gray-800"
                    (click)="go({ action: 'back', echo: '← Volver' })" [disabled]="s.busy()" aria-label="Volver un paso">← Atrás</button>
            <!-- R6: botón de reinicio abre diálogo inline en lugar de confirm() -->
            <button type="button" class="min-h-11 min-w-11 rounded-lg muted hover:bg-gray-100 dark:hover:bg-gray-800"
                    (click)="confirmingRestart.set(true)" aria-label="Empezar de nuevo" title="Empezar de nuevo">↺</button>
          </div>
        </div>
        @if (showSignals()) { <cr-signals-panel [senales]="s.senales()" [thinking]="s.busy()" /> }
      </div>

      <!-- R6: diálogo inline de confirmación de reinicio (sin confirm() del navegador) -->
      @if (confirmingRestart()) {
        <div class="mx-4 mt-2 rounded-xl border border-gray-200 bg-white p-3 dark:border-gray-700 dark:bg-gray-900" role="dialog" aria-modal="false" aria-label="Confirmar reinicio">
          <p class="text-sm font-semibold">¿Empezar de nuevo? Se borrará tu conversación guardada en este dispositivo.</p>
          <div class="mt-2 flex flex-wrap gap-2">
            <button type="button" class="btn btn-primary min-h-11" (click)="confirmRestart()">Sí, empezar de nuevo</button>
            <button type="button" class="btn min-h-11" (click)="confirmingRestart.set(false)">Cancelar</button>
          </div>
        </div>
      }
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
      <div #scroller class="relative flex flex-1 flex-col gap-2.5 overflow-y-auto p-4" aria-live="polite" aria-label="Conversación"
           (scroll)="onScroll()">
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
                  @if (demo && m.ia) { <span class="mt-1.5 block text-xs opacity-70" title="Gemini interpretó lo que contaste y redactó esta respuesta con los datos cargados">✨ Gemini</span> }
                </div>
              }
              @if (m.payload; as p) {
                @switch (p.type) {
                  @case ('recommendations') { <cr-rec-cards [recs]="$any(p.data)" (send)="go($event)" /> }
                  @case ('details') { <cr-details-card [details]="$any(p.data)" /> }
                  @case ('comparison') { <cr-comparison [data]="$any(p.data)" (send)="go($event)" /> }
                  @case ('roadmap') { <cr-roadmap [data]="$any(p.data)" /> }
                  <!-- R3: active también cuando la fase actual es discover/edit, independiente del índice en el log -->
                  @case ('discovery') { <cr-discovery [data]="$any(p.data)" [active]="(i >= s.turnStart() || isDiscoverPhase()) && !s.busy()" (send)="go($event)" /> }
                  @case ('family_summary') { <cr-family-summary [data]="$any(p.data)" /> }
                  @case ('sobremesa_form') { <cr-sobremesa-form [data]="$any(p.data)" (send)="go($event)" /> }
                  @case ('sobremesa') { <cr-sobremesa [data]="$any(p.data)" (send)="go($event)" /> }
                  @case ('closing_card') { <cr-closing-card [data]="$any(p.data)" (send)="go($event)" /> }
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
          <div class="flex items-center gap-1 self-start rounded-2xl border border-gray-200 bg-white px-4 py-3 dark:border-gray-700 dark:bg-gray-900" role="status">
            <span class="cr-dot h-2 w-2 rounded-full bg-brand-400" aria-hidden="true"></span>
            <span class="cr-dot h-2 w-2 rounded-full bg-brand-400 [animation-delay:.15s]" aria-hidden="true"></span>
            <span class="cr-dot h-2 w-2 rounded-full bg-brand-400 [animation-delay:.3s]" aria-hidden="true"></span>
            <span class="ml-2 text-xs muted">PathFinder está pensando…</span>
          </div>
        }
        <!-- C2: badge «↓ Nueva respuesta» — aparece cuando llega contenido nuevo y el usuario no está al fondo -->
        @if (hasNewMessage()) {
          <button type="button"
                  class="sticky bottom-2 self-end rounded-full bg-brand-600 px-3 py-1.5 text-sm font-semibold text-white shadow-lg transition hover:bg-brand-700 dark:bg-brand-400 dark:text-gray-950"
                  (click)="scrollToBottom()"
                  aria-label="Nueva respuesta disponible, ir al final">
            ↓ Nueva respuesta
          </button>
        }
      </div>

      <!-- hablar (principal) o escribir: la persona decide cuándo terminó; nada se envía sin su confirmación -->
      <div class="border-t border-gray-200 bg-white px-4 py-3 pb-[calc(.75rem+env(safe-area-inset-bottom))] dark:border-gray-800 dark:bg-gray-900">
        @if (v.active()) {
          <section aria-labelledby="rec-estado">
            <div class="flex items-center justify-between gap-2">
              <p id="rec-estado" class="flex items-center gap-2 font-semibold" role="status">
                @if (v.listening()) {
                  <span class="h-3 w-3 animate-pulse rounded-full bg-red-600" aria-hidden="true"></span> Grabando
                } @else {
                  Procesando lo que dijiste…
                }
              </p>
              <p class="text-sm tabular-nums muted">
                <span class="sr-only">Tiempo grabado: </span>{{ clock(v.elapsed()) }} <span aria-hidden="true">/</span><span class="sr-only">de un máximo de</span> {{ clock(v.maxSeconds) }}
              </p>
            </div>
            <p class="mt-0.5 text-sm muted">Tómate tu tiempo: las pausas no cortan la grabación. Cuando acabes, toca «Terminé» y podrás revisar el texto antes de enviarlo.</p>
            <p class="mt-2 max-h-28 overflow-y-auto rounded-lg bg-surface-bg p-2 dark:bg-gray-800" aria-label="Lo que voy entendiendo">{{ v.transcript() || 'Te escucho…' }}</p>
            <div class="mt-2 flex gap-2">
              <button #finishBtn type="button" class="btn btn-primary flex-1" (click)="v.finish()" [disabled]="!v.listening()">✓ Terminé</button>
              <!-- R4: «Cancelar y borrar» deja claro que descarta lo grabado -->
              <button type="button" class="btn" (click)="v.cancel()">Cancelar y borrar</button>
            </div>
          </section>
        } @else {
          @if (v.error(); as verr) {
            <div class="mb-2 rounded-lg bg-media-bg p-3 text-sm text-ink dark:bg-amber-950 dark:text-amber-100" role="alert">
              <p>{{ verr }}</p>
              <div class="mt-2 flex flex-wrap gap-2">
                @if (v.errorKind() !== 'unsupported') {
                  <button type="button" class="btn" (click)="startMic()" [disabled]="s.busy()">🎙️ Intentar de nuevo</button>
                }
                <button type="button" class="btn" (click)="writeInstead()">⌨️ Escribir mi respuesta</button>
              </div>
            </div>
          } @else if (v.notice(); as note) {
            <div class="mb-2 flex items-start justify-between gap-2 rounded-lg bg-brand-50 p-2 text-sm dark:bg-gray-800" role="status">
              <span>{{ note }}</span>
              <button type="button" class="min-h-11 min-w-11 shrink-0 rounded-lg muted hover:bg-gray-100 dark:hover:bg-gray-700"
                      (click)="v.dismiss()" aria-label="Cerrar aviso">✕</button>
            </div>
          }
          @if (reviewing()) {
            <div class="mb-2 flex flex-wrap items-center justify-between gap-2 text-sm" role="status">
              <span>Revisa el texto de tu grabación: puedes corregirlo y luego tocar «Enviar».</span>
              <button type="button" class="btn" (click)="rerecord()" [disabled]="s.busy()">Borrar y grabar de nuevo</button>
            </div>
          }
          <!-- M4: banner de ayuda la primera vez que el estudiante ve el micrófono -->
          @if (v.canListen && !micHintDismissed() && !reviewing()) {
            <div class="mb-2 flex items-start justify-between gap-2 rounded-lg bg-brand-50 p-2 text-sm dark:bg-gray-800" role="status">
              <span>También puedes responder <strong>hablando</strong>: toca <strong>🎙️ Hablar</strong>, di lo que quieras con calma y toca «Terminé» cuando acabes. Las pausas no cortan la grabación.</span>
              <button type="button" class="min-h-11 min-w-11 shrink-0 rounded-lg muted hover:bg-gray-100 dark:hover:bg-gray-700"
                      (click)="dismissMicHint()" aria-label="Cerrar sugerencia del micrófono">✕</button>
            </div>
          }
          <form class="flex items-end gap-2" (ngSubmit)="submit()" autocomplete="off">
            @if (v.canListen) {
              <!-- R1: etiqueta visible «Hablar» junto al ícono del micrófono -->
              <button type="button" class="flex h-12 shrink-0 items-center gap-1.5 rounded-full bg-brand-600 px-3 text-white shadow transition hover:bg-brand-700 dark:bg-brand-400 dark:text-gray-950"
                      (click)="startMic()" [disabled]="s.busy()"
                      [attr.aria-label]="reviewing() ? 'Grabar otra parte de tu respuesta' : 'Grabar tu respuesta con la voz'"
                      [title]="reviewing() ? 'Grabar otra parte' : 'Grabar tu respuesta con la voz'">
                <span aria-hidden="true" class="text-xl">🎙️</span>
                <span class="text-sm font-semibold">{{ reviewing() ? 'Más' : 'Hablar' }}</span>
              </button>
            }
            <label for="msg" class="sr-only">{{ reviewing() ? 'Revisa y corrige tu respuesta' : 'Escribe tu mensaje' }}</label>
            @if (reviewing()) {
              <textarea #input id="msg" name="msg" rows="3" [ngModel]="draft()" (ngModelChange)="draft.set($event)" [disabled]="s.busy()"
                        class="min-h-11 min-w-0 flex-1 rounded-2xl border-gray-300 bg-surface-bg px-4 py-2 dark:border-gray-600 dark:bg-gray-800"></textarea>
            } @else {
              <!-- F4: placeholder solo dice «Escribe aquí…» — el botón «Hablar» ya cubre la instrucción de voz -->
              <input #input id="msg" name="msg" [ngModel]="draft()" (ngModelChange)="draft.set($event)" [maxlength]="v.maxChars" [disabled]="s.busy()"
                     placeholder="Escribe aquí…"
                     class="min-h-11 min-w-0 flex-1 rounded-full border-gray-300 bg-surface-bg px-4 dark:border-gray-600 dark:bg-gray-800" />
            }
            <button type="submit" class="btn btn-primary" [disabled]="s.busy() || !draft().trim() || tooLong()">Enviar</button>
          </form>
          @if (tooLong()) {
            <p class="mt-1 text-sm text-baja dark:text-red-300" role="status">
              Tu respuesta tiene {{ draft().length }} caracteres y el máximo es {{ v.maxChars }}. Acórtala un poco o envía una parte ahora y el resto después.
            </p>
          }
        }
      </div>
    </div>
  `,
})
export class ChatPage {
  protected readonly s = inject(SessionService);
  protected readonly v = inject(VoiceService);
  protected readonly draft = signal('');
  /** El texto del cuadro viene de una grabación y se está revisando antes de enviarlo. */
  protected readonly reviewing = signal(false);
  protected readonly tooLong = computed(() => this.draft().length > this.v.maxChars);
  /** ?demo=1 muestra cuándo intervino Gemini (útil ante el jurado, ruido para el estudiante). */
  protected readonly demo = isDemoMode();
  private readonly scroller = viewChild.required<ElementRef<HTMLElement>>('scroller');
  private readonly input = viewChild<ElementRef<HTMLInputElement | HTMLTextAreaElement>>('input');
  private readonly finishBtn = viewChild<ElementRef<HTMLButtonElement>>('finishBtn');
  protected readonly showSignals = computed(() => {
    const step = this.s.progress()?.step ?? 1;
    return !!this.s.senales()?.length && step >= 2 && step <= 3;
  });
  private readonly wasBusy = signal(false);

  /** R6: controla el diálogo inline de confirmación de reinicio. */
  /** C2: señal para el badge «↓ Nueva respuesta»: true cuando hay contenido nuevo y el usuario no está al fondo. */
  protected readonly hasNewMessage = signal(false);
  protected readonly confirmingRestart = signal(false);

  /** R3: true cuando la fase actual es discover o edit (el perfil es editable desde cualquier mensaje en el log). */
  protected readonly isDiscoverPhase = computed(() => {
    const phase = (this.s.progress() as any)?.label;
    // STEPS[2] = 'Tu perfil' → fases discover y edit
    return phase === 'Tu perfil';
  });

  /** M4: si el estudiante ya vio/cerró el banner de ayuda del micrófono, no lo mostramos de nuevo. */
  private static readonly MIC_HINT_KEY = 'cr.mic_hint_dismissed';
  protected readonly micHintDismissed = signal(
    typeof localStorage !== 'undefined' && !!localStorage.getItem(ChatPage.MIC_HINT_KEY)
  );

  constructor() {
    void this.s.start();
    // C2: scroll inteligente — baja solo si el usuario ya está cerca del fondo; si no, muestra el badge
    effect(() => {
      this.s.log();
      this.s.busy();
      queueMicrotask(() => setTimeout(() => {
        const el = this.scroller().nativeElement;
        const nearBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 80;
        if (nearBottom) {
          el.scrollTop = el.scrollHeight;
          this.hasNewMessage.set(false);
        } else {
          this.hasNewMessage.set(true);
        }
      }));
    });
    // devuelve el foco al campo de texto al terminar cada turno
    effect(() => {
      const busy = this.s.busy();
      if (this.wasBusy() && !busy) this.focusInput();
      this.wasBusy.set(busy);
    });
    // al empezar a grabar, el foco va a «Terminé» (teclado y lector de pantalla saben cómo terminar)
    effect(() => {
      const btn = this.finishBtn();
      if (btn && this.v.listening()) untracked(() => setTimeout(() => btn.nativeElement.focus()));
    });
    // la grabación terminada pasa al cuadro de texto para revisarla: nunca se envía sola
    effect(() => {
      if (this.v.status() !== 'review') return;
      untracked(() => {
        const text = this.v.take();
        if (!text) return;
        this.draft.update((d) => `${d.trim()} ${text}`.trim());
        this.reviewing.set(true);
        this.focusInput();
      });
    });
    // si el estudiante habló por voz, PathFinder le responde en voz alta
    effect(() => {
      const batch = this.s.lastBatch();
      untracked(() => this.v.speak(batch.map((m) => [m.text ?? '', ...this.spokenMoments(m)].join('. ')).filter(Boolean).join('. ')));
    });
    afterNextRender(() => this.focusInput());
  }

  /** El momento WOW también se escucha: «Cuando organicé el campeonato… Ahí vi liderazgo y organización». */
  private spokenMoments(m: BotMessage): string[] {
    if (m.payload?.type !== 'discovery') return [];
    return (m.payload.data as Discovery).momentos.map((x) => `${x.titulo}. Ahí vi ${x.senales.join(', ')}`);
  }

  private focusInput(): void {
    setTimeout(() => this.input()?.nativeElement.focus());
  }

  protected clock(sec: number): string {
    return `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, '0')}`;
  }

  startMic(): void {
    if (this.s.busy()) return;
    this.v.start();
  }

  rerecord(): void {
    this.draft.set('');
    this.reviewing.set(false);
    this.startMic();
  }

  writeInstead(): void {
    this.v.dismiss();
    this.focusInput();
  }

  go(req: SendRequest): void { void this.s.send(req); }

  submit(): void {
    const t = this.draft().trim();
    if (!t || this.tooLong() || this.s.busy()) return;
    if (this.reviewing()) this.v.speakReplies.set(true); // habló por voz: le respondo en voz alta
    this.draft.set('');
    this.reviewing.set(false);
    this.v.dismiss();
    this.go({ message: t });
  }

  /** R6: confirmado por el diálogo inline, ya no usa confirm() del navegador. */
  confirmRestart(): void {
    this.confirmingRestart.set(false);
    this.v.cancel();
    this.draft.set('');
    this.reviewing.set(false);
    this.s.restart();
  }

  /** C2: el usuario scrolleó manualmente — si llegó al fondo, ocultamos el badge. */
  onScroll(): void {
    const el = this.scroller().nativeElement;
    const nearBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 80;
    if (nearBottom) this.hasNewMessage.set(false);
  }

  /** C2: bajar al fondo programáticamente y ocultar el badge. */
  scrollToBottom(): void {
    const el = this.scroller().nativeElement;
    el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' });
    this.hasNewMessage.set(false);
  }

  /** M4: cierra el banner y persiste en localStorage para no mostrarlo de nuevo. */
  dismissMicHint(): void {
    this.micHintDismissed.set(true);
    try { localStorage.setItem(ChatPage.MIC_HINT_KEY, '1'); } catch { /* modo privado */ }
  }
}
