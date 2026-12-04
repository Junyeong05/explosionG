const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const reps = JSON.parse(fs.readFileSync(path.join(__dirname, 'reps.json')));
  const [lv = '3', half = '0'] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 400, height: 600 }, deviceScaleFactor: 1 });
  await p.goto('file://' + path.resolve(__dirname, 'h.html'));
  await p.evaluate(() => H.init());
  const base = await p.evaluate(() => H.base());
  const cats = Object.keys(reps);
  const res = [];
  for (const [bi, bc] of cats.entries()) {
    if (bi % 2 !== +half) continue;
    const solo = await p.evaluate(([id, l]) => H.measure(id, l), [reps[bc], +lv]);
    res.push({ body: bc, mat: null, ...solo });
    for (const mc of cats) {
      if (mc === bc) continue;
      const ids = [reps[bc], reps[mc]];
      try { res.push({ body: bc, mat: mc, ...(await p.evaluate(([a, f, l]) => H.fused(a, f, l), [ids, [ids], +lv])) }); }
      catch (e) { res.push({ body: bc, mat: mc, err: String(e).slice(0, 100) }); }
    }
    console.log(bc);
  }
  fs.writeFileSync(path.join(__dirname, `matrix-${half}.json`), JSON.stringify({ base, res }));
  await b.close();
})();
