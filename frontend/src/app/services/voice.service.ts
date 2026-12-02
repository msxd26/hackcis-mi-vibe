import { Injectable, NgZone, computed, inject, signal } from '@angular/core';
import { RecognitionLike, VoiceErrorKind, VoiceSession, VoiceStatus } from './voice-session';

/**
 * Conversación por voz (gratuita, en el navegador). El estudiante decide cuándo terminó: las pausas no cortan
 * la grabación y el texto queda para revisar antes de enviarlo (ver `VoiceSession`). Si habló por voz, las
 * respuestas se leen en voz alta (se puede apagar). El audio nunca sale del navegador hacia nuestro servidor:
 * solo se envía el texto que la persona confirma.
 */
@Injectable({ providedIn: 'root' })
export class VoiceService {
  private zone = inject(NgZone);
  private readonly Ctor: (new () => RecognitionLike) | null = typeof window === 'undefined' ? null
    : ((window as any).SpeechRecognition || (window as any).webkitSpeechRecognition || null);
  readonly canListen = !!this.Ctor;
  readonly canSpeak = typeof window !== 'undefined' && 'speechSynthesis' in window;

  readonly status = signal<VoiceStatus>('idle');
  /** Lo que se va transcribiendo mientras el estudiante habla (provisional). */
  readonly transcript = signal('');
  readonly error = signal<string | null>(null);
  readonly errorKind = signal<VoiceErrorKind | null>(null);
  readonly notice = signal<string | null>(null);
  /** Segundos grabados (para el contador visible) y límite técnico. */
  readonly elapsed = signal(0);
  readonly listening = computed(() => this.status() === 'listening');
  readonly active = computed(() => this.status() === 'listening' || this.status() === 'processing');
  /** Leer en voz alta las respuestas (se activa al enviar una respuesta dictada). */
  readonly speakReplies = signal(false);

  private readonly session = new VoiceSession({
    create: () => new this.Ctor!(),
    onChange: () => this.zone.run(() => this.sync()),
  });
  readonly maxSeconds = this.session.maxSeconds;
  readonly maxChars = this.session.maxChars;
  private tick: ReturnType<typeof setInterval> | null = null;

  /** Empieza a grabar (o sigue después de una revisión). */
  start(): void {
    if (!this.Ctor) return;
    this.stopSpeaking();
    this.session.start();
  }

  /** «Terminé»: deja de grabar y pasa el texto a revisión. */
  finish(): void { this.session.finish(); }

  /** «Cancelar»: descarta lo grabado; la conversación queda igual. */
  cancel(): void { this.session.cancel(); }

  /** Toma el texto listo para revisar (una sola vez). */
  take(): string | null { return this.session.take(); }

  dismiss(): void { this.session.dismiss(); }

  private sync(): void {
    const s = this.session;
    this.status.set(s.status);
    this.transcript.set(s.transcript);
    this.error.set(s.error);
    this.errorKind.set(s.errorKind);
    this.notice.set(s.notice);
    if (s.status === 'listening' && !this.tick) {
      this.elapsed.set(0);
      this.tick = setInterval(() => this.elapsed.set(Math.floor((Date.now() - s.startedAt) / 1000)), 1000);
    } else if (s.status !== 'listening' && this.tick) {
      clearInterval(this.tick);
      this.tick = null;
    }
  }

  speak(text: string): void {
    if (!this.canSpeak || !this.speakReplies() || !text.trim()) return;
    const clean = text.replace(/[*_#>`•]/g, '').replace(/\p{Extended_Pictographic}/gu, '').replace(/\s+/g, ' ');
    const u = new SpeechSynthesisUtterance(clean);
    u.lang = 'es-PE';
    const voice = speechSynthesis.getVoices().find((v) => v.lang.startsWith('es'));
    if (voice) u.voice = voice;
    speechSynthesis.speak(u);
  }

  stopSpeaking(): void { if (this.canSpeak) speechSynthesis.cancel(); }

  toggleSpeak(): void {
    this.speakReplies.update((v) => !v);
    if (!this.speakReplies()) this.stopSpeaking();
  }
}
