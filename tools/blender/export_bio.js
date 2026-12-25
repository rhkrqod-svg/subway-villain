// 2막·3막 맵의 도형과 조명을 게임에서 뽑아 build_bio_kits.py가 읽을 JSON으로 저장한다.
// 실행: node export_bio.js <playwright-core 경로> <게임 주소> <출력폴더>
const fs = require('fs'), [, , PW, URL_, OUT] = process.argv, { chromium } = require(PW);
(async () => {
  const br = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu'] }), p = await br.newPage({ viewport: { width: 640, height: 360 } });
  await p.route(/supabase\.co/, r => r.abort()); await p.goto(URL_ + '?bio=1&nobake=1');
  await p.waitForFunction(() => window.__g && __g.PPL.ready && __g.KIT.CarBody, null, { timeout: 90000 }); await p.waitForTimeout(3000);
  for (const z of ['bus', 'bridge', 'lab', 'ruin', 'park', 'tower']) {
    const s = await p.evaluate(async z => {
      const g = __g, T = g.T; g.bioSet(['', 'bus', 'bridge', 'lab', 'ruin', 'park', 'tower'].indexOf(z)); await new Promise(r => setTimeout(r, 1500));
      const L = g.bakeList(z), v = new T.Vector3(), n = new T.Vector3(), nm = new T.Matrix3(), M = new T.Matrix4(), R = x => Math.round(x * 1e4) / 1e4;
      const one = (o, m4, k) => { const q = o.geometry, P = q.attributes.position, ix = q.index, ps = [], id = []; const flip = m4.determinant() < 0; for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(m4); ps.push(R(v.x), R(v.y), R(v.z)) } const N = ix ? ix.count : P.count; for (let i = 0; i < N; i += 3) { const a = ix ? ix.getX(i) : i, b = ix ? ix.getX(i + 1) : i + 1, c = ix ? ix.getX(i + 2) : i + 2; flip ? id.push(a, c, b) : id.push(a, b, c) } const c = o.material.color; return { k, c: c ? [R(c.r), R(c.g), R(c.b)] : [.5, .5, .5], basic: !!o.material.isMeshBasicMaterial, map: !!o.material.map, box: q.type === 'BoxGeometry', p: ps, i: id } };
      const out = [], push = (o, k) => { if (o.isInstancedMesh) { for (let i = 0; i < o.count; i++) { o.getMatrixAt(i, M); out.push(one(o, new T.Matrix4().multiplyMatrices(o.matrixWorld, M), k)) } } else out.push(one(o, o.matrixWorld, k)) };
      for (const k of ['bake', 'floor', 'occ']) for (const o of L[k]) push(o, k);
      const lamp = L.lamp.map(o => { o.getWorldPosition(v); const s = o.getWorldScale(new T.Vector3()).x, c = o.material.color; return { p: [R(v.x), R(v.y), R(v.z)], c: [R(c.r), R(c.g), R(c.b)], s: R(s), o: R(o.material.opacity) } });
      return JSON.stringify({ zone: z, meshes: out, lamps: lamp });
    }, z);
    fs.writeFileSync(OUT + '/bio-' + z + '.json', s); const d = JSON.parse(s); console.log(z, 'MB', (s.length / 1e6).toFixed(1), '도형', d.meshes.length, '삼각형', d.meshes.reduce((a, m) => a + m.i.length / 3, 0), '조명', d.lamps.length);
  }
  await br.close();
})();
