import { Component, input, model } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { FieldDef } from '../../core/types';

/** Un campo del formulario generado desde el esquema del backend (schema.py). Resalta «Por completar». */
@Component({
  selector: 'cr-field',
  imports: [FormsModule],
  template: `
    @let f = field();
    <div class="mb-3 rounded-lg" [class]="missing() ? 'bg-media-bg/60 p-2 ring-1 ring-media-bar dark:bg-amber-950/40' : ''">
      <label [for]="'f_' + f.key" class="block text-sm font-semibold">
        {{ f.label }} @if (f.required) { <span class="text-baja">*</span> }
        @if (missing()) { <span class="badge badge-media ml-1">Por completar</span> }
      </label>
      @switch (f.type) {
        @case ('choice') {
          <select [id]="'f_' + f.key" class="field-input mt-1" [(ngModel)]="value" [ngModelOptions]="{ standalone: true }">
            <option value="">— Por completar —</option>
            @for (o of f.options ?? []; track o) { <option [value]="o">{{ o }}</option> }
          </select>
        }
        @case ('list') {
          <textarea [id]="'f_' + f.key" rows="3" class="field-input mt-1" placeholder="Uno por línea" [(ngModel)]="value" [ngModelOptions]="{ standalone: true }"></textarea>
        }
        @case ('longtext') {
          <textarea [id]="'f_' + f.key" rows="3" class="field-input mt-1" [(ngModel)]="value" [ngModelOptions]="{ standalone: true }"></textarea>
        }
        @case ('secret') {
          <input [id]="'f_' + f.key" type="password" autocomplete="off" class="field-input mt-1" placeholder="Pega aquí la clave" [(ngModel)]="value" [ngModelOptions]="{ standalone: true }" />
        }
        @default {
          <input [id]="'f_' + f.key" [type]="f.type === 'number' ? 'number' : 'text'" step="any" class="field-input mt-1"
                 placeholder="Por completar" [(ngModel)]="value" [ngModelOptions]="{ standalone: true }" />
        }
      }
      @if (f.help) { <p class="mt-0.5 text-xs muted">{{ f.help }}</p> }
    </div>
  `,
})
export class FieldComponent {
  readonly field = input.required<FieldDef>();
  readonly missing = input(false);
  readonly value = model<string>('');
}
