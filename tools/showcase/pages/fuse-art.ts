import { ARMS, CATEGORY_COLOR, CATEGORY_LABEL, type ArmCategory } from '../../../src/data/chaos';
import { fuseName } from '../../../src/data/combineV4';
import { C11_WEAPONS, type C11Weapon } from '../../../src/render/art/c11';
import { c11Theme } from '../../../src/render/art/c11Theme';
import { mount, type Page, type Scene } from '../runtime';
import { FA_CARDS } from './fuse-art-data';
import { fusedCard } from '../../../src/render/art/fuseArt';

/**
 * 합성 그림 규칙 (12-06 유저: "합성된 무기도 그림이 있어야 하는데 경우의 수를 다 채울 수가 없다. '아 저 무기 좋았지' 감각이 떨어진다.
 * 이미지 생성도 규칙을 담아서 만들게 해야 할까").
 * 짝마다 그리지 않고, 메인(A) 그림 + 재료(B) 의 표식. 표식은 무기마다 하나 (대표 색 · 실루엣 · 갈래 문양) 라 무기 327 로 모든 짝을 덮는다.
 * 같은 짝이면 늘 같은 그림. 대표 색은 B 카드 그림에서 뽑는다 (얻는 순서 색이 아니라 고정).
 * 후보 다섯: 0 지금 (A + 귀퉁이 B) · ① 기운 · ② 그림자 · ③ 물들이기 · ④ 섞음. 12-06 유저가 ④ 골라 게임에 넣음 (src/render/art/fuseArt.ts, 꼬리표 fuseart).
 * 카드 컷은 tools/showcase/gen-fuse-art.py → fuse-art-data.ts, 판 컷은 c11.ts.
 */

type Rule = 0 | 1 | 2 | 3 | 4;
const RULES: { k: Rule; name: string; short: string }[] = [
  { k: 0, name: '지금', short: '지금' },
  { k: 1, name: '① 기운', short: '①' },
  { k: 2, name: '② 그림자', short: '②' },
  { k: 3, name: '③ 물들이기', short: '③' },
  { k: 4, name: '④ 섞음', short: '④' },
];
const PAIRS: [string, string][] = [
  ['th_axe', 'tr_cheese'],
  ['f_quicksand', 'sw_butterfly'],
  ['pistol', 'dragon'],
  ['su_wolf', 'f_lava'],
  ['bear', 'tr_ice'],
  ['sp_compass', 'sw_bats'],
  ['s_guitar', 'sl_frost'],
  ['laser', 'flamer'],
];
const CHAINS: string[][] = [
  ['th_axe', 'tr_cheese', 'sw_butterfly', 'f_lava'],
  ['pistol', 'dragon', 'tr_ice', 'sw_bats'],
];
const STYLE_KO: Record<string, string> = {
  norse: '노르드 목각', blueprint: '설계도', egypt: '이집트', papercut: '중국 전지', pen: '펜', oil: '유화', sumi: '수묵', codex: '사본',
  pixel: '픽셀', deco: '아르데코', noir: '느와르', popart: '팝아트', palekh: '팔레흐', retrosf: '70년대 SF', tapestry: '태피스트리',
};
const aid = (s: string) => `arm_${s}`;
const nm = (s: string) => ARMS[aid(s)]?.name ?? s;
const cat = (s: string) => (ARMS[aid(s)]?.cat ?? 'gun') as ArmCategory;

// ---------- 그림 ----------
const CARD = new Map<string, HTMLImageElement>();
const BOARD = new Map<string, HTMLImageElement>();
const META = new Map<string, C11Weapon>();
function load(list: C11Weapon[], into: Map<string, HTMLImageElement>): Promise<void>[] {
  return list.map((c) => {
    const img = new Image();
    img.src = c.src;
    into.set(c.id.slice(4), img);
    META.set(c.id.slice(4), c);
    return img.decode().catch(() => undefined);
  });
}
const NEED = new Set(FA_CARDS.map((c) => c.id));
const ready = Promise.all([...load(FA_CARDS, CARD), ...load(C11_WEAPONS.filter((c) => NEED.has(c.id)), BOARD)]);

/** 대표 색: 그림에서 채도 · 밝기 높은 픽셀의 색상 띠 중 가장 많은 것. 회색 그림이면 갈래 색 */
const KEY = new Map<string, string>();
function keyColor(id: string): string {
  const got = KEY.get(id);
  if (got) return got;
  const img = CARD.get(id)!;
  const c = document.createElement('canvas');
  c.width = c.height = 48;
  const x = c.getContext('2d', { willReadFrequently: true })!;
  const k = 48 / Math.max(img.naturalWidth, img.naturalHeight);
  x.drawImage(img, 0, 0, img.naturalWidth * k, img.naturalHeight * k);
  const d = x.getImageData(0, 0, 48, 48).data;
  const BINS = 24;
  const wt = new Float64Array(BINS);
  const acc = Array.from({ length: BINS }, () => [0, 0, 0]);
  for (let i = 0; i < d.length; i += 4) {
    if (d[i + 3] < 200) continue;
    const r = d[i] / 255, g = d[i + 1] / 255, b = d[i + 2] / 255;
    const mx = Math.max(r, g, b), mn = Math.min(r, g, b);
    const s = mx ? (mx - mn) / mx : 0;
    if (s < 0.35 || mx < 0.3) continue;
    let h = 0;
    if (mx === r) h = ((g - b) / (mx - mn)) % 6;
    else if (mx === g) h = (b - r) / (mx - mn) + 2;
    else h = (r - g) / (mx - mn) + 4;
    const bin = Math.floor((((h * 60) + 360) % 360) / (360 / BINS));
    const w = s * mx;
    wt[bin] += w;
    acc[bin][0] += r * w; acc[bin][1] += g * w; acc[bin][2] += b * w;
  }
  let best = 0;
  for (let i = 1; i < BINS; i++) if (wt[i] > wt[best]) best = i;
  let col = CATEGORY_COLOR[cat(id)];
  if (wt[best] > 6) {
    const [r, g, b] = acc[best].map((v) => v / wt[best]);
    col = boost(r, g, b);
  }
  KEY.set(id, col);
  return col;
}
/** 어두운 바탕에서 보이게: 채도 0.7 이상 · 밝기 0.6 안팎 */
function boost(r: number, g: number, b: number): string {
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b);
  let h = 0;
  const l0 = (mx + mn) / 2;
  const dd = mx - mn;
  if (dd) {
    if (mx === r) h = ((g - b) / dd) % 6;
    else if (mx === g) h = (b - r) / dd + 2;
    else h = (r - g) / dd + 4;
  }
  const s0 = dd ? dd / (1 - Math.abs(2 * l0 - 1)) : 0;
  return `hsl(${Math.round(((h * 60) + 360) % 360)} ${Math.round(Math.max(0.7, s0) * 100)}% ${Math.round(Math.min(0.66, Math.max(0.56, l0)) * 100)}%)`;
}

function off(w: number, h: number): [HTMLCanvasElement, CanvasRenderingContext2D] {
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.ceil(w));
  c.height = Math.max(1, Math.ceil(h));
  return [c, c.getContext('2d')!];
}
/** 그림 실루엣을 한 색으로 */
function silhouette(img: CanvasImageSource, w: number, h: number, color: string): HTMLCanvasElement {
  const [c, x] = off(w, h);
  x.drawImage(img, 0, 0, w, h);
  x.globalCompositeOperation = 'source-in';
  x.fillStyle = color;
  x.fillRect(0, 0, w, h);
  return c;
}
/** 물들이기: 오른쪽 아래로 갈수록 B 색 (그림 결은 남기고 색만) */
function tinted(img: CanvasImageSource, w: number, h: number, color: string): HTMLCanvasElement {
  const [c, x] = off(w, h);
  x.drawImage(img, 0, 0, w, h);
  const grad = (a: number) => {
    const g = x.createLinearGradient(w * 0.1, h * 0.1, w * 0.9, h * 0.9);
    g.addColorStop(0, 'rgba(0,0,0,0)');
    g.addColorStop(0.4, colA(color, 0.55 * a));
    g.addColorStop(1, colA(color, a));
    return g;
  };
  // 색을 B 색으로 + 어두운 그림도 물들게 한 번 더 (밝기 살림)
  x.globalCompositeOperation = 'color';
  x.fillStyle = grad(1);
  x.fillRect(0, 0, w, h);
  x.globalCompositeOperation = 'soft-light';
  x.fillStyle = grad(0.7);
  x.fillRect(0, 0, w, h);
  x.globalCompositeOperation = 'destination-in';
  x.drawImage(img, 0, 0, w, h);
  return c;
}
function colA(hsl: string, a: number): string {
  return hsl.startsWith('hsl(') ? hsl.replace(')', ` / ${a})`) : hexA(hsl, a);
}
function hexA(hex: string, a: number): string {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
}

/** 갈래 문양 (단위 원 안, 선 하나 색) */
function glyph(x: CanvasRenderingContext2D, c: ArmCategory, cx: number, cy: number, r: number, color: string): void {
  x.save();
  x.translate(cx, cy);
  x.scale(r, r);
  x.strokeStyle = color;
  x.fillStyle = color;
  x.lineWidth = 0.2;
  x.lineCap = 'round';
  x.lineJoin = 'round';
  const P = (pts: number[][], close = false) => {
    x.beginPath();
    pts.forEach(([a, b], i) => (i ? x.lineTo(a, b) : x.moveTo(a, b)));
    if (close) x.closePath();
    x.stroke();
  };
  const dot = (a: number, b: number, s: number) => {
    x.beginPath();
    x.arc(a, b, s, 0, Math.PI * 2);
    x.fill();
  };
  switch (c) {
    case 'gun': P([[-0.6, -0.22], [0.25, -0.22], [0.6, 0], [0.25, 0.22], [-0.6, 0.22]], true); break;
    case 'turret': P([[-0.5, 0.6], [-0.5, -0.1], [0.5, -0.1], [0.5, 0.6]], true); P([[0, -0.1], [0.45, -0.6]]); break;
    case 'summon': dot(0, 0.22, 0.3); dot(-0.42, -0.25, 0.14); dot(0, -0.45, 0.14); dot(0.42, -0.25, 0.14); break;
    case 'magic': P(Array.from({ length: 10 }, (_, i) => { const a = -Math.PI / 2 + (i * Math.PI) / 5; const rr = i % 2 ? 0.28 : 0.65; return [Math.cos(a) * rr, Math.sin(a) * rr]; }), true); break;
    case 'trap': P([[-0.6, 0.1], [-0.36, -0.35], [-0.12, 0.1], [0.12, -0.35], [0.36, 0.1], [0.6, -0.35]]); P([[-0.6, 0.45], [0.6, 0.45]]); break;
    case 'air': P([[0, -0.6], [0, 0.5]]); P([[-0.35, 0.15], [0, 0.55], [0.35, 0.15]]); break;
    case 'charge': P([[-0.55, -0.45], [-0.1, 0], [-0.55, 0.45]]); P([[0.0, -0.45], [0.45, 0], [0.0, 0.45]]); break;
    case 'sound': for (const rr of [0.25, 0.48, 0.7]) { x.beginPath(); x.arc(-0.45, 0, rr, -0.8, 0.8); x.stroke(); } break;
    case 'spinner': x.beginPath(); x.arc(0, 0, 0.18, 0, Math.PI * 2); x.stroke(); for (let i = 0; i < 3; i++) { const a = (i * Math.PI * 2) / 3; x.beginPath(); x.arc(0, 0, 0.55, a, a + 1.1); x.stroke(); } break;
    case 'field': for (const yy of [-0.35, 0, 0.35]) P([[-0.6, yy], [-0.3, yy - 0.12], [0, yy], [0.3, yy - 0.12], [0.6, yy]]); break;
    case 'ray': P([[-0.6, 0.45], [0.6, -0.45]]); dot(-0.6, 0.45, 0.16); break;
    case 'throw': x.beginPath(); x.moveTo(-0.6, 0.5); x.quadraticCurveTo(0, -0.9, 0.5, 0.2); x.stroke(); dot(0.5, 0.2, 0.16); break;
    case 'swarm': for (const [a, b] of [[-0.4, -0.3], [0.1, -0.45], [0.45, -0.05], [-0.1, 0.1], [-0.45, 0.4], [0.25, 0.42]]) dot(a, b, 0.12); break;
    case 'spirit': x.beginPath(); x.moveTo(0, -0.65); x.quadraticCurveTo(0.55, 0.05, 0.3, 0.45); x.arc(0, 0.3, 0.32, 0.3, Math.PI - 0.3); x.quadraticCurveTo(-0.55, 0.05, 0, -0.65); x.stroke(); break;
    case 'wall': P([[-0.6, -0.4], [0.6, -0.4], [0.6, 0.45], [-0.6, 0.45]], true); P([[-0.6, 0.02], [0.6, 0.02]]); P([[0, -0.4], [0, 0.02]]); P([[-0.3, 0.02], [-0.3, 0.45]]); P([[0.3, 0.02], [0.3, 0.45]]); break;
    default: x.beginPath(); x.arc(0, 0, 0.45, 0, Math.PI * 2); x.stroke();
  }
  x.restore();
}
function badge(x: CanvasRenderingContext2D, id: string, cx: number, cy: number, r: number): void {
  const col = keyColor(id);
  x.save();
  x.beginPath();
  x.arc(cx, cy, r, 0, Math.PI * 2);
  x.fillStyle = '#1d1b19';
  x.fill();
  x.lineWidth = Math.max(1, r * 0.14);
  x.strokeStyle = col;
  x.stroke();
  x.restore();
  glyph(x, cat(id), cx, cy, r * 0.72, col);
}

/**
 * 규칙 그림 하나. a = 몸 (메인), mats = 안에 든 무기 (먼저 합친 것부터, 셋까지 표시).
 * box 안에 a 를 맞춰 넣고 (cx, cy) 가운데. board = 판 컷 (작게) · card = 카드 컷
 */
function compose(x: CanvasRenderingContext2D, rule: Rule, a: string, mats: string[], cx: number, cy: number, box: number, board: boolean): void {
  const src = board ? BOARD : CARD;
  const A = src.get(a)!;
  const k = box / Math.max(A.naturalWidth, A.naturalHeight);
  const w = A.naturalWidth * k, h = A.naturalHeight * k;
  const B = mats[0];
  const shown = mats.slice(0, 3);
  const pix = META.get(a)?.style === 'pixel';
  x.imageSmoothingEnabled = !pix;
  const drawA = (img: CanvasImageSource) => x.drawImage(img, cx - w / 2, cy - h / 2, w, h);

  if (rule === 0 || !B) {
    drawA(A);
    if (rule === 0 && B && !board) {
      // 게임 카드 그대로: 귀퉁이 원 안에 B (합친 무기 카드는 몸 + 오르는 무기 = 마지막에 넣은 것)
      const last = mats[mats.length - 1];
      const r = box * 0.27;
      const bx = cx + box * 0.42, by = cy + box * 0.42;
      x.beginPath();
      x.arc(bx, by, r, 0, Math.PI * 2);
      x.fillStyle = '#1d1b19';
      x.fill();
      x.lineWidth = 1;
      x.strokeStyle = hexA(CATEGORY_COLOR[cat(last)], 0.7);
      x.stroke();
      const L = CARD.get(last)!;
      const kk = (r * 1.6) / Math.max(L.naturalWidth, L.naturalHeight);
      x.imageSmoothingEnabled = META.get(last)?.style !== 'pixel';
      x.drawImage(L, bx - (L.naturalWidth * kk) / 2, by - (L.naturalHeight * kk) / 2, L.naturalWidth * kk, L.naturalHeight * kk);
    }
    return;
  }
  const col = keyColor(B);
  if (rule === 2 || rule === 4) {
    // 그림자: B 실루엣을 B 색 단색으로, A 뒤에 크게 · 비스듬히
    const Bi = src.get(B)!;
    const kb = (box * 1.02) / Math.max(Bi.naturalWidth, Bi.naturalHeight);
    const bw = Bi.naturalWidth * kb, bh = Bi.naturalHeight * kb;
    const sil = silhouette(Bi, bw * 2, bh * 2, col);
    x.save();
    x.translate(cx - box * 0.1, cy - box * 0.08);
    x.rotate(-0.28);
    x.globalAlpha = rule === 4 ? 0.42 : 0.55;
    x.drawImage(sil, -bw / 2, -bh / 2, bw, bh);
    x.restore();
  }
  if (rule === 1 || rule === 4) {
    // 기운: A 둘레에 B 색 테두리 + 옅은 빛
    const rr = Math.max(1, box * (rule === 4 ? 0.022 : 0.03));
    const sil = silhouette(A, w * 2, h * 2, col);
    x.save();
    x.filter = `blur(${rr * 2}px)`;
    x.globalAlpha = 0.85;
    x.drawImage(sil, cx - w / 2, cy - h / 2, w, h);
    x.filter = 'none';
    x.globalAlpha = 1;
    for (let i = 0; i < 8; i++) {
      const t = (i * Math.PI) / 4;
      x.drawImage(sil, cx - w / 2 + Math.cos(t) * rr, cy - h / 2 + Math.sin(t) * rr, w, h);
    }
    x.restore();
  }
  drawA(rule === 3 ? tinted(A, w * 2, h * 2, col) : A);
  // 갈래 문양: ② 는 B 를 그림자로만 (문양은 둘째부터), 나머지는 B 부터. 셋까지
  const marks = rule === 2 ? shown.slice(1) : shown;
  const r = Math.max(board ? 5 : 7, box * 0.13);
  marks.forEach((m, i) => badge(x, m, cx + box * 0.46 - i * r * 1.9, cy + box * 0.44, r));
}

/** 캔버스 하나 (화면 크기 size, 2배로 그림) */
function pic(rule: Rule, a: string, mats: string[], size: number, board: boolean): HTMLCanvasElement {
  const dpr = 2;
  const [c, x] = off(size * dpr, size * dpr);
  c.style.width = c.style.height = `${size}px`;
  x.scale(dpr, dpr);
  const m = size / 2;
  if (board) {
    // 판: 어두운 바탕에 돌 받침처럼
    x.fillStyle = '#20232c';
    x.fillRect(0, 0, size, size);
    x.beginPath();
    x.ellipse(m, size * 0.82, size * 0.34, size * 0.1, 0, 0, Math.PI * 2);
    x.fillStyle = '#3a3a40';
    x.fill();
    compose(x, rule, a, mats, m, m, size * 0.72, true);
  } else {
    // 게임 카드 그림 칸과 같은 받침 (88px 원 · 76px 그림)
    const g = x.createRadialGradient(m * 0.8, m * 0.7, 2, m, m, m);
    g.addColorStop(0, '#34302b');
    g.addColorStop(0.7, '#1d1b19');
    x.beginPath();
    x.arc(m, m, m * 0.98, 0, Math.PI * 2);
    x.fillStyle = g;
    x.fill();
    compose(x, rule, a, mats, m, m, size * 0.74, false);
  }
  return c;
}

// ---------- 페이지 칸 ----------
const CSS = `
.fa-row { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:10px 12px; margin:10px 0 }
.fa-row h4 { margin:0 0 2px; font-size:15px; display:flex; align-items:center; gap:6px; flex-wrap:wrap }
.fa-row h4 img { width:28px; height:28px; object-fit:contain; background:#1d1b19; border-radius:50% }
.fa-row .sub { color:var(--mute); font-size:12.5px; margin:0 0 8px }
.fa-cells { display:flex; flex-wrap:wrap; gap:10px 8px }
.fa-cell { display:flex; flex-direction:column; align-items:center; gap:2px; font-size:12px; color:var(--mute) }
.fa-cell.best span { color:var(--accent); font-weight:600 }
.fa-board { display:grid; grid-template-columns:repeat(6, minmax(0, 1fr)); gap:6px; align-items:center; justify-items:center; max-width:420px; background:var(--card); border:1px solid var(--line); border-radius:12px; padding:10px }
.fa-board .h { font-size:12px; color:var(--mute); font-weight:600 }
.fa-board .n { font-size:11.5px; color:var(--mute); line-height:1.25; text-align:center; word-break:keep-all; white-space:pre-line }
.fa-plate { width:88px; height:88px; display:grid; place-items:center; border-radius:50%; background:radial-gradient(circle at 40% 35%, #34302b, #1d1b19 70%) }
.fa-plate canvas { width:76px; height:76px; filter:drop-shadow(0 2px 3px rgba(0,0,0,.6)) }
.fa-cell span { max-width:96px; text-align:center; word-break:keep-all }
.fa-chain .step { font-size:12.5px; color:var(--fg); margin:8px 0 4px }
`;
function style(): void {
  if (document.getElementById('fa-css')) return;
  const s = document.createElement('style');
  s.id = 'fa-css';
  s.textContent = CSS;
  document.head.append(s);
}
function div(cls: string, text?: string): HTMLDivElement {
  const d = document.createElement('div');
  d.className = cls;
  if (text) d.textContent = text;
  return d;
}
function thumb(id: string): HTMLImageElement {
  const i = document.createElement('img');
  i.src = CARD.get(id)!.src;
  i.alt = nm(id);
  return i;
}
function cell(rule: Rule, a: string, mats: string[], size: number, label: string): HTMLDivElement {
  const d = div(rule === 4 ? 'fa-cell best' : 'fa-cell');
  d.append(pic(rule, a, mats, size, false));
  const s = document.createElement('span');
  s.textContent = label;
  d.append(s);
  return d;
}
const later = (host: HTMLElement, f: () => void) => {
  style();
  host.textContent = '그림 불러오는 중…';
  void ready.then(() => {
    host.textContent = '';
    f();
  });
};

function pairsSection(host: HTMLElement): void {
  later(host, () => {
    for (const [a, b] of PAIRS) {
      const row = div('fa-row');
      const h = document.createElement('h4');
      h.append(thumb(a), `${nm(a)} + `, thumb(b), `${nm(b)} → 「${fuseName(aid(a), aid(b))}」`);
      row.append(h, div('sub', `몸 ${CATEGORY_LABEL[cat(a)]} · ${STYLE_KO[META.get(a)!.style] ?? META.get(a)!.style}  /  재료 ${CATEGORY_LABEL[cat(b)]} · ${STYLE_KO[META.get(b)!.style] ?? META.get(b)!.style}`));
      const cells = div('fa-cells');
      for (const r of RULES) cells.append(cell(r.k, a, [b], 88, r.name));
      row.append(cells);
      host.append(row);
    }
  });
}

function boardSection(host: HTMLElement): void {
  later(host, () => {
    const g = div('fa-board');
    g.append(div('h', ''));
    for (const r of RULES) g.append(div('h', r.short));
    for (const [a, b] of PAIRS) {
      g.append(div('n', `${nm(a)}\n+${nm(b)}`));
      for (const r of RULES) g.append(pic(r.k, a, [b], 48, true));
    }
    host.append(g);
  });
}

function chainSection(host: HTMLElement): void {
  later(host, () => {
    for (const ch of CHAINS) {
      const [a, ...ms] = ch;
      const row = div('fa-row fa-chain');
      const h = document.createElement('h4');
      h.append(thumb(a), `${nm(a)} 몸에 ${ms.map(nm).join(' → ')} 차례로`);
      row.append(h, div('sub', `이름은 처음 짝 그대로 「${fuseName(aid(a), aid(ms[0]))}」. 표식은 넣은 차례대로 하나씩, 셋까지`));
      for (let n = 1; n <= ms.length; n++) {
        row.append(div('step', `무기 ${n + 1}: ${[a, ...ms.slice(0, n)].map(nm).join(' + ')}`));
        const cells = div('fa-cells');
        for (const r of RULES) cells.append(cell(r.k, a, ms.slice(0, n), 64, r.short));
        row.append(cells);
      }
      host.append(row);
    }
  });
}

// ---------- 판에서: 게임에 넣은 ④ (src/render/art/fuseArt.ts), 전 = 꼬리표 fuseart ----------
const BOARD_FUSE: [string, string][] = [['th_axe', 'tr_cheese'], ['f_quicksand', 'sw_butterfly']];

/** 게임 레벨 업 카드 그림 칸 그대로 (fusedCard 76px, 88px 원 받침) */
const GAME_CARDS: [string, string[]][] = [...PAIRS.map(([a, b]): [string, string[]] => [a, [b]]), ...CHAINS.map(([a, ...ms]): [string, string[]] => [a, ms])];
function gameCardSection(host: HTMLElement): void {
  later(host, () => {
    const src = new Map(FA_CARDS.map((c) => [c.id, c.src]));
    const sprites = c11Theme('full').sprites;
    const cells = div('fa-cells');
    for (const [a, ms] of GAME_CARDS) {
      const d = div('fa-cell');
      const plate = div('fa-plate');
      const cv = fusedCard(src, (x) => sprites.get(x)?.img ?? null, aid(a), ms.map(aid));
      if (cv) plate.append(cv);
      const s = document.createElement('span');
      s.textContent = [a, ...ms].map(nm).join('+');
      d.append(plate, s);
      cells.append(d);
    }
    host.append(cells);
  });
}

const weapons = ['arm_pistol', 'arm_tr_cheese', 'arm_th_axe', 'arm_bear', 'arm_f_quicksand', 'arm_sw_butterfly', 'arm_sl_queen', 'arm_sp_compass', 'arm_s_guitar', 'arm_a_bomber'];
const levels = { arm_pistol: 2, arm_tr_cheese: 3, arm_th_axe: 4, arm_bear: 4, arm_f_quicksand: 4, arm_sw_butterfly: 5, arm_sl_queen: 1, arm_sp_compass: 2, arm_s_guitar: 1, arm_a_bomber: 1 };
const base: Omit<Scene, 'title' | 'desc'> = { weapons, levels, fuse: BOARD_FUSE.map(([a, b]) => [aid(a), aid(b)]), fuse4: true, v5: true, keep: 24, hpMul: 9, seconds: 30, wide: true, colors: true, art: true };

const page: Page = {
  name: '합성 그림 규칙',
  title: '합성 무기 그림: 짝마다 그리지 않고 규칙으로',
  lead: '메인(몸) 무기 그림에 재료 무기의 표식을 붙인다. 표식은 무기마다 하나 (그림에서 뽑은 대표 색 · 실루엣 · 갈래 문양) 라 무기 327 로 10만 짝을 다 덮고, 같은 짝은 늘 같은 그림. 12-06 ④ 섞음을 게임에 넣음 (아래 판에서 · 게임 카드).',
  sections: [
    {
      id: 'rules',
      title: '규칙 다섯',
      table: [
        ['', '재료(B) 가 주는 것', '그림체 섞임'],
        ['지금', '카드 귀퉁이 원 안에 B 그림. 판에서는 몸 그림만', '그림 둘이 나란히'],
        ['① 기운', '몸 둘레에 B 대표 색 테두리 + 옅은 빛, 귀퉁이에 B 갈래 문양', '안 섞임 (색 · 문양만)'],
        ['② 그림자', 'B 실루엣을 B 색 한 빛깔로 몸 뒤에 크게 · 비스듬히', '안 섞임 (모양만)'],
        ['③ 물들이기', '몸 오른쪽 아래를 B 색으로 물들임 + B 갈래 문양', '안 섞임 (색만)'],
        ['④ 섞음', '② 그림자 + 얇은 ① 테두리 + 문양', '안 섞임'],
      ],
      list: [
        '대표 색 = B 카드 그림에서 채도 높은 픽셀이 가장 많은 색 (얻는 순서 색이 아니라 무기마다 고정). 회색 그림이면 갈래 색',
        '사슬 (무기 셋 · 넷) 은 첫 재료가 큰 표식 (그림자 · 테두리 · 물들임), 다음 재료부터 문양 하나씩, 셋까지',
        '이름은 지금 규칙 그대로 (B 이름 앞말 + A 이름)',
      ],
      scenes: [],
    },
    {
      id: 'pairs',
      title: '짝 여덟 × 규칙 다섯 (카드 크기)',
      lead: '그림체가 크게 다른 짝을 섞었다. 레벨 업 카드 그림 칸 (88px 원) 크기.',
      render: pairsSection,
      scenes: [],
    },
    {
      id: 'board',
      title: '판 크기 (48px)',
      lead: '판에 놓인 크기. 지금은 몸 그림만이라 합친 무기인지 모른다.',
      render: boardSection,
      scenes: [],
    },
    {
      id: 'chain',
      title: '사슬: 무기 셋 · 넷',
      render: chainSection,
      scenes: [],
    },
    {
      id: 'live',
      title: '판에서 ④',
      lead: '12-06 ④ 를 게임에 넣음 (src/render/art/fuseArt.ts). 읽힘 비교와 같은 봇 판, 합친 두 몸 (도끼+압착 덫 · 모래늪+독나방 떼) 의 받침 그림. 대표 색은 게임에선 판 그림에서 뽑는다.',
      scenes: [
        { ...base, olds: ['fuseart'], title: '전: 몸 그림 + 위에 작은 무기', tag: '전', desc: '합친 몸도 받침 그림은 몸 그대로, 안에 든 무기는 받침 위 작은 그림.' },
        { ...base, title: '지금: ④ 섞음', tag: '④', desc: '받침 위 도끼 뒤에 압착 덫 그림자 (청록) + 테 + 갈래 문양, 모래늪 뒤에 독나방 그림자.' },
      ],
    },
    {
      id: 'gamecard',
      title: '게임 레벨 업 카드 그림',
      lead: '게임 코드 (fusedCard) 가 그린 그대로. 합성 카드 = 합친 뒤 몸 그림, 합친 무기 카드 = 이 그림 + 귀퉁이에 오르는 무기. 짝 여덟 + 사슬 둘 (넷).',
      render: gameCardSection,
      scenes: [],
    },
  ],
};
mount(page);
