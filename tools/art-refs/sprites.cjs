// 화풍별 스프라이트 SVG → 투명 PNG (긴 변 192px, 픽셀 격자는 정수 배 128 안쪽): node tools/art-refs/sprites.cjs <SVG 폴더(화풍 slug 하위 폴더)> <PNG 폴더>
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const [src, out] = process.argv.slice(2);
const MAX = 192;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 400, height: 400 } });
  let n = 0;
  for (const slug of fs.readdirSync(src).filter((d) => fs.statSync(path.join(src, d)).isDirectory())) {
    fs.mkdirSync(path.join(out, slug), { recursive: true });
    for (const f of fs.readdirSync(path.join(src, slug)).filter((f) => f.endsWith('.svg') && !f.startsWith('_'))) {
      const svg = fs.readFileSync(path.join(src, slug, f));
      const uri = `data:image/svg+xml;base64,${svg.toString('base64')}`;
      await p.setContent(`<body style="margin:0;background:transparent"><img id="i" src="${uri}"></body>`);
      const dim = await p.evaluate(async () => {
        const i = document.getElementById('i');
        await i.decode().catch(() => {});
        return { w: i.naturalWidth, h: i.naturalHeight };
      });
      if (!dim.w || !dim.h) { console.log('skip (no size)', slug, f); continue; }
      // 픽셀 화풍 (칸 격자 64 이하): 칸이 번지지 않게 정수 배로 128 안쪽
      const big = Math.max(dim.w, dim.h);
      const k = big <= 64 ? Math.floor(128 / big) : MAX / big;
      await p.evaluate(([w, h]) => { const i = document.getElementById('i'); i.style.width = `${w}px`; i.style.height = `${h}px`; i.style.display = 'block'; }, [Math.round(dim.w * k), Math.round(dim.h * k)]);
      await p.locator('#i').screenshot({ path: path.join(out, slug, f.replace(/\.svg$/, '.png')), omitBackground: true });
      n++;
    }
  }
  console.log('png', n);
  await b.close();
})();
