/**
 * Máquina de estados de una grabación por voz (Web Speech API), sin Angular para poder probarla con `node --test`.
 *
 * Quien decide cuándo terminó es la persona, no el silencio:
 * - El reconocimiento se pide en modo continuo y, si el navegador lo corta por su cuenta (pausa larga, «no-speech»,
 *   límite interno del servicio), se vuelve a iniciar sin perder lo ya transcrito.
 * - Solo `finish()` (botón «Terminé»), `cancel()` o el límite visible de duración cierran la grabación.
 * - Al terminar, el texto queda en revisión: nunca se envía solo. `take()` lo entrega una única vez.
 */

export type VoiceStatus = 'idle' | 'listening' | 'processing' | 'review' | 'error';
export type VoiceErrorKind = 'permission' | 'device' | 'network' | 'unsupported' | 'transcription';

/** Subconjunto de SpeechRecognition que usamos. */
export interface RecognitionLike {
  lang: string; interimResults: boolean; continuous: boolean; maxAlternatives: number;
  start(): void; stop(): void; abort(): void;
  onresult: ((e: any) => void) | null;
  onerror: ((e: any) => void) | null;
  onend: (() => void) | null;
}

export interface VoiceSessionOptions {
  create: () => RecognitionLike;
  onChange: () => void;
  /** Límites técnicos por grabación (visibles para el usuario). */
  maxMs?: number;
  maxChars?: number;
  now?: () => number;
  setTimer?: (fn: () => void, ms: number) => unknown;
  clearTimer?: (id: unknown) => void;
}

export const MAX_RECORDING_MS = 3 * 60 * 1000;
/** El servidor acepta mensajes de hasta 1000 caracteres. */
export const MAX_CHARS = 1000;
/** Si tras pulsar «Terminé» el navegador no avisa el cierre, se pasa a revisión igual. */
const FINISH_GRACE_MS = 2500;
/** Reinicios seguidos sin oír nada en menos de este tiempo = el servicio no funciona (evita un bucle). */
const RESTART_WINDOW_MS = 1500;
const MAX_FAST_RESTARTS = 4;

const MESSAGES: Record<VoiceErrorKind, string> = {
  permission: 'No tengo permiso para usar el micrófono. Puedes activarlo en la configuración del navegador '
    + '(el ícono del candado junto a la dirección) y volver a intentar, o escribir tu respuesta.',
  device: 'No encuentro un micrófono o se desconectó. Revisa que esté conectado y vuelve a intentar, '
    + 'o escribe tu respuesta.',
  network: 'Se perdió la conexión con el servicio de voz del navegador. Vuelve a intentar o escribe tu respuesta.',
  unsupported: 'Tu navegador no puede transcribir voz en español. Escribe tu respuesta.',
  transcription: 'No pude transcribir lo que dijiste. Vuelve a intentar o escribe tu respuesta.',
};

const ERROR_KIND: Record<string, VoiceErrorKind> = {
  'not-allowed': 'permission', 'service-not-allowed': 'permission', 'audio-capture': 'device',
  network: 'network', 'language-not-supported': 'unsupported', 'bad-grammar': 'transcription',
};

export class VoiceSession {
  status: VoiceStatus = 'idle';
  /** Texto confirmado por el reconocedor. */
  finalText = '';
  /** Texto provisional de la frase en curso. */
  interim = '';
  /** Texto en revisión (lo que se enviará si la persona confirma). */
  reviewText = '';
  error: string | null = null;
  errorKind: VoiceErrorKind | null = null;
  /** Aviso no bloqueante (p. ej., se llegó al límite de duración). */
  notice: string | null = null;
  startedAt = 0;

  private readonly opts: VoiceSessionOptions;
  private readonly maxMs: number;
  readonly maxChars: number;
  private readonly now: () => number;
  private readonly setTimer: (fn: () => void, ms: number) => unknown;
  private readonly clearTimer: (id: unknown) => void;
  private rec: RecognitionLike | null = null;
  /** Cada grabación tiene su número: los eventos tardíos de una grabación anterior se ignoran. */
  private gen = 0;
  private limitTimer: unknown = null;
  private graceTimer: unknown = null;
  private lastStart = 0;
  private fastRestarts = 0;

  constructor(opts: VoiceSessionOptions) {
    this.opts = opts;
    this.maxMs = opts.maxMs ?? MAX_RECORDING_MS;
    this.maxChars = opts.maxChars ?? MAX_CHARS;
    this.now = opts.now ?? (() => Date.now());
    this.setTimer = opts.setTimer ?? ((fn, ms) => setTimeout(fn, ms));
    this.clearTimer = opts.clearTimer ?? ((id) => clearTimeout(id as ReturnType<typeof setTimeout>));
  }

  get transcript(): string {
    return `${this.finalText} ${this.interim}`.replace(/\s+/g, ' ').trim();
  }

  get maxSeconds(): number {
    return Math.round(this.maxMs / 1000);
  }

  /** Empieza a grabar. No hace nada si ya está grabando o procesando. */
  start(): boolean {
    if (this.status === 'listening' || this.status === 'processing') return false;
    this.gen++;
    this.finalText = '';
    this.interim = '';
    this.reviewText = '';
    this.error = null;
    this.errorKind = null;
    this.notice = null;
    this.fastRestarts = 0;
    this.startedAt = this.now();
    this.status = 'listening';
    this.limitTimer = this.setTimer(() => this.onLimit(), this.maxMs);
    if (!this.launch()) return false;
    this.changed();
    return true;
  }

  /** «Terminé»: cierra la grabación y deja el texto en revisión (no lo envía). */
  finish(): void {
    if (this.status !== 'listening') return;
    this.status = 'processing';
    this.clear('limit');
    const gen = this.gen;
    this.graceTimer = this.setTimer(() => { if (gen === this.gen && this.status === 'processing') this.toReview(); },
      FINISH_GRACE_MS);
    try { this.rec?.stop(); } catch { this.toReview(); return; }
    this.changed();
  }

  /** Descarta la grabación actual (o el texto en revisión) sin tocar el resto de la conversación. */
  cancel(): void {
    this.gen++;
    this.clear('limit');
    this.clear('grace');
    const rec = this.rec;
    this.rec = null;
    try { rec?.abort(); } catch { /* ya estaba cerrado */ }
    this.finalText = '';
    this.interim = '';
    this.reviewText = '';
    this.error = null;
    this.errorKind = null;
    this.notice = null;
    this.status = 'idle';
    this.changed();
  }

  /** Entrega el texto en revisión UNA sola vez (evita envíos duplicados) y vuelve a «listo». */
  take(): string | null {
    if (this.status !== 'review' || !this.reviewText) return null;
    const text = this.reviewText;
    this.reviewText = '';
    this.notice = null;
    this.status = 'idle';
    this.changed();
    return text;
  }

  /** Cierra el aviso de error y vuelve a «listo». */
  dismiss(): void {
    if (this.status === 'error') this.status = 'idle';
    this.error = null;
    this.errorKind = null;
    this.notice = null;
    this.changed();
  }

  // ------------------------------------------------------------------ interno

  private launch(): boolean {
    const gen = this.gen;
    let rec: RecognitionLike;
    try {
      rec = this.opts.create();
    } catch {
      this.fail('unsupported');
      return false;
    }
    rec.lang = 'es-PE';
    rec.interimResults = true;
    rec.continuous = true; // con `false` el navegador termina en la primera pausa (la causa del corte)
    rec.maxAlternatives = 1;
    rec.onresult = (e) => { if (gen === this.gen) this.onResult(e); };
    rec.onerror = (e) => { if (gen === this.gen) this.onError(e?.error); };
    rec.onend = () => { if (gen === this.gen) this.onEnd(); };
    this.rec = rec;
    this.lastStart = this.now();
    try {
      rec.start();
    } catch {
      this.fail('transcription');
      return false;
    }
    return true;
  }

  private onResult(e: any): void {
    let partial = '';
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const r = e.results[i];
      if (r.isFinal) this.finalText = `${this.finalText} ${r[0].transcript}`.trim();
      else partial += r[0].transcript;
    }
    this.interim = partial.trim();
    this.fastRestarts = 0;
    this.changed();
    if (this.status === 'listening' && this.finalText.length >= this.maxChars) {
      this.finish();
      this.notice = `Llegaste al máximo de ${this.maxChars} caracteres por respuesta. Revisa el texto y envíalo; `
        + 'lo que te falte puedes contarlo en tu siguiente mensaje.';
      this.changed();
    }
  }

  private onError(code: string | undefined): void {
    // «no-speech» = una pausa; «aborted» = lo cerramos nosotros. Ninguno termina la intervención.
    if (!code || code === 'no-speech' || code === 'aborted') return;
    this.fail(ERROR_KIND[code] ?? 'transcription');
  }

  private onEnd(): void {
    this.rec = null;
    if (this.status === 'processing') {
      this.toReview();
      return;
    }
    if (this.status !== 'listening') return;
    // El navegador cerró por su cuenta (pausa, límite interno): seguimos grabando con lo ya transcrito.
    if (this.interim) {
      this.finalText = `${this.finalText} ${this.interim}`.trim();
      this.interim = '';
    }
    const quick = this.now() - this.lastStart < RESTART_WINDOW_MS;
    this.fastRestarts = quick ? this.fastRestarts + 1 : 0;
    if (this.fastRestarts > MAX_FAST_RESTARTS) {
      this.fail('transcription');
      return;
    }
    this.launch();
    this.changed();
  }

  private onLimit(): void {
    if (this.status !== 'listening') return;
    this.finish();
    const min = Math.round(this.maxMs / 60000);
    this.notice = `Llegaste al límite de ${min} ${min === 1 ? 'minuto' : 'minutos'} por grabación. Revisa el texto; `
      + 'si te faltó algo, puedes grabar otra parte o escribirla.';
    this.changed();
  }

  private toReview(): void {
    this.clear('grace');
    this.clear('limit');
    this.rec = null;
    const text = this.transcript;
    this.finalText = '';
    this.interim = '';
    if (text) {
      this.reviewText = text;
      this.status = 'review';
    } else {
      this.status = 'idle';
      if (!this.error) this.notice = 'No alcancé a escuchar nada. Puedes intentar de nuevo o escribir tu respuesta.';
    }
    this.changed();
  }

  /** Error que impide seguir grabando. Lo ya transcrito no se pierde: pasa a revisión. */
  private fail(kind: VoiceErrorKind): void {
    this.gen++;
    this.clear('limit');
    this.clear('grace');
    const rec = this.rec;
    this.rec = null;
    try { rec?.abort(); } catch { /* ya estaba cerrado */ }
    this.error = MESSAGES[kind];
    this.errorKind = kind;
    const text = this.transcript;
    this.finalText = '';
    this.interim = '';
    if (text) {
      this.reviewText = text;
      this.status = 'review';
    } else {
      this.status = 'error';
    }
    this.changed();
  }

  private clear(which: 'limit' | 'grace'): void {
    const key = which === 'limit' ? 'limitTimer' : 'graceTimer';
    if (this[key] !== null) {
      this.clearTimer(this[key]);
      this[key] = null;
    }
  }

  private changed(): void {
    this.opts.onChange();
  }
}
