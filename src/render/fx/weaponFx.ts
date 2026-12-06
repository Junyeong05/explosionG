import type { PatchFx, ZoneFx } from '../../data/fx-artfx';
import { WHEEL } from '../../data/fx-artfx';
import { rgba } from '../palette';
import { TOON } from './toon';
import { drawAtkPatch, drawAtkZone } from './atkArt';

/**
 * 무기별 연출 (12-06, data/fx-artfx.ts, 꼬리표 artfx): 그림과 공격 모양을 맞춘다. 그림만.
 * 불고리 = 테두리에 불꽃이 도는 빈 고리 · 전기장 = 안에서 튀는 번개 · 성역 = 빛기둥 + 도는 문양 · 독 포자밭 = 떠다니는 꽃가루
 * 타르 = 남는 검은 웅덩이 · 빙판 = 금 간 얼음판 · 눈밭 = 쌓인 눈 · 운명의 수레바퀴 = 무기 그림 바퀴가 돌다 멈춤.
 */

const TAU = Math.PI * 2;
/** 셀 판의 색 누르기 · 남색 테 갈고리 없이 (원소 색 그대로) */
export function raw(f: () => void): void {
  const m = TOON.mute;
  const i = TOON.ink;
  TOON.mute = TOON.ink = false;
  try {
    f();
  } finally {
    TOON.mute = m;
    TOON.ink = i;
  }
}
/** 정해진 씨앗으로 0~1 (프레임마다 같은 자리) */
const hash = (n: number) => {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
};

/** 장판 하나 그릴 때 넘기는 값: R = 지금 반경 · end = 사라지는 몫 (1 → 0) · id = 씨앗 */
export interface FxZone {
  x: number;
  y: number;
  R: number;
  end: number;
  id: number;
  t: number;
}

/** 불고리: 속은 비우고 (아주 옅게), 테두리 띠 + 위로 날름거리는 불꽃 */
export function drawFireRing(ctx: CanvasRenderingContext2D, z: FxZone): void {
  if (drawAtkZone(ctx, 'firering', z)) return;
  raw(() => drawFireRing0(ctx, z));
}
function drawFireRing0(ctx: CanvasRenderingContext2D, z: FxZone): void {
  const { x, y, R, end, id, t } = z;
  ctx.save();
  ctx.globalCompositeOperation = 'source-over';
  ctx.globalAlpha = 0.07 * end;
  ctx.fillStyle = '#ff7a2a';
  ctx.beginPath();
  ctx.arc(x, y, R, 0, TAU);
  ctx.fill();
  // 그을린 띠
  ctx.globalAlpha = 0.55 * end;
  ctx.strokeStyle = '#7a2a0c';
  ctx.lineWidth = Math.max(4, R * 0.16);
  ctx.beginPath();
  ctx.arc(x, y, R, 0, TAU);
  ctx.stroke();
  ctx.globalAlpha = 0.9 * end;
  ctx.strokeStyle = '#ff9a3c';
  ctx.lineWidth = Math.max(2, R * 0.06);
  ctx.stroke();
  // 불꽃: 고리를 따라 돌며 위로 (뒤쪽 → 앞쪽 순서로 그려 앞 불꽃이 위)
  const n = Math.max(10, Math.round((TAU * R) / 11));
  const fl: { px: number; py: number; h: number; w: number }[] = [];
  for (let i = 0; i < n; i++) {
    const th = (i / n) * TAU + t * 0.6;
    const flick = 0.6 + 0.4 * Math.sin(t * 11 + i * 2.3 + id) * Math.sin(t * 7.3 + i * 1.7);
    fl.push({ px: x + Math.cos(th) * R, py: y + Math.sin(th) * R, h: (9 + 9 * hash(i + id)) * (0.55 + 0.45 * flick) * Math.min(1, R / 40), w: 5 + 2 * hash(i * 3 + id) });
  }
  fl.sort((a, b) => a.py - b.py);
  for (const f of fl) {
    flame(ctx, f.px, f.py, f.w, f.h, '#ff5a1a', 0.9 * end);
    flame(ctx, f.px, f.py, f.w * 0.55, f.h * 0.6, '#ffd36b', end);
  }
  ctx.restore();
}

/** 밑이 둥글고 위가 뾰족한 불꽃 한 혀 */
function flame(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, col: string, a: number): void {
  ctx.globalAlpha = a;
  ctx.fillStyle = col;
  ctx.beginPath();
  ctx.moveTo(x - w, y);
  ctx.quadraticCurveTo(x - w * 0.9, y - h * 0.55, x, y - h);
  ctx.quadraticCurveTo(x + w * 0.9, y - h * 0.55, x + w, y);
  ctx.arc(x, y, w, 0, Math.PI);
  ctx.fill();
}

/** 장판 위에 얹는 것 (불고리 말고): 전기장 · 성역 · 독 포자밭 */
export function drawZoneOverlay(ctx: CanvasRenderingContext2D, kind: ZoneFx, z: FxZone): void {
  if (drawAtkZone(ctx, kind, z)) return;
  raw(() => drawZoneOverlay0(ctx, kind, z));
}
function drawZoneOverlay0(ctx: CanvasRenderingContext2D, kind: ZoneFx, z: FxZone): void {
  if (kind === 'electric') zap(ctx, z);
  else if (kind === 'holy') holy(ctx, z);
  else if (kind === 'spores') spores(ctx, z);
}

/** 전기장: 0.08초마다 바뀌는 지그재그 번개 서넛 + 튀는 불티 */
function zap(ctx: CanvasRenderingContext2D, z: FxZone): void {
  const { x, y, R, end, id, t } = z;
  const frame = Math.floor(t * 12);
  ctx.save();
  ctx.globalCompositeOperation = 'source-over';
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  const n = 2 + Math.min(3, Math.floor(R / 22));
  for (let b = 0; b < n; b++) {
    const s = frame * 13 + b * 7 + id * 3;
    if (hash(s) < 0.25) continue;
    const a0 = hash(s + 1) * TAU;
    const a1 = a0 + Math.PI * (0.6 + 0.8 * hash(s + 2));
    const r0 = R * (0.3 + 0.65 * hash(s + 3));
    const r1 = R * (0.3 + 0.65 * hash(s + 4));
    const x0 = x + Math.cos(a0) * r0;
    const y0 = y + Math.sin(a0) * r0;
    const x1 = x + Math.cos(a1) * r1;
    const y1 = y + Math.sin(a1) * r1;
    const pts: [number, number][] = [[x0, y0]];
    const seg = 6;
    const nx = -(y1 - y0);
    const ny = x1 - x0;
    const len = Math.hypot(nx, ny) || 1;
    for (let i = 1; i < seg; i++) {
      const k = i / seg;
      const off = (hash(s + 10 + i) - 0.5) * 0.35 * len;
      pts.push([x0 + (x1 - x0) * k + (nx / len) * off, y0 + (y1 - y0) * k + (ny / len) * off]);
    }
    pts.push([x1, y1]);
    const path = () => {
      ctx.beginPath();
      pts.forEach(([px, py], i) => (i ? ctx.lineTo(px, py) : ctx.moveTo(px, py)));
    };
    ctx.globalAlpha = 0.45 * end;
    ctx.strokeStyle = '#ffe14a';
    ctx.lineWidth = 4;
    path();
    ctx.stroke();
    ctx.globalAlpha = end;
    ctx.strokeStyle = '#fffbe0';
    ctx.lineWidth = 1.6;
    path();
    ctx.stroke();
  }
  // 불티
  ctx.fillStyle = '#fff3a0';
  for (let i = 0; i < 6; i++) {
    const s = frame * 5 + i * 11 + id;
    if (hash(s) < 0.4) continue;
    const a = hash(s + 1) * TAU;
    const r = R * Math.sqrt(hash(s + 2)) * 0.9;
    ctx.globalAlpha = end;
    ctx.fillRect(x + Math.cos(a) * r - 1.5, y + Math.sin(a) * r - 1.5, 3, 3);
  }
  ctx.restore();
}

/** 성역: 바닥에 천천히 도는 문양 고리 (눈금 여덟) + 솟는 빛기둥 */
function holy(ctx: CanvasRenderingContext2D, z: FxZone): void {
  const { x, y, R, end, id, t } = z;
  ctx.save();
  ctx.globalCompositeOperation = 'source-over';
  const rr = R * 0.82;
  ctx.globalAlpha = 0.75 * end;
  ctx.strokeStyle = '#fff0a8';
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  ctx.arc(x, y, rr, 0, TAU);
  ctx.stroke();
  const rot = t * 0.5 + id;
  for (let i = 0; i < 8; i++) {
    const a = rot + (i / 8) * TAU;
    const cx = x + Math.cos(a) * rr;
    const cy = y + Math.sin(a) * rr;
    // 작은 십자 (빛 문양)
    ctx.beginPath();
    ctx.moveTo(cx - 4, cy);
    ctx.lineTo(cx + 4, cy);
    ctx.moveTo(cx, cy - 5);
    ctx.lineTo(cx, cy + 5);
    ctx.stroke();
  }
  // 빛기둥: 자리마다 생겼다 사라짐 (위로 옅어지는 띠)
  const n = 3 + Math.min(3, Math.floor(R / 30));
  for (let i = 0; i < n; i++) {
    const ph = (t * 0.55 + i / n + hash(id + i) * 0.3) % 1;
    const a = hash(id * 7 + i) * TAU + Math.floor(t * 0.55 + i / n) * 2.4;
    const r = R * 0.75 * Math.sqrt(hash(id * 3 + i + Math.floor(t * 0.55 + i / n)));
    const px = x + Math.cos(a) * r;
    const py = y + Math.sin(a) * r;
    const h = 46 + R * 0.5;
    const al = Math.sin(Math.PI * ph) * end;
    const g = ctx.createLinearGradient(px, py, px, py - h);
    g.addColorStop(0, rgba('#fff7c8', 0.75 * al));
    g.addColorStop(1, rgba('#fff7c8', 0));
    ctx.globalAlpha = 1;
    ctx.fillStyle = g;
    ctx.fillRect(px - 4, py - h, 8, h);
    ctx.fillStyle = rgba('#ffffff', 0.9 * al);
    ctx.fillRect(px - 1, py - h * 0.8, 2, h * 0.8);
  }
  ctx.restore();
}

/** 독 포자밭: 꽃잎 · 포자가 맴돌며 떠오른다 */
function spores(ctx: CanvasRenderingContext2D, z: FxZone): void {
  const { x, y, R, end, id, t } = z;
  ctx.save();
  ctx.globalCompositeOperation = 'source-over';
  const n = 6 + Math.min(6, Math.floor(R / 12));
  for (let i = 0; i < n; i++) {
    const ph = (t * 0.45 + i / n + hash(id + i)) % 1;
    const a = hash(id * 5 + i) * TAU + t * 0.8;
    const r = R * (0.2 + 0.7 * hash(i * 9 + id));
    const px = x + Math.cos(a) * r;
    const py = y + Math.sin(a) * r * 0.8 - ph * 22;
    ctx.globalAlpha = Math.sin(Math.PI * ph) * end;
    if (i % 2) {
      ctx.fillStyle = '#ff9ad5';
      ctx.beginPath();
      ctx.ellipse(px, py, 3.5, 2, a * 2 + t * 3, 0, TAU);
      ctx.fill();
    } else {
      ctx.fillStyle = '#c6f07a';
      ctx.beginPath();
      ctx.arc(px, py, 1.8, 0, TAU);
      ctx.fill();
    }
  }
  ctx.restore();
}

/** 바닥 자국 (타르 · 빙판 · 눈밭): k = 지난 몫 0 → 1, id = 씨앗 */
export function drawPatch(ctx: CanvasRenderingContext2D, kind: PatchFx, x: number, y: number, r: number, age: number, ttl: number, id: number, t: number): void {
  if (drawAtkPatch(ctx, kind, x, y, r, age, ttl, id)) return;
  raw(() => drawPatch0(ctx, kind, x, y, r, age, ttl, id, t));
}
function drawPatch0(ctx: CanvasRenderingContext2D, kind: PatchFx, x: number, y: number, r: number, age: number, ttl: number, id: number, t: number): void {
  const grow = Math.min(1, age / 0.18);
  const end = Math.min(1, (ttl - age) / 0.35);
  if (end <= 0) return;
  const R = r * (0.55 + 0.45 * grow);
  ctx.save();
  ctx.globalCompositeOperation = 'source-over';
  const blob = (rr: number, wob: number) => {
    ctx.beginPath();
    for (let i = 0; i <= 28; i++) {
      const th = (i / 28) * TAU;
      const q = rr * (1 + wob * (Math.sin(th * 3 + id) * 0.6 + Math.sin(th * 5 + id * 2.1) * 0.4));
      if (i === 0) ctx.moveTo(x + Math.cos(th) * q, y + Math.sin(th) * q * 0.82);
      else ctx.lineTo(x + Math.cos(th) * q, y + Math.sin(th) * q * 0.82);
    }
    ctx.closePath();
  };
  if (kind === 'tar') {
    // 번들거리는 검은 웅덩이 + 터지는 거품
    ctx.globalAlpha = 0.82 * end;
    ctx.fillStyle = '#16121c';
    blob(R, 0.1);
    ctx.fill();
    ctx.strokeStyle = '#4a4250';
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.globalAlpha = 0.3 * end;
    ctx.strokeStyle = '#d8d0e8';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.ellipse(x - R * 0.2, y - R * 0.22, R * 0.45, R * 0.18, -0.2, Math.PI * 1.1, Math.PI * 1.7);
    ctx.stroke();
    for (let i = 0; i < 4; i++) {
      const ph = (t * 0.9 + i / 4 + hash(id + i)) % 1;
      const a = hash(id * 3 + i + Math.floor(t * 0.9 + i / 4)) * TAU;
      const rr = R * 0.6 * Math.sqrt(hash(id + i * 7 + Math.floor(t * 0.9 + i / 4)));
      ctx.globalAlpha = (1 - ph) * 0.8 * end;
      ctx.strokeStyle = '#6a6074';
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.arc(x + Math.cos(a) * rr, y + Math.sin(a) * rr * 0.8, 1.5 + ph * 4, 0, TAU);
      ctx.stroke();
    }
  } else if (kind === 'ice') {
    // 얼음판: 옅은 하늘빛 + 가운데서 뻗는 금 + 반짝임
    ctx.globalAlpha = 0.42 * end;
    ctx.fillStyle = '#bfefff';
    blob(R, 0.05);
    ctx.fill();
    ctx.globalAlpha = 0.9 * end;
    ctx.strokeStyle = '#effcff';
    ctx.lineWidth = 1.6;
    ctx.stroke();
    ctx.lineWidth = 1.1;
    ctx.beginPath();
    for (let i = 0; i < 6; i++) {
      let a = (i / 6) * TAU + hash(id + i) * 0.8;
      let px = x;
      let py = y;
      const L = R * (0.55 + 0.35 * hash(id * 2 + i)) * grow;
      ctx.moveTo(px, py);
      for (let s = 1; s <= 3; s++) {
        a += (hash(id + i * 5 + s) - 0.5) * 0.7;
        px = x + Math.cos(a) * (L * s) / 3;
        py = y + (Math.sin(a) * (L * s) / 3) * 0.82;
        ctx.lineTo(px, py);
      }
    }
    ctx.stroke();
    for (let i = 0; i < 3; i++) {
      const ph = (t * 1.3 + i / 3 + hash(id * 9 + i)) % 1;
      const a = hash(id + i * 13 + Math.floor(t * 1.3 + i / 3)) * TAU;
      const rr = R * 0.7 * hash(id * 4 + i + Math.floor(t * 1.3 + i / 3));
      const s = 4 * Math.sin(Math.PI * ph);
      const px = x + Math.cos(a) * rr;
      const py = y + Math.sin(a) * rr * 0.82;
      ctx.globalAlpha = end;
      ctx.strokeStyle = '#ffffff';
      ctx.beginPath();
      ctx.moveTo(px - s, py);
      ctx.lineTo(px + s, py);
      ctx.moveTo(px, py - s);
      ctx.lineTo(px, py + s);
      ctx.stroke();
    }
  } else {
    // 눈밭: 몽글한 눈 더미 (그늘 → 흰 덩이) + 내리는 눈송이
    const lumps = 5 + Math.min(4, Math.floor(r / 16));
    for (const [col, dy, al] of [['#9fb2cc', 2.5, 0.55], ['#f4f8ff', 0, 0.85]] as const) {
      ctx.globalAlpha = al * end;
      ctx.fillStyle = col;
      ctx.beginPath();
      ctx.ellipse(x, y + dy, R * 0.72, R * 0.5, 0, 0, TAU);
      for (let i = 0; i < lumps; i++) {
        const a = (i / lumps) * TAU + hash(id + i);
        const rr = R * (0.45 + 0.2 * hash(id * 3 + i));
        const s = R * (0.22 + 0.12 * hash(id * 5 + i));
        ctx.moveTo(x + Math.cos(a) * rr + s, y + Math.sin(a) * rr * 0.75 + dy);
        ctx.arc(x + Math.cos(a) * rr, y + Math.sin(a) * rr * 0.75 + dy, s, 0, TAU);
      }
      ctx.fill();
    }
    ctx.fillStyle = '#ffffff';
    for (let i = 0; i < 7; i++) {
      const ph = (t * 0.7 + i / 7 + hash(id + i * 3)) % 1;
      const px = x + (hash(id * 11 + i) - 0.5) * R * 1.6 + Math.sin(t * 2 + i) * 4;
      const py = y - R * 0.9 + ph * R * 1.2;
      ctx.globalAlpha = Math.sin(Math.PI * ph) * end;
      ctx.beginPath();
      ctx.arc(px, py, 1.8, 0, TAU);
      ctx.fill();
    }
  }
  ctx.restore();
}

/** 운명의 수레바퀴: 돌던 각도 (WHEEL.spin 초에 천천히 멈춤) */
export function wheelAngle(t: number, seed: number): number {
  const k = Math.min(1, t / WHEEL.spin);
  return seed + WHEEL.turns * TAU * (1 - (1 - k) ** 3);
}

/** 수레바퀴 바탕 (그림 없을 때): 색 칸 여덟 + 바퀴살 */
export function drawWheelPlain(ctx: CanvasRenderingContext2D, x: number, y: number, s: number, rot: number): void {
  const cols = ['#d94a4a', '#f2c14e', '#3d8bd9', '#4fb36a', '#9b5de5', '#f28c38', '#2ec4b6', '#e05fa0'];
  ctx.save();
  ctx.globalCompositeOperation = 'source-over';
  ctx.translate(x, y);
  ctx.rotate(rot);
  const R = s / 2;
  cols.forEach((c, i) => {
    ctx.fillStyle = c;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.arc(0, 0, R, (i / 8) * TAU, ((i + 1) / 8) * TAU);
    ctx.closePath();
    ctx.fill();
  });
  ctx.strokeStyle = '#2a1a10';
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.arc(0, 0, R, 0, TAU);
  ctx.stroke();
  ctx.fillStyle = '#f2c14e';
  ctx.beginPath();
  ctx.arc(0, 0, R * 0.14, 0, TAU);
  ctx.fill();
  ctx.restore();
}

/** 수레바퀴 위 바늘 (멈춘 자리를 가리킨다) */
export function drawWheelPin(ctx: CanvasRenderingContext2D, x: number, y: number, s: number, bob: number): void {
  const top = y - s / 2 - 4 + bob;
  ctx.save();
  ctx.globalCompositeOperation = 'source-over';
  ctx.fillStyle = '#ffd36b';
  ctx.strokeStyle = '#3a2410';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(x - 9, top - 14);
  ctx.lineTo(x + 9, top - 14);
  ctx.lineTo(x, top + 4);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.restore();
}
