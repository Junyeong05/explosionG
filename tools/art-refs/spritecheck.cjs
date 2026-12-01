// 무기 그림 점검판: SVG 를 실제 게임 크기로 줄여 한 장에 (그리는 사람이 고칠 때마다 돌려 본다)
// node tools/art-refs/spritecheck.cjs --out <png> [--ref <게임 스크린샷>]... [--title <글>] <svg · png · webp ...>
//
// 한 줄 = 그림 하나:
//   그림자 24px (검은 실루엣만으로 무엇인지 아나) · 판 위 받침 28px (폰 2배 화소) · 판 위 40px (걸어가는 소환수 · 날아가는 것)
//   · 도감 72px · 레벨 업 카드 128px. 그리고 잰 값 셋 (채움 · 가장자리 대비 · 밝기) 과 경고.
// 바탕 · 적 색 · 받침 고리는 지금 게임과 같다 (#1a1d25 판, 빨강 #e34764 · 파랑 #4770e4 네모, 고유 색 고리).
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const args = process.argv.slice(2);
let out = 'spritecheck.png';
let title = '';
const refs = [];
const svgs = [];
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--out') out = args[++i];
  else if (args[i] === '--ref') refs.push(args[++i]);
  else if (args[i] === '--title') title = args[++i];
  else svgs.push(args[i]);
}
if (svgs.length === 0) {
  console.error('SVG 가 없다');
  process.exit(1);
}
const uri = (p, type) => `data:${type};base64,${fs.readFileSync(p).toString('base64')}`;
const TYPE = { '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg' };
const items = svgs.map((p) => ({ name: path.basename(p, path.extname(p)), src: uri(p, TYPE[path.extname(p)] || 'image/png') }));
const refImgs = refs.filter((p) => fs.existsSync(p)).map((p) => uri(p, p.endsWith('.png') ? 'image/png' : 'image/jpeg'));

const page = `<!doctype html><meta charset="utf-8"><style>
body{margin:0;background:#0e1016;color:#e8e6df;font:13px/1.4 system-ui,sans-serif;width:1180px;padding:12px;box-sizing:border-box}
h1{font-size:16px;margin:0 0 8px}.refs{display:flex;gap:8px;margin-bottom:10px}.refs img{width:384px;border-radius:6px}
.row{display:grid;grid-template-columns:110px 50px 200px 200px 100px 164px 1fr;gap:10px;align-items:center;padding:8px 0;border-top:1px solid #2a2d36}
.n{font-weight:600;word-break:break-all}canvas{display:block}.m{font-size:12px;color:#b9b5aa}.w{color:#ff9a6b}
.h{font-size:11px;color:#8d8a80}
</style><h1>${title}</h1><div class="refs">${refImgs.map((s) => `<img src="${s}">`).join('')}</div>
<div class="row h"><span>그림</span><span>그림자 24</span><span>받침 28 (판)</span><span>판 위 40</span><span>도감 72</span><span>카드 128</span><span>잰 값</span></div>
<div id="rows"></div>
<script>
const items = ${JSON.stringify(items)};
const BG = '#1a1d25', GRID = '#1f2229';
const load = (s) => new Promise((r) => { const i = new Image(); i.onload = () => r(i); i.src = s; });
// 폰 화소 그대로 보이게: dpr 2 캔버스는 화소 1:1 (CSS 크기 = 화소 수)
function cv(w, h, dpr) { const c = document.createElement('canvas'); c.width = w * dpr; c.height = h * dpr; c.style.width = w * dpr + 'px'; c.style.height = h * dpr + 'px'; const x = c.getContext('2d'); x.scale(dpr, dpr); return [c, x]; }
function fit(img, size) { const k = size / Math.max(img.naturalWidth || img.width, img.naturalHeight || img.height); return [(img.naturalWidth || img.width) * k, (img.naturalHeight || img.height) * k]; }
function board(x, w, h) { x.fillStyle = BG; x.fillRect(0, 0, w, h); x.strokeStyle = GRID; x.lineWidth = 1; for (let i = 0; i < w; i += 32) { x.beginPath(); x.moveTo(i + .5, 0); x.lineTo(i + .5, h); x.stroke(); } for (let j = 0; j < h; j += 32) { x.beginPath(); x.moveTo(0, j + .5); x.lineTo(w, j + .5); x.stroke(); } }
function enemy(x, cx, cy, s, col, dark) { x.fillStyle = dark; x.fillRect(cx - s / 2 - 1.5, cy - s / 2 - 1.5, s + 3, s + 3); x.fillStyle = col; x.fillRect(cx - s / 2, cy - s / 2, s, s); }
function lum(r, g, b) { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); }
// 잰 값: 64px 로 그려서 (1) 채움 = 불투명 칸 / 감싼 상자 (2) 가장자리 대비 = 바깥 테(가장자리 2칸) 와 외곽선 바로 안쪽 띠(3~5칸) 중
// 바탕과 대비 1.8:1 넘는 비율이 높은 쪽 (어두운 외곽선이어도 안쪽 띠가 뜨면 통과 — 모든 화풍에 밝은 스티커 테를 강요하지 않게) (3) 밝기 = 평균 대비
function measure(img) {
  const S = 64; const [c, x] = cv(S, S, 1); const [w, h] = fit(img, S); x.drawImage(img, (S - w) / 2, (S - h) / 2, w, h);
  const d = x.getImageData(0, 0, S, S).data; const A = (i, j) => (i < 0 || j < 0 || i >= S || j >= S) ? 0 : d[(j * S + i) * 4 + 3];
  let n = 0, x0 = S, y0 = S, x1 = 0, y1 = 0, edge = 0, edgeOk = 0, band = 0, bandOk = 0, sum = 0; const bgL = lum(0x1a, 0x1d, 0x25);
  for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) {
    if (A(i, j) < 128) continue; n++; x0 = Math.min(x0, i); y0 = Math.min(y0, j); x1 = Math.max(x1, i); y1 = Math.max(y1, j);
    const k = (j * S + i) * 4; const L = lum(d[k], d[k + 1], d[k + 2]); const cr = (Math.max(L, bgL) + 0.05) / (Math.min(L, bgL) + 0.05); sum += cr;
    // 투명까지 거리 (체스판 거리, 6 까지): 1~2 = 바깥 테, 3~5 = 외곽선 바로 안쪽 띠
    let dist = 9; for (let r = 1; r <= 6 && dist === 9; r++) for (let dj = -r; dj <= r && dist === 9; dj++) for (let di = -r; di <= r; di++) if ((Math.abs(di) === r || Math.abs(dj) === r) && A(i + di, j + dj) < 128) { dist = r; break; }
    if (dist <= 2) { edge++; if (cr >= 1.8) edgeOk++; } else if (dist <= 5) { band++; if (cr >= 1.8) bandOk++; }
  }
  const box = (x1 - x0 + 1) * (y1 - y0 + 1);
  const outer = edgeOk / Math.max(1, edge), inner = bandOk / Math.max(1, band);
  return { fill: n / Math.max(1, box), outer, inner, edge: Math.max(outer, inner), bright: sum / Math.max(1, n), aspect: (x1 - x0 + 1) / Math.max(1, y1 - y0 + 1) };
}
(async () => {
  const rows = document.getElementById('rows');
  for (const it of items) {
    const img = await load(it.src);
    const row = document.createElement('div'); row.className = 'row';
    const nm = document.createElement('div'); nm.className = 'n'; nm.textContent = it.name; row.append(nm);
    // 그림자 24 (1배 화소, 밝은 바탕에 검정)
    { const [c, x] = cv(24, 24, 1); x.fillStyle = '#e8e6df'; x.fillRect(0, 0, 24, 24); const [w, h] = fit(img, 24);
      const [t, tx] = cv(24, 24, 1); tx.drawImage(img, (24 - w) / 2, (24 - h) / 2, w, h); tx.globalCompositeOperation = 'source-in'; tx.fillStyle = '#000'; tx.fillRect(0, 0, 24, 24);
      x.drawImage(t, 0, 0); c.style.width = '48px'; c.style.height = '48px'; c.style.imageRendering = 'pixelated'; row.append(c); }
    // 받침 28: 판 + 방어선 + 고유 색 고리 + 이웃 받침, 폰 2배 화소
    { const W = 100, H = 70; const [c, x] = cv(W, H, 2); board(x, W, H); x.strokeStyle = '#e34764'; x.lineWidth = 2; x.beginPath(); x.moveTo(0, 22); x.lineTo(W, 22); x.stroke();
      enemy(x, 20, 8, 13, '#e34764', '#712230'); enemy(x, 84, 10, 13, '#4770e4', '#1d2f61');
      for (const [mx, col, me] of [[18, '#ff5500', false], [50, '#00ccee', true], [82, '#7dff4d', false]]) {
        x.beginPath(); x.arc(mx, 46, 14, 0, Math.PI * 2); x.fillStyle = '#131724'; x.fill(); x.strokeStyle = col; x.lineWidth = 2.5; x.stroke();
        if (me) { const [w, h] = fit(img, 28); x.drawImage(img, mx - w / 2, 46 - h / 2, w, h); } else { x.fillStyle = '#3a3e4a'; x.beginPath(); x.arc(mx, 46, 7, 0, 7); x.fill(); }
      }
      row.append(c); }
    // 판 위 40: 적 사이를 지나가는 모습
    { const W = 100, H = 70; const [c, x] = cv(W, H, 2); board(x, W, H); enemy(x, 14, 18, 14, '#e34764', '#712230'); enemy(x, 88, 50, 14, '#4770e4', '#1d2f61'); enemy(x, 84, 12, 14, '#e34764', '#712230');
      const [w, h] = fit(img, 40); x.drawImage(img, 48 - w / 2, 38 - h / 2, w, h); row.append(c); }
    // 도감 72
    { const [c, x] = cv(96, 96, 1); x.fillStyle = '#12141b'; x.fillRect(0, 0, 96, 96); const [w, h] = fit(img, 72); x.drawImage(img, 48 - w / 2, 48 - h / 2, w, h); row.append(c); }
    // 레벨 업 카드 128
    { const W = 160, H = 176; const [c, x] = cv(W, H, 1); x.fillStyle = '#0e1016'; x.fillRect(0, 0, W, H);
      x.fillStyle = '#20232d'; x.strokeStyle = '#5a5f70'; x.lineWidth = 2; x.beginPath(); x.roundRect(6, 6, W - 12, H - 12, 12); x.fill(); x.stroke();
      const g = x.createRadialGradient(W / 2, 74, 6, W / 2, 74, 70); g.addColorStop(0, '#3a3f52'); g.addColorStop(1, '#20232d'); x.fillStyle = g; x.beginPath(); x.roundRect(12, 12, W - 24, 128, 8); x.fill();
      const [w, h] = fit(img, 112); x.drawImage(img, W / 2 - w / 2, 76 - h / 2, w, h);
      x.fillStyle = '#e8e6df'; x.font = '600 13px system-ui'; x.textAlign = 'center'; x.fillText(it.name, W / 2, 160); row.append(c); }
    // 잰 값
    { const m = measure(img); const el = document.createElement('div'); el.className = 'm'; const warn = [];
      if (m.fill < 0.38) warn.push('채움 낮음: 가늘거나 흩어진 실루엣');
      if (m.edge < 0.6) warn.push('가장자리가 바탕에 묻힘: 외곽선 안쪽 띠를 밝게 (또는 화풍에 맞으면 밝은 테)');
      if (m.bright < 2.2) warn.push('전체가 어두움');
      if (m.aspect > 2.6 || m.aspect < 0.38) warn.push('너무 길쭉함: 작게 줄면 선이 됨');
      el.innerHTML = '채움 ' + m.fill.toFixed(2) + ' · 가장자리 ' + Math.round(m.edge * 100) + '% (테 ' + Math.round(m.outer * 100) + ' · 안 ' + Math.round(m.inner * 100) + ') · 밝기 ' + m.bright.toFixed(1) + ' · 가로세로 ' + m.aspect.toFixed(2) + (warn.length ? '<br><span class="w">' + warn.join('<br>') + '</span>' : '<br>통과');
      row.append(el); }
    rows.append(row);
  }
  document.body.dataset.done = '1';
})();
</script>`;

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1180, height: 800 }, deviceScaleFactor: 1 });
  await p.setContent(page);
  await p.waitForSelector('body[data-done="1"]', { timeout: 60000 });
  await p.screenshot({ path: out, fullPage: true });
  await b.close();
  console.log(out);
})();
