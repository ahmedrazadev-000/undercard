import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
// Relative base so the same build runs on GitHub Pages, any subfolder, or a local file server.
export default defineConfig({ base: './', plugins: [react()], build: { target: 'es2022', chunkSizeWarningLimit: 4000 } });
