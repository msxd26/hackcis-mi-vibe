import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { firstValueFrom, timeout } from 'rxjs';
import {
  AdminStatus, ChatResponse, Kind, LlmModels, LlmTest, PublicConfig, Row, Schema, UploadCheck,
} from '../core/types';

const TOKEN_KEY = 'cr.adminToken';
export const REQUEST_TIMEOUT_MS = 20000;

/** Acceso al backend Flask. En desarrollo, /api se redirige a localhost:5000 (proxy.conf.json). */
@Injectable({ providedIn: 'root' })
export class ApiService {
  private http = inject(HttpClient);

  /** Token del panel (solo si el servidor define ADMIN_TOKEN). Se guarda en sessionStorage. */
  readonly adminToken = signal(this.readToken());

  setAdminToken(t: string): void {
    this.adminToken.set(t);
    try { sessionStorage.setItem(TOKEN_KEY, t); } catch { /* ignore */ }
  }

  // ------------------------------------------------------------ estudiante
  publicConfig(): Promise<PublicConfig> {
    return firstValueFrom(this.http.get<PublicConfig>('/api/public-config'));
  }

  chat(body: { state: unknown; message: string | null; action: string | null; value: unknown }): Promise<ChatResponse> {
    return firstValueFrom(this.http.post<ChatResponse>('/api/chat', body).pipe(timeout(REQUEST_TIMEOUT_MS)));
  }

  // ------------------------------------------------------------ admin
  private get h(): { headers: HttpHeaders } {
    return { headers: new HttpHeaders({ 'X-Admin-Token': this.adminToken() }) };
  }
  schema() { return firstValueFrom(this.http.get<Schema>('/api/admin/schema', this.h)); }
  status() { return firstValueFrom(this.http.get<AdminStatus>('/api/admin/status', this.h)); }
  list(kind: Kind) { return firstValueFrom(this.http.get<Row[]>(`/api/admin/${kind}`, this.h)); }
  save(kind: Kind, id: string, data: Record<string, unknown>) {
    return firstValueFrom(this.http.put<Row>(`/api/admin/${kind}/${encodeURIComponent(id || '_')}`, data, this.h));
  }
  remove(kind: Kind, id: string) {
    return firstValueFrom(this.http.delete(`/api/admin/${kind}/${encodeURIComponent(id)}`, this.h));
  }
  upload(kind: Kind, file: File, opts: { dryRun?: boolean; mode?: 'replace' | 'merge' }) {
    const fd = new FormData();
    fd.append('file', file);
    const q = opts.dryRun ? 'dry_run=1' : `mode=${opts.mode ?? 'replace'}`;
    return firstValueFrom(this.http.post<UploadCheck & { guardadas?: number }>(`/api/admin/${kind}/upload?${q}`, fd, this.h));
  }
  exportCsv(kind: Kind) {
    return firstValueFrom(this.http.get(`/api/admin/${kind}/export`, { ...this.h, responseType: 'blob' }));
  }
  getConfig() { return firstValueFrom(this.http.get<Record<string, unknown>>('/api/admin/config', this.h)); }
  putConfig(data: Record<string, unknown>) {
    return firstValueFrom(this.http.put<Record<string, unknown>>('/api/admin/config', data, this.h));
  }
  llmTest() { return firstValueFrom(this.http.post<LlmTest>('/api/admin/llm-test', {}, this.h)); }
  llmModels() { return firstValueFrom(this.http.get<LlmModels>('/api/admin/llm-models', this.h)); }

  private readToken(): string {
    try { return sessionStorage.getItem(TOKEN_KEY) ?? ''; } catch { return ''; }
  }
}

/** Mensaje legible de un error HTTP del backend ({error, errores}). */
export function errorText(e: unknown): string {
  const err = e as { error?: { error?: string; errores?: string[] }; message?: string; name?: string; status?: number };
  if (err?.name === 'TimeoutError') return 'Tardó demasiado en responder.';
  if (err?.status === 0) return 'Sin conexión con el servidor de Camino Real (¿está corriendo en el puerto 5000?).';
  if (err?.status === 401) return 'No autorizado: escribe el token de administración arriba.';
  if (err?.error?.errores?.length) return err.error.errores.join('\n');
  return err?.error?.error || err?.message || 'Error desconocido';
}
