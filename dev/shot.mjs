// node dev/shot.mjs out.png '<js expression run in page>' [url]
import { chromium } from 'playwright-core';
const [out, js, url = 'http://localhost:5173/dev/viewer.html'] = process.argv.slice(2);
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'] });
const p = await b.newPage({ viewport: { width: 1280, height: 720 } }); p.on('console', m => /error|warn/.test(m.type()) && console.log(m.type(), m.text().slice(0, 300))); p.on('pageerror', e => console.log('PAGEERR', e.message));
await p.goto(url); await p.waitForFunction('window.ready', null, { timeout: 90000 }); await p.evaluate(js);
const d = await p.evaluate(() => document.querySelector('canvas').toDataURL('image/png')); (await import('node:fs')).writeFileSync(out, Buffer.from(d.split(',')[1], 'base64')); await b.close();
