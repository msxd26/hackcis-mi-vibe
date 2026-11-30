import { Routes } from '@angular/router';

export const routes: Routes = [
  {
    path: '',
    loadComponent: () => import('./pages/chat/chat.page').then((m) => m.ChatPage),
    title: 'Camino Real',
    data: { title: 'Tu orientador vocacional' },
  },
  {
    path: 'admin',
    loadComponent: () => import('./pages/admin/admin.page').then((m) => m.AdminPage),
    title: 'Camino Real · Datos',
    data: { title: 'Panel de datos' },
  },
  { path: '**', redirectTo: '' },
];
