import { Routes } from '@angular/router';

export const routes: Routes = [
  {
    path: '',
    loadComponent: () => import('./pages/chat/chat.page').then((m) => m.ChatPage),
    title: 'PathFinder',
    data: { title: 'Tu descubrimiento personal' },
  },
  {
    path: 'admin',
    loadComponent: () => import('./pages/admin/admin.page').then((m) => m.AdminPage),
    title: 'PathFinder · Datos',
    data: { title: 'Panel de datos' },
  },
  { path: '**', redirectTo: '' },
];
