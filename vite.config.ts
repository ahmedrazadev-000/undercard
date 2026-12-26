import { defineConfig } from 'vite';
import { fileURLToPath } from 'node:url';
import react from '@vitejs/plugin-react';
// Relative base so the same build runs on GitHub Pages, any subfolder, or a local file server.
export default defineConfig({ base: './', resolve: { alias: { postprocessing: fileURLToPath(new URL('./src/render/postprocessing-stub.ts', import.meta.url)) } }, optimizeDeps: { exclude: ['n8ao'] }, plugins: [react()], build: { target: 'es2022', chunkSizeWarningLimit: 4000 } });
