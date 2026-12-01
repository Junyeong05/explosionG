/**
 * 판 위를 걷고 달리는 것(소환수 · 돌격)을 간단한 도형으로 (12-01 유저: "병사들은 지금처럼 아이콘이나 정말 간단한 도형 모양에
 * 무기 있으면 그거 쥐어 주는 정도로. 움직일 때 통통 튀는 것도 좀 그렇다. 지금 테마랑 안 맞는 느낌").
 * 위에서 내려다본 납작한 도형 + 무기 색 몸 + 어두운 테두리, 쥔 무기는 어두운 쇠색. 렌더러에 units 를 주지 않으면 지금 그림 그대로.
 */
export interface UnitLook {
  /** 이모지 그림 대신 도형 몸 + 쥔 무기 */
  shape: boolean;
  /** 통통 튀기 · 좌우 흔들림 · 발 구르기 · 정령 뒤집기를 뺀다 (그림만. 판정 위치는 그대로) */
  smooth: boolean;
  /** 모든 유닛에 이 그림체 (비교용). 없으면 skins */
  skin?: Skin;
  /** 무기 id → 그림체 (테마마다). 없는 무기는 flat */
  skins?: Record<string, Skin>;
}

/**
 * 같은 도형에 입히는 그림체 (12-01 유저: "저런 느낌에서도 그림체를 다르게 표현하는 건 못 하나?").
 * 몸 모양은 그대로, 선 · 면 · 질감만: flat 평면 · ink 먹선 목판 · cel 셀 애니 · metal 금속 렌더 · pixel 픽셀 · etch 판화 해칭 · chalk 동굴벽화 숯 · paint 유화
 */
export type Skin = 'flat' | 'ink' | 'cel' | 'metal' | 'pixel' | 'etch' | 'chalk' | 'paint';
export const SKIN_NAME: Record<Skin, string> = {
  flat: '평면', ink: '먹선 목판', cel: '셀 애니', metal: '금속 렌더', pixel: '픽셀', etch: '판화 해칭', chalk: '동굴벽화 숯', paint: '유화',
};

type Body = 'person' | 'beast' | 'brute' | 'bot' | 'bird' | 'bug' | 'crab' | 'shell' | 'car' | 'bike' | 'rider';
type Hold = 'bomb' | 'fist' | 'flame' | 'claw' | 'lance' | 'horn' | 'gun' | null;

/** 이모지(유닛 그림 열쇠) → 몸 · 쥔 것. 없으면 걷는 것은 짐승, 달리는 것은 차 */
const LOOK: Record<string, [Body, Hold]> = {
  // 소환수
  '💂': ['person', 'bomb'], '👵': ['person', 'bomb'], '🧟': ['person', null],
  '🐑': ['beast', 'horn'], '🐖': ['beast', 'bomb'], '🐀': ['beast', null], '🐕': ['beast', null], '🐺': ['beast', null],
  '🐻': ['beast', null], '🦊': ['beast', 'flame'],
  '🐔': ['bird', 'bomb'], '🐝': ['bug', null],
  '🤖': ['bot', 'fist'], '🦘': ['bot', 'fist'], '🦍': ['brute', 'fist'],
  '🦀': ['crab', 'claw'], '🐢': ['shell', 'bomb'],
  // 돌격
  '🦖': ['beast', null], '🐄': ['beast', 'horn'], '🦏': ['beast', 'horn'], '🐘': ['beast', 'horn'], '🦣': ['beast', 'horn'],
  '🐅': ['beast', null], '🐎': ['beast', null], '🐗': ['beast', 'horn'], '🦈': ['beast', null], '🐧': ['bird', null],
  '🏇': ['rider', 'lance'], '🦄': ['rider', 'lance'],
  '🚜': ['car', null], '🚗': ['car', null], '🚌': ['car', null], '🚒': ['car', null], '🚑': ['car', null], '🛷': ['car', null],
  '🛺': ['car', null], '🚃': ['car', null], '🏍️': ['bike', null], '🛹': ['bike', null],
};

const STEEL = '#2a2d36';
const STEEL_EDGE = '#6b7080';

function shade(hex: string, k: number): string {
  if (hex[0] !== '#' || hex.length !== 7) return hex;
  const n = parseInt(hex.slice(1), 16);
  const ch = (sh: number) => Math.min(255, Math.round(((n >> sh) & 255) * k));
  return `#${((1 << 24) | (ch(16) << 16) | (ch(8) << 8) | ch(0)).toString(16).slice(1)}`;
}
function lift(hex: string, t: number): string {
  if (hex[0] !== '#' || hex.length !== 7) return hex;
  const n = parseInt(hex.slice(1), 16);
  const ch = (sh: number) => Math.round(((n >> sh) & 255) * (1 - t) + 255 * t);
  return `#${((1 << 24) | (ch(16) << 16) | (ch(8) << 8) | ch(0)).toString(16).slice(1)}`;
}

/** ctx 는 유닛 가운데로 옮겨지고 가는 쪽이 +x 가 되게 돌려진 상태. s = 크기(px), walk = 걷는 것(짐승 · 사람) 기본 */
/** 바닥 그림자 (한 판 안의 모든 유닛이 같은 쪽) */
export function drawUnitShadow(ctx: CanvasRenderingContext2D, emoji: string, walk: boolean, s: number): void {
  const [body] = LOOK[emoji] ?? (walk ? ['beast', null] : ['car', null]);
  ctx.save();
  ctx.fillStyle = 'rgba(0,0,0,0.32)';
  ctx.beginPath();
  ctx.ellipse(s * 0.05, s * 0.08, s * (body === 'car' || body === 'beast' || body === 'rider' ? 0.5 : 0.36), s * 0.3, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

export function drawUnitShape(ctx: CanvasRenderingContext2D, emoji: string, walk: boolean, s: number, col: string, time: number, seed: number, shadow = true): void {
  const [body, hold] = LOOK[emoji] ?? (walk ? ['beast', null] : ['car', null]);
  const edge = shade(col, 0.42);
  const light = lift(col, 0.35);
  ctx.lineJoin = 'round';
  ctx.lineCap = 'round';
  ctx.lineWidth = Math.max(1, s * 0.06);
  ctx.strokeStyle = edge;
  if (shadow) drawUnitShadow(ctx, emoji, walk, s);
  const ell = (x: number, y: number, rx: number, ry: number, fill: string, stroke = true) => {
    ctx.beginPath();
    ctx.ellipse(x * s, y * s, rx * s, ry * s, 0, 0, Math.PI * 2);
    ctx.fillStyle = fill;
    ctx.fill();
    if (stroke) ctx.stroke();
  };
  const rrect = (x: number, y: number, w: number, h: number, r: number, fill: string, stroke = true) => {
    ctx.beginPath();
    ctx.roundRect(x * s, y * s, w * s, h * s, r * s);
    ctx.fillStyle = fill;
    ctx.fill();
    if (stroke) ctx.stroke();
  };
  // 쥔 것의 자리 (몸 오른쪽 앞)
  let hx = 0.3;
  let hy = 0.3;
  switch (body) {
    case 'person':
      // 어깨 (옆으로 넓은 몸) + 배낭 쪽 어두운 등 + 머리
      ell(-0.02, 0, 0.24, 0.4, col);
      ctx.fillStyle = shade(col, 0.72);
      ctx.beginPath();
      ctx.ellipse(-0.14 * s, 0, 0.1 * s, 0.26 * s, 0, 0, Math.PI * 2);
      ctx.fill();
      ell(0.06, 0, 0.18, 0.18, light);
      hx = 0.26;
      hy = 0.32;
      break;
    case 'beast':
      // 다리 넷 · 꼬리 (몸 밑으로 살짝 보이게)
      ctx.fillStyle = edge;
      for (const [lx, ly] of [[0.18, -0.24], [0.18, 0.24], [-0.3, -0.22], [-0.3, 0.22]]) {
        ctx.beginPath();
        ctx.ellipse(lx * s, ly * s, 0.07 * s, 0.05 * s, 0, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.beginPath();
      ctx.moveTo(-0.5 * s, 0);
      ctx.lineTo(-0.66 * s, 0.05 * s);
      ctx.stroke();
      ell(-0.06, 0, 0.46, 0.24, col);
      // 등줄기 (몸 길이가 읽히게)
      ctx.strokeStyle = shade(col, 0.7);
      ctx.beginPath();
      ctx.moveTo(-0.36 * s, 0);
      ctx.lineTo(0.16 * s, 0);
      ctx.stroke();
      ctx.strokeStyle = edge;
      ell(0.38, 0, 0.17, 0.14, light);
      // 귀
      ctx.fillStyle = edge;
      for (const sd of [-1, 1]) {
        ctx.beginPath();
        ctx.moveTo(0.33 * s, sd * 0.08 * s);
        ctx.lineTo(0.26 * s, sd * 0.19 * s);
        ctx.lineTo(0.4 * s, sd * 0.12 * s);
        ctx.fill();
      }
      hx = 0.5;
      hy = 0;
      break;
    case 'brute':
      ell(-0.04, 0, 0.32, 0.4, col);
      ell(0.16, 0, 0.15, 0.15, light);
      hx = 0.24;
      hy = 0.4;
      break;
    case 'bot':
      rrect(-0.3, -0.32, 0.6, 0.64, 0.1, col);
      rrect(0.12, -0.2, 0.12, 0.4, 0.04, STEEL, false);
      ctx.fillStyle = lift(col, 0.6);
      ctx.fillRect(0.15 * s, -0.12 * s, 0.05 * s, 0.24 * s);
      hx = 0.26;
      hy = 0.36;
      break;
    case 'bird': {
      ctx.fillStyle = shade(col, 0.8);
      for (const sd of [-1, 1]) {
        ctx.beginPath();
        ctx.moveTo(0.1 * s, sd * 0.08 * s);
        ctx.lineTo(-0.22 * s, sd * 0.5 * s);
        ctx.lineTo(-0.12 * s, sd * 0.1 * s);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      }
      ell(0, 0, 0.26, 0.15, col);
      ctx.fillStyle = '#d9b44a';
      ctx.beginPath();
      ctx.moveTo(0.24 * s, -0.05 * s);
      ctx.lineTo(0.38 * s, 0);
      ctx.lineTo(0.24 * s, 0.05 * s);
      ctx.fill();
      hx = 0;
      hy = 0.22;
      break;
    }
    case 'bug': {
      const flap = 0.75 + 0.25 * Math.sin(time * 30 + seed);
      ctx.globalAlpha = 0.45;
      ell(-0.02, -0.15, 0.18, 0.1 * flap, '#e9eef5', false);
      ell(-0.02, 0.15, 0.18, 0.1 * flap, '#e9eef5', false);
      ctx.globalAlpha = 1;
      ell(0, 0, 0.24, 0.12, col);
      ctx.strokeStyle = edge;
      for (const x of [-0.1, 0.02]) {
        ctx.beginPath();
        ctx.moveTo(x * s, -0.11 * s);
        ctx.lineTo(x * s, 0.11 * s);
        ctx.stroke();
      }
      break;
    }
    case 'crab':
      ell(0, 0, 0.26, 0.38, col);
      ctx.beginPath();
      for (const sd of [-1, 1]) for (const k of [-0.12, 0.02]) {
        ctx.moveTo(k * s, sd * 0.36 * s);
        ctx.lineTo((k - 0.08) * s, sd * 0.5 * s);
      }
      ctx.stroke();
      hx = 0.32;
      hy = 0.3;
      break;
    case 'shell':
      ell(0.36, 0, 0.1, 0.09, light);
      ell(0, 0, 0.36, 0.34, col);
      ctx.beginPath();
      ctx.moveTo(-0.12 * s, -0.26 * s);
      ctx.lineTo(-0.12 * s, 0.26 * s);
      ctx.moveTo(0.12 * s, -0.26 * s);
      ctx.lineTo(0.12 * s, 0.26 * s);
      ctx.moveTo(-0.34 * s, 0);
      ctx.lineTo(0.34 * s, 0);
      ctx.stroke();
      hx = -0.02;
      hy = 0;
      break;
    case 'car':
      // 바퀴 → 차체 → 앞유리 → 지붕 → 전조등
      ctx.fillStyle = STEEL;
      for (const [x, y] of [[0.24, -0.29], [0.24, 0.21], [-0.38, -0.29], [-0.38, 0.21]]) ctx.fillRect(x * s, y * s, 0.16 * s, 0.08 * s);
      rrect(-0.46, -0.25, 0.92, 0.5, 0.1, col);
      rrect(0.08, -0.2, 0.16, 0.4, 0.05, '#1d2028', false);
      rrect(-0.26, -0.18, 0.32, 0.36, 0.06, light, false);
      ctx.fillStyle = '#f3ead2';
      ctx.fillRect(0.4 * s, -0.2 * s, 0.05 * s, 0.09 * s);
      ctx.fillRect(0.4 * s, 0.11 * s, 0.05 * s, 0.09 * s);
      break;
    case 'bike':
      rrect(-0.42, -0.08, 0.84, 0.16, 0.08, STEEL);
      ctx.strokeStyle = STEEL_EDGE;
      ctx.beginPath();
      ctx.moveTo(0.26 * s, -0.2 * s);
      ctx.lineTo(0.26 * s, 0.2 * s);
      ctx.stroke();
      ctx.strokeStyle = edge;
      ell(-0.02, 0, 0.18, 0.2, col);
      ell(0.04, 0, 0.12, 0.12, light);
      break;
    case 'rider':
      ell(-0.06, 0, 0.46, 0.22, shade(col, 0.75));
      ell(0.38, 0, 0.15, 0.11, shade(col, 0.9));
      ell(-0.06, 0, 0.18, 0.24, col);
      ell(-0.02, 0, 0.12, 0.12, light);
      hx = 0;
      hy = 0.22;
      break;
  }
  // 쥔 무기 (어두운 쇠색, 한 가지 결)
  ctx.lineWidth = Math.max(1, s * 0.05);
  ctx.strokeStyle = STEEL_EDGE;
  switch (hold) {
    case 'bomb': {
      ctx.beginPath();
      ctx.arc(hx * s, hy * s, 0.15 * s, 0, Math.PI * 2);
      ctx.fillStyle = STEEL;
      ctx.fill();
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo((hx + 0.08) * s, (hy - 0.1) * s);
      ctx.lineTo((hx + 0.16) * s, (hy - 0.18) * s);
      ctx.stroke();
      // 심지 불꽃: 깜빡이지 않고 크기만 살짝 (움찔거림 줄이기)
      ctx.fillStyle = '#ffcf5a';
      ctx.beginPath();
      ctx.arc((hx + 0.17) * s, (hy - 0.19) * s, (0.045 + 0.012 * Math.sin(time * 9 + seed)) * s, 0, Math.PI * 2);
      ctx.fill();
      break;
    }
    case 'fist':
      ctx.fillStyle = '#c9c4b8';
      ctx.beginPath();
      ctx.roundRect((hx - 0.08) * s, (hy - 0.08) * s, 0.17 * s, 0.17 * s, 0.04 * s);
      ctx.fill();
      ctx.stroke();
      break;
    case 'flame': {
      const f = 0.85 + 0.15 * Math.sin(time * 18 + seed);
      ctx.fillStyle = '#ff8a3c';
      ctx.beginPath();
      ctx.ellipse((hx + 0.06) * s, hy * s, 0.13 * s * f, 0.08 * s, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = '#ffd36b';
      ctx.beginPath();
      ctx.ellipse((hx + 0.04) * s, hy * s, 0.06 * s * f, 0.04 * s, 0, 0, Math.PI * 2);
      ctx.fill();
      break;
    }
    case 'claw':
      ctx.strokeStyle = shade(col, 0.42);
      ctx.lineWidth = Math.max(1.2, s * 0.08);
      for (const sd of [-1, 1]) {
        ctx.beginPath();
        ctx.arc(hx * s, sd * hy * s, 0.1 * s, -1.4, 1.4);
        ctx.stroke();
      }
      break;
    case 'lance':
      ctx.strokeStyle = '#d9d2c0';
      ctx.lineWidth = Math.max(1, s * 0.05);
      ctx.beginPath();
      ctx.moveTo(-0.1 * s, hy * s);
      ctx.lineTo(0.8 * s, hy * s);
      ctx.stroke();
      break;
    case 'horn':
      ctx.fillStyle = '#efe7d2';
      for (const sd of [-1, 1]) {
        ctx.beginPath();
        ctx.moveTo((hx - 0.04) * s, sd * 0.05 * s);
        ctx.lineTo((hx + 0.14) * s, sd * 0.11 * s);
        ctx.lineTo((hx - 0.02) * s, sd * 0.11 * s);
        ctx.closePath();
        ctx.fill();
      }
      break;
    case 'gun':
      ctx.fillStyle = STEEL;
      ctx.fillRect((hx - 0.1) * s, (hy - 0.04) * s, 0.5 * s, 0.08 * s);
      break;
  }
}

// ─── 그림체 (skin): 평면 도형을 한 번 그려 두고 선 · 면 · 질감만 바꾼다. (그림체 · 이모지 · 색 · 크기)마다 한 장, 가는 쪽 +x ───

/** 3배로 그려 두고 줄여 쓴다 */
const R = 3;
const skinCache = new Map<string, HTMLCanvasElement>();

function blank(w: number, h: number): [HTMLCanvasElement, CanvasRenderingContext2D] {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return [c, c.getContext('2d')!];
}
/** 모양을 r 만큼 넓힌 한 색 실루엣 */
function dilate(src: HTMLCanvasElement, r: number, col: string, n = 16): HTMLCanvasElement {
  const [c, g] = blank(src.width, src.height);
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    g.drawImage(src, Math.cos(a) * r, Math.sin(a) * r);
  }
  g.globalCompositeOperation = 'source-in';
  g.fillStyle = col;
  g.fillRect(0, 0, c.width, c.height);
  return c;
}
/** 고정 씨앗 난수 (그림이 매번 같게) */
function rand(seed: number): () => number {
  let x = seed | 0 || 1;
  return () => ((x = (x * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff);
}

/** 그림체를 입힌 유닛 한 장 (그림자 없이). 가운데가 유닛 가운데, 크기는 (w, h) / R */
export function skinnedUnit(emoji: string, walk: boolean, size: number, col: string, skin: Skin): HTMLCanvasElement {
  const s = Math.round(size);
  const key = `${skin}|${emoji}|${walk ? 1 : 0}|${col}|${s}`;
  let out = skinCache.get(key);
  if (out) return out;
  const W = Math.ceil(s * 1.9 * R);
  const [base, bg] = blank(W, W);
  bg.translate(W / 2, W / 2);
  bg.scale(R, R);
  drawUnitShape(bg, emoji, walk, s, col, 0.4, 1, false);
  const [c, g] = blank(W, W);
  const rnd = rand(s * 131 + col.length * 7 + emoji.charCodeAt(0));
  switch (skin) {
    case 'ink': {
      // 굵은 먹 윤곽 + 색판이 살짝 어긋남 (목판)
      g.drawImage(dilate(base, 2.3 * R, '#15120f'), 0, 0);
      g.globalCompositeOperation = 'source-atop';
      g.drawImage(base, 1.4 * R, 0.9 * R);
      // 종이 결: 밝은 얼룩 몇 점
      g.fillStyle = 'rgba(245, 236, 214, 0.35)';
      for (let i = 0; i < 6; i++) {
        g.beginPath();
        g.ellipse(rnd() * W, rnd() * W, (1 + rnd() * 2) * R, (0.5 + rnd()) * R, rnd() * 3, 0, Math.PI * 2);
        g.fill();
      }
      g.globalCompositeOperation = 'source-over';
      break;
    }
    case 'cel': {
      // 가는 남색 선 + 그림자 한 단(오른쪽 아래 반) + 흰 하이라이트
      g.drawImage(dilate(base, 1.1 * R, '#171a2c'), 0, 0);
      g.drawImage(base, 0, 0);
      g.globalCompositeOperation = 'source-atop';
      g.fillStyle = 'rgba(20, 16, 60, 0.45)';
      g.beginPath();
      g.moveTo(W, W * 0.3);
      g.lineTo(W, W);
      g.lineTo(W * 0.3, W);
      g.lineTo(W * 0.55, W * 0.55);
      g.closePath();
      g.fill();
      g.fillStyle = 'rgba(255,255,255,0.85)';
      g.beginPath();
      g.ellipse(W * 0.42, W * 0.42, s * 0.11 * R, s * 0.06 * R, -0.6, 0, Math.PI * 2);
      g.fill();
      break;
    }
    case 'metal':
    case 'paint': {
      // 선 없이 빛 그라데이션 (왼쪽 위 밝게 → 오른쪽 아래 어둡게) + 윗가장자리 반사광
      g.drawImage(base, 0, 0);
      g.globalCompositeOperation = 'source-atop';
      const gr = g.createLinearGradient(W * 0.25, W * 0.25, W * 0.75, W * 0.75);
      gr.addColorStop(0, skin === 'metal' ? 'rgba(255,255,255,0.7)' : 'rgba(255,226,170,0.5)');
      gr.addColorStop(0.45, 'rgba(255,255,255,0)');
      gr.addColorStop(1, 'rgba(0,0,0,0.65)');
      g.fillStyle = gr;
      g.fillRect(0, 0, W, W);
      if (skin === 'paint') {
        // 붓결: 비스듬한 반투명 획
        for (let i = 0; i < 14; i++) {
          g.strokeStyle = rnd() < 0.5 ? 'rgba(255,240,210,0.16)' : 'rgba(40,20,10,0.18)';
          g.lineWidth = (0.6 + rnd()) * R;
          const x = rnd() * W;
          const y = rnd() * W;
          g.beginPath();
          g.moveTo(x, y);
          g.lineTo(x + W * 0.25, y - W * 0.08);
          g.stroke();
        }
      }
      // 반사광: 실루엣에서 오른쪽 아래로 민 실루엣을 빼면 왼쪽 위 가장자리만 남는다
      const [rim, rg] = blank(W, W);
      rg.drawImage(dilate(base, 0, skin === 'metal' ? '#ffffff' : '#ffd9a0', 1), 0, 0);
      rg.globalCompositeOperation = 'destination-out';
      rg.drawImage(base, 1.6 * R, 1.6 * R);
      g.globalAlpha = 1;
      g.drawImage(rim, 0, 0);
      g.globalAlpha = 1;
      g.globalCompositeOperation = 'source-over';
      break;
    }
    case 'pixel': {
      // 크기/2.4 로 줄여 알파를 딱 자르고, 한 칸 검은 테두리, 다시 칸 그대로 키운다
      const k = 2.4 * R;
      const lw = Math.max(4, Math.round(W / k));
      const [lo, lg] = blank(lw, lw);
      lg.imageSmoothingEnabled = true;
      lg.drawImage(base, 0, 0, lw, lw);
      const d = lg.getImageData(0, 0, lw, lw);
      for (let i = 3; i < d.data.length; i += 4) d.data[i] = d.data[i] > 110 ? 255 : 0;
      lg.putImageData(d, 0, 0);
      const ol = dilate(lo, 1, '#0d0e14', 4);
      const [px, pg] = blank(lw, lw);
      pg.drawImage(ol, 0, 0);
      pg.drawImage(lo, 0, 0);
      g.imageSmoothingEnabled = false;
      g.drawImage(px, 0, 0, W, W);
      break;
    }
    case 'etch': {
      // 굵은 검은 선 + 어둡게 누른 몸 + 비스듬한 해칭
      g.drawImage(dilate(base, 1.2 * R, '#0e0d0c'), 0, 0);
      g.drawImage(base, 0, 0);
      g.globalCompositeOperation = 'source-atop';
      g.fillStyle = 'rgba(20, 14, 10, 0.25)';
      g.fillRect(0, 0, W, W);
      g.strokeStyle = 'rgba(12, 10, 8, 0.6)';
      g.lineWidth = 0.55 * R;
      for (let x = -W; x < W * 2; x += 2.3 * R) {
        g.beginPath();
        g.moveTo(x, 0);
        g.lineTo(x + W, W);
        g.stroke();
      }
      g.globalCompositeOperation = 'source-over';
      break;
    }
    case 'chalk': {
      // 숯 윤곽 · 황토로 바랜 몸 · 거친 가장자리 · 바위 결 구멍
      const ochre = dilate(base, 0, '#b77a45', 1);
      for (let i = 0; i < 5; i++) {
        g.globalAlpha = 0.5;
        g.drawImage(dilate(base, 0.9 * R, '#2b1d14', 8), (rnd() - 0.5) * 1.4 * R, (rnd() - 0.5) * 1.4 * R);
      }
      g.globalAlpha = 0.75;
      g.drawImage(base, 0, 0);
      g.globalAlpha = 0.55;
      g.drawImage(ochre, (rnd() - 0.5) * R, (rnd() - 0.5) * R);
      g.globalAlpha = 1;
      g.globalCompositeOperation = 'destination-out';
      g.fillStyle = '#000';
      for (let i = 0; i < 70; i++) {
        g.beginPath();
        g.arc(rnd() * W, rnd() * W, (0.3 + rnd() * 0.5) * R, 0, Math.PI * 2);
        g.fill();
      }
      g.globalCompositeOperation = 'source-over';
      break;
    }
    default:
      g.drawImage(base, 0, 0);
  }
  out = c;
  if (skinCache.size > 600) skinCache.clear();
  skinCache.set(key, out);
  return out;
}

/** 그림체 유닛 그리기: ctx 는 유닛 가운데로 옮겨지고 가는 쪽이 +x 로 돌려진 상태 */
export function drawSkinnedUnit(ctx: CanvasRenderingContext2D, emoji: string, walk: boolean, size: number, col: string, skin: Skin): void {
  drawUnitShadow(ctx, emoji, walk, size);
  const c = skinnedUnit(emoji, walk, size, col, skin);
  ctx.drawImage(c, -c.width / R / 2, -c.height / R / 2, c.width / R, c.height / R);
}

