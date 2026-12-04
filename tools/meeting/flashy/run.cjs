const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [lv = '1', lim = '9999', out = 'res-1.json'] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 400, height: 600 }, deviceScaleFactor: 1 });
  const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
  await p.goto('file://' + path.resolve(__dirname, 'h.html'));
  console.log(await p.evaluate(() => H.init()));
  const base = await p.evaluate(() => H.base());
  const list = (await p.evaluate(() => H.list())).slice(0, +lim);
  const res = [];
  const t0 = Date.now();
  for (const [i, w] of list.entries()) {
    try { res.push({ ...w, ...(await p.evaluate(([id, l]) => H.measure(id, l), [w.id, +lv])) }); }
    catch (e) { res.push({ ...w, err: String(e).slice(0, 200) }); }
    if (i % 25 === 0) console.log(i, w.name, ((Date.now() - t0) / 1000).toFixed(0) + 's');
  }
  fs.writeFileSync(path.join(__dirname, out), JSON.stringify({ base, res, errs }, null, 1));
  console.log('base', JSON.stringify(base), 'errs', errs.length);
  await b.close();
})();
