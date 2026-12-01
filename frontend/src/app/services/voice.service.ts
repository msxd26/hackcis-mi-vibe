import { Injectable, NgZone, inject, signal } from '@angular/core';

/** Subconjunto de la Web Speech API que usamos (no viene tipado en lib.dom de todos los navegadores). */
interface Recognition {
  lang: string; interimResults: boolean; continuous: boolean; maxAlternatives: number;
  start(): void; stop(): void;
  onresult: ((e: any) => void) | null;
  onerror: ((e: any) => void) | null;
  onend: (() => void) | null;
}

/**
 * Conversación por voz (gratuita, en el navegador): el estudiante habla y el texto se envía al terminar.
 * Si habló por voz, las respuestas se leen en voz alta (se puede apagar). El audio nunca sale del navegador
 * hacia nuestro servidor: solo se envía el texto reconocido.
 */
@Injectable({ providedIn: 'root' })
export class VoiceService {
  private zone = inject(NgZone);
  private readonly Ctor: (new () => Recognition) | null = typeof window === 'undefined' ? null
    : ((window as any).SpeechRecognition || (window as any).webkitSpeechRecognition || null);
  readonly canListen = !!this.Ctor;
  readonly canSpeak = typeof window !== 'undefined' && 'speechSynthesis' in window;
  readonly listening = signal(false);
  /** Lo que se va reconociendo mientras el estudiante habla. */
  readonly interim = signal('');
  readonly error = signal<string | null>(null);
  /** Leer en voz alta las respuestas (se activa al hablar por voz). */
  readonly speakReplies = signal(false);
  private rec: Recognition | null = null;

  listen(onFinal: (text: string) => void): void {
    if (!this.Ctor || this.listening()) return;
    this.stopSpeaking();
    const rec = new this.Ctor();
    rec.lang = 'es-PE';
    rec.interimResults = true;
    rec.continuous = false;
    rec.maxAlternatives = 1;
    let finalText = '';
    rec.onresult = (e) => this.zone.run(() => {
      let partial = '';
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const r = e.results[i];
        if (r.isFinal) finalText += r[0].transcript + ' ';
        else partial += r[0].transcript;
      }
      this.interim.set((finalText + partial).trim());
    });
    rec.onerror = (e) => this.zone.run(() => {
      const code = e?.error;
      this.error.set(code === 'not-allowed' || code === 'service-not-allowed'
        ? 'Necesito permiso para usar el micrófono. También puedes escribir.'
        : code === 'no-speech' ? 'No te escuché bien, ¿intentamos de nuevo?'
          : 'No pude usar el micrófono. Puedes escribir tu respuesta.');
    });
    rec.onend = () => this.zone.run(() => {
      this.listening.set(false);
      this.rec = null;
      const text = finalText.trim();
      this.interim.set('');
      if (text) {
        this.speakReplies.set(true);
        onFinal(text);
      }
    });
    this.error.set(null);
    this.interim.set('');
    this.rec = rec;
    this.listening.set(true);
    try { rec.start(); } catch { this.listening.set(false); this.rec = null; }
  }

  stop(): void { this.rec?.stop(); }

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
