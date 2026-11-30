import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { AdminStatus, Kind, Schema } from '../../core/types';
import { ApiService, errorText } from '../../services/api.service';
import { AdminConfigComponent } from './admin-config.component';
import { AdminRecordsComponent } from './admin-records.component';
import { AdminStatusComponent } from './admin-status.component';

type Tab = 'estado' | Kind | 'config';

/** Panel de datos (/admin, Req 11): completar desde la web todo lo que el CSV no trae. */
@Component({
  selector: 'cr-admin-page',
  imports: [FormsModule, AdminStatusComponent, AdminRecordsComponent, AdminConfigComponent],
  template: `
    <div class="mx-auto max-w-6xl p-4 lg:p-8">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <p class="text-sm muted">Carga los CSV y completa lo que falte. Los cambios se guardan en el servidor.</p>
        <label class="flex items-center gap-2 text-sm">
          <span class="muted">Token admin (si está configurado)</span>
          <input type="password" class="field-input w-44" placeholder="ADMIN_TOKEN" [ngModel]="api.adminToken()"
                 (change)="setToken($event)" />
        </label>
      </div>

      <nav class="mb-4 mt-3 flex flex-wrap gap-1 border-b border-gray-200 dark:border-gray-700" role="tablist">
        @for (t of tabs; track t.id) {
          <button type="button" role="tab" [attr.aria-selected]="tab() === t.id" (click)="show(t.id)"
                  class="min-h-11 border-b-[3px] px-4 text-sm font-semibold"
                  [class]="tab() === t.id ? 'border-brand-600 text-brand-700 dark:border-brand-400 dark:text-brand-300' : 'border-transparent muted'">
            {{ t.label }}
          </button>
        }
      </nav>

      <section class="card" role="tabpanel">
        @if (error(); as e) {
          <p class="whitespace-pre-wrap rounded-lg bg-baja-bg p-3 text-sm text-baja">{{ e }}</p>
        } @else if (schema(); as sc) {
          @switch (tab()) {
            @case ('estado') { @if (status(); as st) { <cr-admin-status [status]="st" [schema]="sc" (refresh)="loadStatus()" /> } }
            @case ('carreras') { <cr-admin-records kind="carreras" [fields]="sc.carreras" /> }
            @case ('perfiles') { <cr-admin-records kind="perfiles" [fields]="sc.perfiles" /> }
            @case ('config') { <cr-admin-config [fields]="sc.config" [status]="status()" (refresh)="loadStatus()" /> }
          }
        } @else {
          <p class="text-sm muted">Cargando…</p>
        }
      </section>
    </div>
  `,
})
export class AdminPage {
  protected readonly api = inject(ApiService);
  protected readonly tabs: { id: Tab; label: string }[] = [
    { id: 'estado', label: 'Estado' }, { id: 'carreras', label: 'Carreras' },
    { id: 'perfiles', label: 'Perfiles' }, { id: 'config', label: 'Configuración' },
  ];
  protected readonly tab = signal<Tab>('estado');
  protected readonly schema = signal<Schema | null>(null);
  protected readonly status = signal<AdminStatus | null>(null);
  protected readonly error = signal<string | null>(null);

  constructor() { void this.init(); }

  private async init(): Promise<void> {
    this.error.set(null);
    try {
      this.schema.set(await this.api.schema());
      await this.loadStatus();
    } catch (e) {
      this.schema.set(null);
      this.error.set(errorText(e));
    }
  }

  async loadStatus(): Promise<void> {
    try { this.status.set(await this.api.status()); }
    catch (e) { this.error.set(errorText(e)); }
  }

  show(t: Tab): void {
    this.tab.set(t);
    if (t === 'estado' || t === 'config') void this.loadStatus();
  }

  setToken(ev: Event): void {
    this.api.setAdminToken((ev.target as HTMLInputElement).value);
    void this.init();
  }
}
