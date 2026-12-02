// Pruebas de la grabación por voz (sin navegador): `node --test frontend/tests/`.
import assert from 'node:assert/strict';
import { beforeEach, describe, test } from 'node:test';
import { VoiceSession, type RecognitionLike } from '../src/app/services/voice-session.ts';

/** Reconocedor falso: imita los eventos de la Web Speech API. */
class FakeRec implements RecognitionLike {
  lang = ''; interimResults = false; continuous = false; maxAlternatives = 1;
  onresult: ((e: any) => void) | null = null;
  onerror: ((e: any) => void) | null = null;
  onend: (() => void) | null = null;
  started = 0; stopped = 0; aborted = 0;
  start() { this.started++; }
  stop() { this.stopped++; }
  abort() { this.aborted++; }
  say(text: string, isFinal = true) {
    const r: any = [{ transcript: text }];
    r.isFinal = isFinal;
    this.onresult?.({ resultIndex: 0, results: [r] });
  }
  end() { this.onend?.(); }
  fail(error: string) { this.onerror?.({ error }); this.onend?.(); }
}

let recs: FakeRec[];
let clock: number;
let timers: { fn: () => void; at: number; id: number }[];
let changes: number;

function session(extra: Partial<ConstructorParameters<typeof VoiceSession>[0]> = {}) {
  return new VoiceSession({
    create: () => { const r = new FakeRec(); recs.push(r); return r; },
    onChange: () => { changes++; },
    now: () => clock,
    setTimer: (fn, ms) => { const id = timers.length + 1; timers.push({ fn, at: clock + ms, id }); return id; },
    clearTimer: (id) => { timers = timers.filter((t) => t.id !== id); },
    ...extra,
  });
}

/** Avanza el reloj falso y dispara los temporizadores vencidos. */
function advance(ms: number) {
  clock += ms;
  for (const t of timers.filter((x) => x.at <= clock)) {
    timers = timers.filter((x) => x !== t);
    t.fn();
  }
}

const last = () => recs[recs.length - 1];

beforeEach(() => { recs = []; clock = 0; timers = []; changes = 0; });

describe('una pausa no termina ni envía la respuesta', () => {
  test('pide reconocimiento continuo', () => {
    const v = session();
    v.start();
    assert.equal(last().continuous, true);
    assert.equal(v.status, 'listening');
  });

  test('si el navegador corta por silencio, sigue grabando sin perder lo dicho', () => {
    const v = session();
    v.start();
    last().say('me gusta dibujar');
    advance(8000);
    last().fail('no-speech'); // pausa larga: el navegador cierra por su cuenta
    assert.equal(v.status, 'listening');
    assert.equal(recs.length, 2, 'se reinicia el reconocimiento');
    assert.equal(v.reviewText, '');
    advance(3000);
    last().say('y crear personajes');
    assert.equal(v.transcript, 'me gusta dibujar y crear personajes');
  });

  test('lo provisional de la frase cortada no se pierde al reiniciar', () => {
    const v = session();
    v.start();
    last().say('cuando organicé', false);
    advance(5000);
    last().end();
    assert.equal(v.status, 'listening');
    assert.equal(v.transcript, 'cuando organicé');
  });
});

describe('la persona termina cuando quiere y se procesa una sola vez', () => {
  test('«Terminé» deja el texto en revisión; take() lo entrega una vez', () => {
    const v = session();
    v.start();
    last().say('quiero ayudar a la gente');
    v.finish();
    assert.equal(v.status, 'processing');
    assert.equal(last().stopped, 1);
    last().end();
    assert.equal(v.status, 'review');
    assert.equal(v.take(), 'quiero ayudar a la gente');
    assert.equal(v.take(), null, 'no se puede tomar dos veces');
    assert.equal(v.status, 'idle');
  });

  test('pulsar «Terminé» varias veces no duplica nada', () => {
    const v = session();
    v.start();
    last().say('hola');
    v.finish(); v.finish(); v.finish();
    assert.equal(last().stopped, 1);
    last().end();
    last().end(); // evento repetido del navegador
    assert.equal(v.take(), 'hola');
    assert.equal(v.take(), null);
  });

  test('si el navegador no avisa el cierre, igual pasa a revisión', () => {
    const v = session();
    v.start();
    last().say('algo');
    v.finish();
    advance(3000);
    assert.equal(v.status, 'review');
  });

  test('los resultados que llegan justo al terminar se incluyen', () => {
    const v = session();
    v.start();
    last().say('primera parte');
    v.finish();
    last().say('segunda parte');
    last().end();
    assert.equal(v.take(), 'primera parte segunda parte');
  });

  test('terminar sin haber dicho nada avisa y vuelve a «listo»', () => {
    const v = session();
    v.start();
    v.finish();
    last().end();
    assert.equal(v.status, 'idle');
    assert.match(v.notice ?? '', /No alcancé a escuchar/);
  });
});

describe('estados recuperables', () => {
  test('cancelar descarta la grabación y permite volver a grabar', () => {
    const v = session();
    v.start();
    const first = last();
    first.say('no era esto');
    v.cancel();
    assert.equal(v.status, 'idle');
    assert.equal(first.aborted, 1);
    first.say('evento tardío'); // eventos de la grabación cancelada se ignoran
    first.end();
    assert.equal(v.transcript, '');
    assert.equal(v.start(), true);
    last().say('ahora sí');
    v.finish();
    last().end();
    assert.equal(v.take(), 'ahora sí');
  });

  test('permiso denegado: error claro y se puede reintentar', () => {
    const v = session();
    v.start();
    last().fail('not-allowed');
    assert.equal(v.status, 'error');
    assert.equal(v.errorKind, 'permission');
    assert.match(v.error ?? '', /permiso/);
    assert.equal(recs.length, 1, 'no insiste en bucle');
    assert.equal(v.start(), true);
    assert.equal(v.status, 'listening');
    assert.equal(v.error, null);
  });

  test('micrófono desconectado a mitad: lo ya dicho pasa a revisión', () => {
    const v = session();
    v.start();
    last().say('me gusta la música');
    last().fail('audio-capture');
    assert.equal(v.status, 'review');
    assert.equal(v.errorKind, 'device');
    assert.equal(v.take(), 'me gusta la música');
  });

  test('fallo de transcripción repetido se detiene con error (no bucle infinito)', () => {
    const v = session();
    v.start();
    for (let i = 0; i < 10 && v.status === 'listening'; i++) {
      advance(100);
      last().end();
    }
    assert.equal(v.status, 'error');
    assert.equal(v.errorKind, 'transcription');
  });

  test('error de red', () => {
    const v = session();
    v.start();
    last().fail('network');
    assert.equal(v.status, 'error');
    assert.equal(v.errorKind, 'network');
    v.dismiss();
    assert.equal(v.status, 'idle');
  });
});

describe('límites técnicos visibles (no por silencio)', () => {
  test('al llegar al límite de tiempo pasa a revisión con aviso', () => {
    const v = session({ maxMs: 60_000 });
    v.start();
    last().say('una historia larga');
    advance(59_000);
    assert.equal(v.status, 'listening');
    advance(1_000);
    assert.equal(v.status, 'processing');
    last().end();
    assert.equal(v.status, 'review');
    assert.match(v.notice ?? '', /límite de 1 minuto por/);
  });

  test('al llegar al máximo de caracteres pasa a revisión con aviso', () => {
    const v = session({ maxChars: 20 });
    v.start();
    last().say('esta respuesta es bastante larga');
    assert.equal(v.status, 'processing');
    last().end();
    assert.equal(v.status, 'review');
    assert.match(v.notice ?? '', /máximo de 20 caracteres/);
  });

  test('avisa a la vista cada cambio de estado', () => {
    const v = session();
    v.start();
    assert.ok(changes > 0);
  });
});
