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
}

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
export function drawUnitShape(ctx: CanvasRenderingContext2D, emoji: string, walk: boolean, s: number, col: string, time: number, seed: number): void {
  const [body, hold] = LOOK[emoji] ?? (walk ? ['beast', null] : ['car', null]);
  const edge = shade(col, 0.42);
  const light = lift(col, 0.35);
  ctx.lineJoin = 'round';
  ctx.lineCap = 'round';
  ctx.lineWidth = Math.max(1, s * 0.06);
  ctx.strokeStyle = edge;
  // 바닥 그림자 (한 판 안의 모든 유닛이 같은 쪽)
  ctx.save();
  ctx.fillStyle = 'rgba(0,0,0,0.32)';
  ctx.beginPath();
  ctx.ellipse(s * 0.05, s * 0.08, s * (body === 'car' || body === 'beast' || body === 'rider' ? 0.5 : 0.36), s * 0.3, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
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
      const flap = 0.6 + 0.4 * Math.abs(Math.sin(time * 38 + seed));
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
      if (Math.sin(time * 22 + seed) > -0.2) {
        ctx.fillStyle = '#ffcf5a';
        ctx.beginPath();
        ctx.arc((hx + 0.17) * s, (hy - 0.19) * s, 0.05 * s, 0, Math.PI * 2);
        ctx.fill();
      }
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
