import { Injectable, computed, inject, signal } from '@angular/core';
import { ApiService } from './api.service';
import { BotMessage, LogEntry, Modo, Progress, SendRequest } from '../core/types';

/** v2: entrevista adaptativa de PathFinder (el estado del cuestionario fijo anterior no es compatible). */
const KEY = 'pathfinder.v2';

interface Saved { state: unknown; log: LogEntry[]; progress: Progress | null; senales: string[] | null; lastActive: number; modo?: Modo | null; }

/**
 * Conversación del estudiante. El estado vive SOLO en este navegador (localStorage) y expira
 * tras N minutos sin actividad (Req 9.1, 9.2 y privacidad): el servidor es stateless.
 */
@Injectable({ providedIn: 'root' })
export class SessionService {
  private api = inject(ApiService);

  readonly log = signal<LogEntry[]>([]);
  readonly progress = signal<Progress | null>(null);
  readonly senales = signal<string[] | null>(null);
  /** Mensajes del último turno (para leerlos en voz alta). */
  readonly lastBatch = signal<BotMessage[]>([]);
  readonly busy = signal(false);
  /** Quién respondió el último turno: el agente Gemini («ia») o el modo básico («reglas»). */
  readonly modo = signal<Modo | null>(null);
  readonly error = signal<string | null>(null);
  /** Índice del primer mensaje del turno actual: solo sus botones quedan activos. */
  readonly turnStart = computed(() => {
    const from = this.log().map((e) => e.from);
    const lastBot = from.lastIndexOf('bot');
    return from.slice(0, lastBot + 1).lastIndexOf('user') + 1;
  });

  private state: unknown = null;
  private lastActive = Date.now();
  private timeoutMin = 30;
  private pending: { message: string | null; action: string | null; value: unknown } | null = null;
  private started = false;

  async start(): Promise<void> {
    if (this.started) return;
    this.started = true;
    try {
      const cfg = await this.api.publicConfig();
      this.timeoutMin = Number(cfg.session_timeout_min) || 30;
      if (!cfg.data_ready) {
        this.notice('⚠️ Aún no se cargaron suficientes carreras. Puedes explorar tus intereses, pero las '
          + 'recomendaciones aparecerán cuando el equipo complete los datos.');
      }
    } catch { /* seguimos con valores por defecto */ }
    if (this.restore()) {
      this.notice('👋 ¡Hola de nuevo! Retomamos donde lo dejaste.');
      this.persist();
    } else {
      await this.send({ action: 'init' });
    }
    setInterval(() => this.checkExpiry(), 60000);
  }

  async send(req: SendRequest): Promise<void> {
    if (this.busy()) return;
    const message = req.message ?? null;
    const action = req.action ?? null;
    const value = req.value ?? null;
    const shown = message || req.echo;
    if (shown) this.log.update((l) => [...l, { from: 'user', text: shown }]);
    this.pending = { message, action, value };
    this.busy.set(true);
    this.persist();
    try {
      const r = await this.api.chat({ state: this.state, message, action, value });
      this.state = r.state;
      this.progress.set(r.progress);
      this.senales.set(r.senales ?? null);
      this.lastBatch.set(r.messages);
      // aviso una sola vez al pasar de IA a modo básico (el progreso no se pierde)
      if (r.aviso && this.modo() !== 'reglas') this.notice('⚡ ' + r.aviso);
      this.modo.set(r.modo ?? null);
      this.log.update((l) => [...l, ...r.messages.map((m): LogEntry => ({ from: 'bot', msg: m }))]);
      this.pending = null;
      this.error.set(null);
    } catch (e) {
      console.error(e);
      const timedOut = (e as { name?: string })?.name === 'TimeoutError';
      this.error.set(timedOut ? '⏱️ Tardó demasiado. Tu progreso está guardado. ¿Intentar de nuevo?'
        : '❌ Sin conexión. Tu progreso está guardado; verifica tu conexión y vuelve a intentar.');
    } finally {
      this.busy.set(false);
      this.persist();
    }
  }

  retry(): void {
    const p = this.pending;
    if (!p) { this.error.set(null); return; }
    this.pending = null;
    if (p.message) this.log.update((l) => l.slice(0, -1)); // no duplicar el mensaje del usuario
    void this.send(p);
  }

  dismissError(): void { this.error.set(null); }

  restart(): void {
    this.clear();
    void this.send({ action: 'init' });
  }

  private notice(text: string): void { this.log.update((l) => [...l, { from: 'notice', text }]); }

  private clear(): void {
    try { localStorage.removeItem(KEY); } catch { /* ignore */ }
    this.state = null;
    this.log.set([]);
    this.progress.set(null);
    this.senales.set(null);
    this.modo.set(null);
    this.error.set(null);
  }

  private checkExpiry(): void {
    if (this.state && Date.now() - this.lastActive > this.timeoutMin * 60000) {
      this.clear();
      this.notice('Tu sesión expiró por inactividad y, por tu privacidad, borramos los datos. Empecemos de nuevo.');
      void this.send({ action: 'init' });
    }
  }

  private persist(): void {
    this.lastActive = Date.now();
    const data: Saved = { state: this.state, log: this.log(), progress: this.progress(), senales: this.senales(), lastActive: this.lastActive, modo: this.modo() };
    try { localStorage.setItem(KEY, JSON.stringify(data)); } catch { /* modo privado */ }
  }

  private restore(): boolean {
    try {
      const s = JSON.parse(localStorage.getItem(KEY) || 'null') as Saved | null;
      if (s?.state && Date.now() - s.lastActive < this.timeoutMin * 60000) {
        this.state = s.state;
        this.log.set(s.log);
        this.progress.set(s.progress);
        this.senales.set(s.senales ?? null);
        this.modo.set(s.modo ?? null);
        return true;
      }
      localStorage.removeItem(KEY);
    } catch { /* ignore */ }
    return false;
  }
}
