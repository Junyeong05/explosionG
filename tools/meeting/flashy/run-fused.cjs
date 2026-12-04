const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [lv = '1', out = 'fused-1.json'] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 400, height: 600 }, deviceScaleFactor: 1 });
  await p.goto('file://' + path.resolve(__dirname, 'h.html'));
  await p.evaluate(() => H.init());
  const list = (await p.evaluate(() => H.list())).filter((w) => w.cat !== 'hand');
  let s = 7; const rnd = () => ((s = (s * 1103515245 + 12345) % 2147483648) / 2147483648);
  const pick = () => list[Math.floor(rnd() * list.length)].id;
  const res = [];
  for (const ids of [['arm_saw','arm_volcano'],['arm_volcano','arm_saw']]) res.push({ ids, three:false, named:true, ...(await p.evaluate(([a, f, l]) => H.fused(a, f, l), [ids, [ids], +lv])) });
  for (let i = 0; i < 60; i++) {
    const three = i >= 40;
    const ids = [pick(), pick(), pick()].slice(0, three ? 3 : 2);
    if (new Set(ids).size < ids.length) continue;
    const fuse = three ? [[ids[0], ids[1]], [ids[0], ids[2]]] : [[ids[0], ids[1]]];
    try { res.push({ ids, three, ...(await p.evaluate(([a, f, l]) => H.fused(a, f, l), [ids, fuse, +lv])) }); }
    catch (e) { res.push({ ids, three, err: String(e).slice(0, 150) }); }
  }
  fs.writeFileSync(path.join(__dirname, out), JSON.stringify(res, null, 1));
  console.log('done', res.length, res.filter((r) => r.err).length);
  await b.close();
})();
