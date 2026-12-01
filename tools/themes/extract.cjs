// 시안 판(docs/design/concept-art/c6/c6-<갈래>.dc.html)에서 무기 그림(symbol)을 하나씩 투명 PNG 로: node tools/themes/extract.cjs gun spin …
// 판은 opacity 0 으로 숨기고 (visibility 로 숨기면 mask · pattern 이 같이 사라진다), 판 아래 빈 자리에서 찍는다 (판 바탕 필터가 안 겹치게).
// 판(.dc.html)에서 symbol 그림을 하나씩 투명 PNG 로 떼어 낸다 + manifest.json
const { chromium } = require('playwright');
const fs = require('fs');
const ROOT = process.cwd();
const SRC = `${ROOT}/docs/design/concept-art/c6`;
const OUT = `${ROOT}/.themes`;
const slugs = process.argv.slice(2);
fs.mkdirSync(OUT, { recursive: true });
const MAX = 192;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 1200 } });
  const manPath = `${OUT}/manifest.json`;
  const man = fs.existsSync(manPath) ? JSON.parse(fs.readFileSync(manPath, 'utf8')) : {};
  for (const slug of slugs) {
    await p.goto(`file://${SRC}/c6-${slug}.dc.html`);
    await p.waitForTimeout(1200);
    const items = await p.evaluate((MAX) => {
      const out = [];
      const root = document.querySelector('x-dc > div') || document.body.firstElementChild;
      for (const sym of document.querySelectorAll('symbol')) {
        const id = sym.id;
        const uses = [...document.querySelectorAll('use')].filter((u) => (u.getAttribute('href') || u.getAttribute('xlink:href')) === '#' + id);
        if (!uses.length) continue;
        let label = null;
        for (const u of uses) {
          const s = u.closest('svg[aria-label]');
          if (s) label = s.getAttribute('aria-label');
        }
        if (!label) continue;
        label = label.replace(/\s*\(게임 크기\)\s*$/, '').trim();
        const r = uses[0].closest('svg').getBoundingClientRect();
        const cx = r.left + r.width / 2;
        const theme = cx < 448 ? 'A' : cx < 856 ? 'B' : 'C';
        const vb = (sym.getAttribute('viewBox') || '0 0 100 100').trim().split(/[\s,]+/).map(Number);
        out.push({ id, label, theme, vb, crisp: sym.getAttribute('shape-rendering') === 'crispEdges', bigArea: r.width * r.height });
      }
      return out;
    }, MAX);
    // 같은 이름이 여럿이면 (부분 확대 등) 가장 큰 칸에서 쓰인 symbol 하나만
    const best = {};
    for (const it of items) if (!best[it.label] || it.bigArea > best[it.label].bigArea) best[it.label] = it;
    // 화면을 비우고 하나씩 찍는다
    await p.evaluate(() => {
      document.documentElement.style.background = 'transparent';
      document.body.style.background = 'transparent';
      const root = document.querySelector('x-dc > div') || document.body.firstElementChild;
      root.style.opacity = '0';
    });
    for (const it of Object.values(best)) {
      const [, , vw, vh] = it.vb;
      const k = MAX / Math.max(vw, vh);
      const w = Math.max(1, Math.round(vw * k));
      const h = Math.max(1, Math.round(vh * k));
      await p.evaluate(({ id, vb, w, h, crisp }) => {
        document.getElementById('__shot')?.remove();
        const ns = 'http://www.w3.org/2000/svg';
        const s = document.createElementNS(ns, 'svg');
        s.id = '__shot';
        s.setAttribute('viewBox', `0 0 ${w} ${h}`);
        s.setAttribute('width', w);
        s.setAttribute('height', h);
        if (crisp) s.setAttribute('shape-rendering', 'crispEdges');
        s.style.cssText = 'position:absolute;left:0;top:960px;z-index:99999;background:transparent;overflow:hidden';
        const u = document.createElementNS(ns, 'use');
        u.setAttribute('href', '#' + id);
        u.setAttribute('width', w);
        u.setAttribute('height', h);
        s.appendChild(u);
        document.body.appendChild(s);
      }, { ...it, w, h });
      const file = `${slug}-${it.theme}-${it.id.replace(/[^A-Za-z0-9_-]/g, '_')}.png`;
      await p.locator('#__shot').screenshot({ path: `${OUT}/${file}`, omitBackground: true });
      man[file] = { slug, theme: it.theme, label: it.label, symbol: it.id, w, h };
    }
    console.log(slug, Object.keys(best).length, Object.values(best).map((x) => `${x.theme}:${x.label}`).join(', '));
  }
  fs.writeFileSync(manPath, JSON.stringify(man, null, 1));
  await b.close();
})();
