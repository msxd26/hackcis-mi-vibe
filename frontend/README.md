# frontend · Camino Real (Angular)

Parte del monorepo **mi-vibe**: los comandos, el guion de la demo y la documentación están en el
[README de la raíz](../README.md).

- Angular 22 (standalone + signals), Tailwind CSS 4, `marked`, PWA con service worker, modo oscuro.
- `npm start` aquí levanta solo el frontend en http://localhost:4300 y redirige `/api` al backend
  (http://localhost:5000, ver `proxy.conf.json`). Desde la raíz, `npm run dev` levanta los dos.

```
src/app/
  app.component.ts     layout con barra lateral y modo oscuro
  core/                tipos de la API y utilidades de formato
  services/            api (HTTP), session (conversación en localStorage), theme
  components/          señales en vivo, pasos, tarjetas con evidencia, detalles, comparación,
                       roadmap, modo sobremesa, guía familiar, markdown
  pages/chat/          chat del estudiante
  pages/admin/         panel de datos (estado, registros, configuración, Gemini)
```
