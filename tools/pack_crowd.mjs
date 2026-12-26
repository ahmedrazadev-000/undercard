// Merges spectators into public/models/crowd.glb. usage: node pack_crowd.mjs <crowdDir>
import { NodeIO, Document } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { mergeDocuments, prune, dedup, quantize, weld } from '@gltf-transform/functions'; import sharp from 'sharp'; import fs from 'node:fs'; import { execFileSync } from 'node:child_process';
const D = process.argv[2], io = new NodeIO().registerExtensions(ALL_EXTENSIONS), out = new Document(); out.createBuffer();
for (let i = 0; i < 8; i++) {
  const d = await io.read(`${D}/${i}.glb`), tx = fs.readFileSync(`${D}/${i}.txt`, 'utf8').trim().split(' ');
  for (const m of d.getRoot().listMaterials()) { const part = m.getName().includes('head') ? 'head' : m.getName().includes('opacity') ? 'opacity' : 'body', f = tx.find(t => t.includes(`_${part}`)); const png = `/tmp/crowd_${i}_${part}.png`; execFileSync('python3', ['-c', `from PIL import Image;Image.open("${f}").convert("${part === 'opacity' ? 'RGBA' : 'RGB'}").resize((256,256),1).save("${png}")`]);
    m.setBaseColorTexture(d.createTexture(`${i}${part}`).setMimeType('image/webp').setImage(await sharp(png).webp({ quality: 78 }).toBuffer())).setBaseColorFactor([1, 1, 1, 1]).setMetallicFactor(0).setRoughnessFactor(.85); if (part === 'opacity') m.setAlphaMode('MASK').setAlphaCutoff(.4).setDoubleSided(true); }
  d.getRoot().listMeshes().forEach(m => m.setName(`crowd${i}`)); d.getRoot().listNodes().forEach(n => n.setName(`crowd${i}`)); mergeDocuments(out, d);
}
const r = out.getRoot(), sc = r.listScenes()[0]; for (const s of r.listScenes().slice(1)) { s.listChildren().forEach(c => sc.addChild(c)); s.dispose(); } const b = r.listBuffers()[0]; r.listAccessors().forEach(a => a.setBuffer(b)); r.listBuffers().slice(1).forEach(x => x.dispose());
await out.transform(dedup(), prune(), quantize({ quantizePosition: 14 })); await io.write('public/models/crowd.glb', out); console.log('crowd', (fs.statSync('public/models/crowd.glb').size / 1e3) | 0, 'KB');
