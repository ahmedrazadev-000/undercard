// Replaces .glb files in a build with base64 JSON for hosts that refuse .glb. usage: node models_json.mjs <dir>
import fs from 'node:fs'; const d = process.argv[2] + '/models/';
for (const f of fs.readdirSync(d, { recursive: true })) if (f.endsWith('.glb')) { fs.writeFileSync(d + f + '.json', JSON.stringify({ data: fs.readFileSync(d + f).toString('base64') })); fs.unlinkSync(d + f); }
