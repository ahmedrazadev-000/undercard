import { defineConfig } from 'vite';
import { fileURLToPath } from 'node:url';
import { readdirSync, readFileSync, statSync } from 'node:fs'; import { createHash } from 'node:crypto';
import react from '@vitejs/plugin-react';
// Every .glb that is really in public/models, so the game never asks for one that is not there.
const models = (readdirSync(new URL('./public/models', import.meta.url), { recursive: true }) as string[]).filter(f => f.endsWith('.glb')).map(f => 'models/' + f.replaceAll('\\', '/'));
// A short fingerprint of every file in public/, only for the published build (see src/assets/url.ts).
const stamps = () => { const root = fileURLToPath(new URL('./public/', import.meta.url)), o: Record<string, string> = {}; for (const f of readdirSync(root, { recursive: true }) as string[]) if (statSync(root + f).isFile()) o[f.replaceAll('\\', '/')] = createHash('md5').update(readFileSync(root + f)).digest('hex').slice(0, 7); return o; };
// Relative base so the same build runs on GitHub Pages, any subfolder, or a local file server.
export default defineConfig(({ command }) => ({ base: './', define: { __MODELS__: JSON.stringify(models), __STAMPS__: JSON.stringify(command === 'build' ? stamps() : {}) }, resolve: { alias: { postprocessing: fileURLToPath(new URL('./src/render/postprocessing-stub.ts', import.meta.url)) } }, optimizeDeps: { exclude: ['n8ao'] }, plugins: [react()], build: { target: 'es2022', chunkSizeWarningLimit: 4000 } }));
