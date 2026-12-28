import { defineConfig } from 'vite';
import { fileURLToPath } from 'node:url';
import { readdirSync } from 'node:fs';
import react from '@vitejs/plugin-react';
// Every .glb that is really in public/models, so the game never asks for one that is not there.
const models = (readdirSync(new URL('./public/models', import.meta.url), { recursive: true }) as string[]).filter(f => f.endsWith('.glb')).map(f => 'models/' + f.replaceAll('\\', '/'));
// Relative base so the same build runs on GitHub Pages, any subfolder, or a local file server.
export default defineConfig({ base: './', define: { __MODELS__: JSON.stringify(models) }, resolve: { alias: { postprocessing: fileURLToPath(new URL('./src/render/postprocessing-stub.ts', import.meta.url)) } }, optimizeDeps: { exclude: ['n8ao'] }, plugins: [react()], build: { target: 'es2022', chunkSizeWarningLimit: 4000 } });
