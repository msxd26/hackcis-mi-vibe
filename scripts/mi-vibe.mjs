#!/usr/bin/env node
/**
 * Comandos del monorepo mi-vibe (Windows, macOS y Linux):
 *   setup  crea backend/.venv, instala requirements y las dependencias de frontend/
 *   dev    backend (http://localhost:5000) + Angular con recarga (http://localhost:4300)
 *   start  solo el backend, sirviendo el build de Angular (ejecuta antes `npm run build`)
 *   test   pruebas del backend (pytest) y de la grabación por voz (node --test)
 */
import { spawn, spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const WIN = process.platform === 'win32';
const VENV = join(ROOT, 'backend', '.venv');
const VENV_PY = join(VENV, WIN ? 'Scripts/python.exe' : 'bin/python');
const SYSTEM_PY = WIN ? 'python' : 'python3';

function python() {
  if (existsSync(VENV_PY)) return VENV_PY;
  console.warn('⚠️  No existe backend/.venv: ejecuta `npm run setup`. Usando el Python del sistema.');
  return SYSTEM_PY;
}

/** npm sin shell: con el mismo Node y el npm-cli.js que ejecutó `npm run` (evita DEP0190 en Windows). */
function npm(args) {
  const cli = process.env.npm_execpath;
  return cli ? [process.execPath, [cli, ...args]] : [WIN ? 'npm.cmd' : 'npm', args];
}

function run(cmd, args, opts = {}) {
  const r = spawnSync(cmd, args, { cwd: ROOT, stdio: 'inherit', ...opts });
  if (r.status !== 0) process.exit(r.status ?? 1);
}

/** Lanza un proceso con sus líneas prefijadas ([api] / [web]) y lo cierra junto con los demás. */
function launch(tag, color, cmd, args) {
  const child = spawn(cmd, args, { cwd: ROOT, env: process.env });
  const prefix = `\x1b[${color}m[${tag}]\x1b[0m `;
  const pipe = (stream, out) => {
    let buf = '';
    stream.on('data', (d) => {
      buf += d;
      const lines = buf.split(/\r?\n/);
      buf = lines.pop();
      for (const l of lines) out.write(prefix + l + '\n');
    });
  };
  pipe(child.stdout, process.stdout);
  pipe(child.stderr, process.stderr);
  child.on('exit', (code) => {
    console.log(`${prefix}terminó (código ${code}). Cerrando todo.`);
    shutdown(code ?? 0);
  });
  return child;
}

const children = [];
function shutdown(code) {
  for (const c of children) {
    if (c.exitCode === null) {
      if (WIN) spawnSync('taskkill', ['/pid', String(c.pid), '/T', '/F'], { stdio: 'ignore' });
      else c.kill('SIGTERM');
    }
  }
  process.exit(code);
}
process.on('SIGINT', () => shutdown(0));
process.on('SIGTERM', () => shutdown(0));

const cmd = process.argv[2];
switch (cmd) {
  case 'setup':
    if (!existsSync(VENV_PY)) run(SYSTEM_PY, ['-m', 'venv', VENV]);
    run(VENV_PY, ['-m', 'pip', 'install', '-q', '-r', join('backend', 'requirements.txt')]);
    run(...npm(['--prefix', 'frontend', existsSync(join(ROOT, 'frontend', 'package-lock.json')) ? 'ci' : 'install', '--no-audit', '--no-fund']));
    console.log('\n✔ Listo. Ejecuta `npm run dev` y abre http://localhost:4300');
    break;
  case 'dev':
    children.push(launch('api', '35', python(), [join('backend', 'app.py')]));
    children.push(launch('web', '36', ...npm(['--prefix', 'frontend', 'start'])));
    console.log('PathFinder en desarrollo → http://localhost:4300  (admin: /admin) · Ctrl+C para salir');
    break;
  case 'start':
    if (!existsSync(join(ROOT, 'frontend', 'dist', 'camino-real', 'browser', 'index.html'))) {
      console.warn('⚠️  Falta el build del frontend: ejecuta `npm run build` primero.');
    }
    children.push(launch('api', '35', python(), [join('backend', 'app.py')]));
    console.log('PathFinder → http://localhost:5000  (admin: /admin) · Ctrl+C para salir');
    break;
  case 'test':
    run(python(), ['-m', 'pytest', join('backend', 'tests'), '-q', ...process.argv.slice(3)]);
    run(process.execPath, ['--test', join('frontend', 'tests')]);
    break;
  default:
    console.log('Uso: npm run setup | dev | build | start | test');
    process.exit(cmd ? 1 : 0);
}
