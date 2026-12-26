// Attaches painted textures, prunes, quantises and writes public/models/<id>.glb. usage: node pack_fighters.mjs <workDir> [fighter ...]
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { prune, dedup, quantize, resample, sparse } from '@gltf-transform/functions'; import sharp from 'sharp'; import fs from 'node:fs';
const W = process.argv[2], io = new NodeIO().registerExtensions(ALL_EXTENSIONS); fs.mkdirSync('public/models', { recursive: true });
const ids = process.argv.slice(3); for (const id of ids.length ? ids : ['zaryab', 'aya', 'dorian', 'seoyeon']) {
  const doc = await io.read(`${W}/${id}_anim.glb`), root = doc.getRoot();
  const tex = async (n, q) => doc.createTexture(n).setMimeType('image/webp').setImage(await sharp(`${W}/tex/${n}.png`).webp({ quality: q }).toBuffer());
  for (const m of root.listMaterials()) {
    const part = m.getName().includes('head') ? 'head' : m.getName().includes('opacity') ? 'hair' : 'body'; m.setName(part);
    m.setBaseColorTexture(await tex(`${id}_${part}`, 88)).setMetallicFactor(0).setRoughnessFactor(part === 'hair' ? .5 : 1).setBaseColorFactor([1, 1, 1, 1]);
    if (part !== 'hair') { const o = await tex(`${id}_${part}_orm`, 80); m.setMetallicRoughnessTexture(o).setNormalTexture(await tex(`${id}_${part}_n`, 90)); m.setMetallicFactor(1); }
    else m.setAlphaMode('MASK').setAlphaCutoff(.35).setDoubleSided(true);
  }
  for (const me of root.listMeshes()) for (const p of me.listPrimitives()) for (const s of p.listSemantics()) if (s.startsWith('COLOR')) p.setAttribute(s, null);
  await doc.transform(resample(), dedup(), prune({ keepLeaves: true }), sparse({ ratio: .5 }), quantize({ pattern: /^(NORMAL|TEXCOORD_\d|JOINTS_\d|WEIGHTS_\d)$/, patternTargets: /^$/ }));
  await io.write(`public/models/${id}.glb`, doc); console.log(id, (fs.statSync(`public/models/${id}.glb`).size / 1e6).toFixed(2), 'MB', root.listAnimations().length, 'clips');
}
