import { ARMS, CATEGORY_COLOR, type ArmCategory } from '../../data/chaos';
import type { ThemeSprite } from '../themeSprites';

/**
 * 합성 무기 그림 규칙 ④ 섞음 (12-06 유저: "합성된 무기도 이미지가 있어야 하는데 경우의 수를 다 못 채운다" → 시안 fuse-art 에서 ④).
 * 짝마다 그리지 않고 몸 (A) 그림 + 재료 표식으로 만든다: 첫 재료 (B) 실루엣을 B 대표 색으로 A 뒤에 비스듬히 ·
 * A 둘레에 B 색 테 · 오른쪽 아래에 재료 갈래 문양 (셋까지). 대표 색은 무기 판 그림에서 뽑아 무기마다 하나라
 * 327 무기 어떤 짝이든 덮고, 같은 짝은 늘 같은 그림. 판 받침 (chaosDraw.themed) · 레벨 업 카드 (App.cardPics) 가 쓴다.
 * 고치기 전 꼬리표 'fuseart' (판), 카드는 그림 켰을 때만.
 */

const cat = (id: string) => (ARMS[id]?.cat ?? 'gun') as ArmCategory;

function ready(img: CanvasImageSource): boolean {
  return !(img instanceof HTMLImageElement) || (img.complete && img.naturalWidth > 0);
}

function off(w: number, h: number): [HTMLCanvasElement, CanvasRenderingContext2D] {
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.ceil(w));
  c.height = Math.max(1, Math.ceil(h));
  return [c, c.getContext('2d', { willReadFrequently: false })!];
}

// ---------- 대표 색 ----------
const KEY = new Map<string, string>();
/** 그림에서 채도 · 밝기 높은 픽셀의 색상 띠 중 가장 많은 것 (어두운 바탕에서 보이게 밝힘). 회색 그림이면 갈래 색 */
export function keyColor(id: string, img: CanvasImageSource | null): string {
  const got = KEY.get(id);
  if (got) return got;
  if (!img || !ready(img)) return CATEGORY_COLOR[cat(id)];
  const c = document.createElement('canvas');
  c.width = c.height = 48;
  const x = c.getContext('2d', { willReadFrequently: true })!;
  const iw = img instanceof HTMLImageElement ? img.naturalWidth : (img as HTMLCanvasElement).width;
  const ih = img instanceof HTMLImageElement ? img.naturalHeight : (img as HTMLCanvasElement).height;
  const k = 48 / Math.max(iw, ih, 1);
  x.drawImage(img, 0, 0, iw * k, ih * k);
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
    let h: number;
    if (mx === r) h = ((g - b) / (mx - mn)) % 6;
    else if (mx === g) h = (b - r) / (mx - mn) + 2;
    else h = (r - g) / (mx - mn) + 4;
    const bin = Math.floor(((h * 60 + 360) % 360) / (360 / BINS));
    const w = s * mx;
    wt[bin] += w;
    acc[bin][0] += r * w; acc[bin][1] += g * w; acc[bin][2] += b * w;
  }
  let best = 0;
  for (let i = 1; i < BINS; i++) if (wt[i] > wt[best]) best = i;
  let col = CATEGORY_COLOR[cat(id)];
  // 판 컷 (작음) 기준 문턱: 48칸 중 색 있는 픽셀이 조금이라도 모이면
  if (wt[best] > 4) {
    const [r, g, b] = acc[best].map((v) => v / wt[best]);
    col = boost(r, g, b);
  }
  KEY.set(id, col);
  return col;
}
/** 채도 0.7 이상 · 밝기 0.56 ~ 0.66 */
function boost(r: number, g: number, b: number): string {
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b);
  const l0 = (mx + mn) / 2;
  const dd = mx - mn;
  let h = 0;
  if (dd) {
    if (mx === r) h = ((g - b) / dd) % 6;
    else if (mx === g) h = (b - r) / dd + 2;
    else h = (r - g) / dd + 4;
  }
  const s0 = dd ? dd / (1 - Math.abs(2 * l0 - 1)) : 0;
  return `hsl(${Math.round((h * 60 + 360) % 360)} ${Math.round(Math.max(0.7, Math.min(1, s0)) * 100)}% ${Math.round(Math.min(0.66, Math.max(0.56, l0)) * 100)}%)`;
}

// ---------- 그리기 ----------
function silhouette(img: CanvasImageSource, w: number, h: number, color: string): HTMLCanvasElement {
  const [c, x] = off(w, h);
  x.drawImage(img, 0, 0, w, h);
  x.globalCompositeOperation = 'source-in';
  x.fillStyle = color;
  x.fillRect(0, 0, w, h);
  return c;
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

function badge(x: CanvasRenderingContext2D, id: string, col: string, cx: number, cy: number, r: number): void {
  x.save();
  x.beginPath();
  x.arc(cx, cy, r, 0, Math.PI * 2);
  x.fillStyle = '#1d1b19';
  x.fill();
  x.lineWidth = Math.max(1, r * 0.16);
  x.strokeStyle = col;
  x.stroke();
  x.restore();
  glyph(x, cat(id), cx, cy, r * 0.72, col);
}

type Img = { img: CanvasImageSource; w: number; h: number; pixel?: boolean };

/**
 * ④ 섞음 하나: a = 몸 그림, mats = 안에 든 무기 (먼저 합친 것부터) 와 그 그림 · 대표 색.
 * box 안에 a 를 맞춰 (cx, cy) 가운데. badgeK = 문양 크기 (box 비)
 */
function compose(x: CanvasRenderingContext2D, a: Img, mats: { id: string; img: Img | null; col: string }[], cx: number, cy: number, box: number, badgeK: number): void {
  const k = box / Math.max(a.w, a.h);
  const w = a.w * k, h = a.h * k;
  const B = mats[0];
  x.imageSmoothingEnabled = !a.pixel;
  // B 실루엣을 B 색 단색으로, A 뒤에 크게 · 비스듬히
  if (B.img) {
    const kb = (box * 1.02) / Math.max(B.img.w, B.img.h);
    const bw = B.img.w * kb, bh = B.img.h * kb;
    const sil = silhouette(B.img.img, bw * 2, bh * 2, B.col);
    x.save();
    x.translate(cx - box * 0.1, cy - box * 0.08);
    x.rotate(-0.28);
    x.globalAlpha = 0.42;
    x.drawImage(sil, -bw / 2, -bh / 2, bw, bh);
    x.restore();
  }
  // A 둘레에 B 색 테 + 옅은 빛
  const rr = Math.max(1, box * 0.022);
  const sil = silhouette(a.img, w * 2, h * 2, B.col);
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
  x.drawImage(a.img, cx - w / 2, cy - h / 2, w, h);
  // 재료 갈래 문양, 셋까지 (오른쪽 아래부터 왼쪽으로)
  const r = box * badgeK;
  mats.slice(0, 3).forEach((m, i) => badge(x, m.id, m.col, cx + box * 0.44 - i * r * 1.9, cy + box * 0.42, r));
}

// ---------- 판 받침 ----------
const BOARD = new Map<string, ThemeSprite>();
/**
 * 합친 몸 받침 그림. sprites = 테마 무기 그림 (c11Theme). 그림이 아직 안 읽혔거나 없으면 null (몸 그림 그대로).
 * 그림자 자리만큼 1.25 배 넓혀 몸은 0.8 크기
 */
export function fusedSprite(sprites: ReadonlyMap<string, ThemeSprite>, a: string, mats: readonly string[]): ThemeSprite | null {
  if (!mats.length) return null;
  const key = `${a}|${mats.join(',')}`;
  const got = BOARD.get(key);
  if (got) return got;
  const t = sprites.get(a);
  if (!t || !ready(t.img)) return null;
  const ms = mats.map((id) => {
    const s = sprites.get(id) ?? null;
    return { id, img: s && ready(s.img) ? s : null, col: keyColor(id, s && ready(s.img) ? s.img : null) };
  });
  if (ms.some((m, i) => i === 0 && !m.img && sprites.has(m.id))) return null; // B 그림이 아직 읽히는 중
  const W = t.w * 1.25, H = t.h * 1.25;
  const S = 2;
  const [c, x] = off(W * S, H * S);
  x.scale(S, S);
  compose(x, t, ms, W / 2, H / 2, Math.max(t.w, t.h), 0.17);
  const out: ThemeSprite = { ...t, img: c, w: W, h: H, pixel: false };
  BOARD.set(key, out);
  return out;
}

// ---------- 레벨 업 카드 ----------
const CARD_IMG = new Map<string, HTMLImageElement>();
function cardImg(id: string, src: string): HTMLImageElement {
  let img = CARD_IMG.get(id);
  if (!img) {
    img = new Image();
    img.src = src;
    CARD_IMG.set(id, img);
  }
  return img;
}

/**
 * 카드 그림 칸 (.pic .main, 76px) 에 넣을 ④ 그림. cards = 무기 id → 카드 컷 src, boardImg = 대표 색 뽑을 판 그림 (판과 같은 색).
 * 그림이 읽히면 그린다 (카드가 먼저 떠도 곧 채워짐)
 */
export function fusedCard(cards: ReadonlyMap<string, string>, boardImg: (id: string) => CanvasImageSource | null, a: string, mats: readonly string[], size = 76): HTMLCanvasElement | null {
  const aSrc = cards.get(a);
  if (!aSrc || !mats.length) return null;
  const S = 2;
  const [c, x] = off(size * S, size * S);
  const imgs = [a, ...mats].map((id) => (cards.has(id) ? cardImg(id, cards.get(id)!) : null));
  const draw = () => {
    const A = imgs[0]!;
    x.setTransform(S, 0, 0, S, 0, 0);
    x.clearRect(0, 0, size, size);
    const ms = mats.map((id, i) => {
      const im = imgs[i + 1];
      return { id, img: im && ready(im) ? { img: im, w: im.naturalWidth, h: im.naturalHeight } : null, col: keyColor(id, boardImg(id)) };
    });
    compose(x, { img: A, w: A.naturalWidth, h: A.naturalHeight }, ms, size / 2, size / 2, size * 0.8, 0.13);
  };
  Promise.all(imgs.map((im) => (im ? im.decode().catch(() => undefined) : undefined))).then(draw, draw);
  return c;
}
