import { Component, inject, signal } from '@angular/core';
import { NgTemplateOutlet } from '@angular/common';
import { ActivatedRoute, NavigationEnd, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { filter } from 'rxjs';
import { ThemeService } from './services/theme.service';

/** Layout con barra lateral (patrón de Prompto): navegación, modo oscuro y título de la página. */
@Component({
  selector: 'cr-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, NgTemplateOutlet],
  template: `
    <!-- barra lateral móvil -->
    @if (sidebarOpen()) {
      <div class="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Menú">
        <div class="absolute inset-0 bg-gray-900/70" (click)="sidebarOpen.set(false)"></div>
        <div class="relative flex h-full w-72 max-w-[80%] flex-col bg-white dark:bg-gray-900">
          <ng-container *ngTemplateOutlet="nav" />
        </div>
      </div>
    }

    <!-- barra lateral escritorio -->
    <aside class="hidden lg:fixed lg:inset-y-0 lg:flex lg:w-64 lg:flex-col border-r border-gray-200 bg-white dark:border-gray-800 dark:bg-gray-900">
      <ng-container *ngTemplateOutlet="nav" />
    </aside>

    <ng-template #nav>
      <div class="flex h-16 items-center gap-2 px-6">
        <img src="favicon.svg" alt="" class="h-8 w-8" />
        <span class="text-xl font-extrabold text-brand-700 dark:text-brand-300">Camino Real</span>
      </div>
      <nav class="flex flex-1 flex-col px-4 pb-4" aria-label="Principal">
        <ul class="space-y-1">
          @for (l of links; track l.path) {
            <li>
              <a [routerLink]="l.path" routerLinkActive="bg-brand-50 text-brand-700 dark:bg-gray-800 dark:text-brand-300"
                 [routerLinkActiveOptions]="{ exact: true }" (click)="sidebarOpen.set(false)"
                 class="flex min-h-11 items-center gap-3 rounded-lg px-3 text-sm font-semibold text-gray-700 hover:bg-gray-50 dark:text-gray-200 dark:hover:bg-gray-800">
                <span aria-hidden="true" class="text-lg">{{ l.icon }}</span>{{ l.label }}
              </a>
            </li>
          }
        </ul>
        <div class="mt-auto space-y-1">
          <button type="button" (click)="theme.toggle()"
                  class="flex min-h-11 w-full items-center gap-3 rounded-lg px-3 text-sm font-semibold text-gray-700 hover:bg-gray-50 dark:text-gray-200 dark:hover:bg-gray-800"
                  [attr.aria-pressed]="theme.dark()">
            <span aria-hidden="true" class="text-lg">{{ theme.dark() ? '☀️' : '🌙' }}</span>
            {{ theme.dark() ? 'Modo claro' : 'Modo oscuro' }}
          </button>
          <p class="px-3 pt-2 text-xs muted">Guía informativa: no reemplaza la orientación profesional.</p>
        </div>
      </nav>
    </ng-template>

    <div class="lg:pl-64">
      <header class="sticky top-0 z-40 flex h-14 items-center gap-3 border-b border-gray-200 bg-white/95 px-4 backdrop-blur dark:border-gray-800 dark:bg-gray-900/95 lg:px-8">
        <button type="button" class="-ml-2 min-h-11 min-w-11 rounded-lg text-gray-700 lg:hidden dark:text-gray-200"
                (click)="sidebarOpen.set(true)" aria-label="Abrir menú">☰</button>
        <h1 class="text-base font-semibold">{{ title() }}</h1>
      </header>
      <main>
        <router-outlet />
      </main>
    </div>
  `,
})
export class AppComponent {
  readonly theme = inject(ThemeService);
  readonly sidebarOpen = signal(false);
  readonly title = signal('');
  readonly links = [
    { path: '/', label: 'Orientador', icon: '🧭' },
    { path: '/admin', label: 'Panel de datos', icon: '🗂️' },
  ];

  constructor() {
    const router = inject(Router);
    const route = inject(ActivatedRoute);
    router.events.pipe(filter((e) => e instanceof NavigationEnd)).subscribe(() => {
      let r = route;
      while (r.firstChild) r = r.firstChild;
      this.title.set(r.snapshot.data['title'] ?? '');
    });
  }
}
