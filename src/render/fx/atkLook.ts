import { ATK_ART, ATK_LOOK, WALL, type AtkShape, type SweepWall } from '../../data/atk-look';
import { atkImg, drawAtkWall } from './atkArt';
import { keyColor } from '../art/fuseArt';
import { mixHex, rgba } from '../palette';
import type { ThemeSprite } from '../themeSprites';
import { raw } from './weaponFx';

/**
 * 공격 모양 (data/atk-look.ts): 무기 그림 (받침 · 카드) 과 따로, 날아가고 걷는 몸 · 넓은 쓸기 벽을 그린다. 꼬리표 atklook.
 * 그림 자르기 · 모양 그리기는 한 번 만들어 둔다 (그림이 아직 안 읽혔으면 null → 부르는 쪽이 판 그림 그대로).
 */

const CACHE = new Map<string, ThemeSprite>();
const ART_SPR = new Map<string, ThemeSprite>();

function ready(img: CanvasImageSource): boolean {
  return !(img instanceof HTMLImageElement) || (img.complete && img.naturalWidth > 0);
}
function size(img: CanvasImageSource): [number, number] {
  if (img instanceof HTMLImageElement) return [img.naturalWidth, img.naturalHeight];
  const c = img as HTMLCanvasElement;
  return [c.width, c.height];
}
function canvas(w: number, h: number): [HTMLCanvasElement, CanvasRenderingContext2D] {
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(w));
  c.height = Math.max(1, Math.round(h));
  return [c, c.getContext('2d')!];
}

/** 무기 id 의 공격 몸 그림. 표에 없거나 그림이 아직 안 읽혔으면 null */
export function atkSprite(id: string, base: ThemeSprite): ThemeSprite | null {
  const look = ATK_LOOK[id];
  if (!look) return null;
  // 그림체로 구운 공격 몸이 있으면 그것 (원반 · 독침 · 지옥불 · 뱀)
  const art = ATK_ART[id] ? atkImg(ATK_ART[id]) : null;
  if (art && 'shape' in look) {
    let s = ART_SPR.get(id);
    if (!s) {
      s = { img: art.img, w: art.w, h: art.h, upright: look.shape !== 'disc', face: 1 };
      ART_SPR.set(id, s);
    }
    return s;
  }
  const got = CACHE.get(id);
  if (got) return got;
  if (!ready(base.img)) return null;
  let made: ThemeSprite;
  if ('crop' in look) {
    const [iw, ih] = size(base.img);
    const [x0, y0, x1, y1] = look.crop;
    const sw = (x1 - x0) * iw;
    const sh = (y1 - y0) * ih;
    const up = look.upright === undefined ? base.upright : look.upright;
    if (look.rot) {
      // 돌린 그림이 다 들어가는 정사각 (대각선)
      const a = (look.rot * Math.PI) / 180;
      const D = Math.hypot(sw, sh);
      const [c, x] = canvas(D, D);
      if (base.pixel) x.imageSmoothingEnabled = false;
      x.translate(D / 2, D / 2);
      x.rotate(a);
      x.drawImage(base.img, x0 * iw, y0 * ih, sw, sh, -sw / 2, -sh / 2, sw, sh);
      const k = base.w / iw;
      made = { ...base, upright: up, img: c, w: D * k, h: D * k };
    } else {
      const [c, x] = canvas(sw, sh);
      if (base.pixel) x.imageSmoothingEnabled = false;
      x.drawImage(base.img, x0 * iw, y0 * ih, sw, sh, 0, 0, c.width, c.height);
      // 비율은 판 그림 크기 (w · h) 기준으로 맞춘다 (drawThemeSprite 가 긴 변으로 크기를 정함)
      made = { ...base, upright: up, img: c, w: (x1 - x0) * base.w, h: (y1 - y0) * base.h };
    }
  } else {
    const col = keyColor(id, base.img);
    const [c, x] = canvas(96, 96);
    SHAPES[look.shape](x, col);
    made = { img: c, w: 96, h: 96, upright: look.shape !== 'disc', face: 1 };
  }
  CACHE.set(id, made);
  return made;
}

const INK = '#1d1712';

const SHAPES: Record<AtkShape, (x: CanvasRenderingContext2D, col: string) => void> = {
  /** 위에서 본 원반: 테두리 날 · 동심원 · 무늬 · 반짝임 (돌리면 도는 게 보이게 한쪽에 굵은 홈) */
  disc(x, col) {
    const c = 48;
    const R = 40;
    x.lineJoin = 'round';
    x.fillStyle = INK;
    x.beginPath();
    for (let i = 0; i < 24; i++) {
      const a = (i / 24) * Math.PI * 2;
      const r = i % 2 ? R + 3 : R + 6;
      x.lineTo(c + Math.cos(a) * r, c + Math.sin(a) * r);
    }
    x.closePath();
    x.fill();
    const g = x.createRadialGradient(c - 10, c - 12, 4, c, c, R);
    g.addColorStop(0, mixHex(col, '#ffffff', 0.55));
    g.addColorStop(0.6, col);
    g.addColorStop(1, mixHex(col, '#000000', 0.45));
    x.fillStyle = g;
    x.beginPath();
    x.arc(c, c, R, 0, Math.PI * 2);
    x.fill();
    x.strokeStyle = rgba(INK, 0.75);
    x.lineWidth = 2.5;
    for (const r of [R * 0.72, R * 0.42]) {
      x.beginPath();
      x.arc(c, c, r, 0, Math.PI * 2);
      x.stroke();
    }
    // 무늬 띠: 짧은 홈 여덟
    x.lineWidth = 3;
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2;
      x.beginPath();
      x.moveTo(c + Math.cos(a) * R * 0.78, c + Math.sin(a) * R * 0.78);
      x.lineTo(c + Math.cos(a) * R * 0.94, c + Math.sin(a) * R * 0.94);
      x.stroke();
    }
    // 도는 게 보이는 굵은 홈 하나 + 반짝임
    x.strokeStyle = rgba('#ffffff', 0.85);
    x.lineWidth = 4;
    x.beginPath();
    x.arc(c, c, R * 0.86, -0.5, 0.35);
    x.stroke();
    x.fillStyle = INK;
    x.beginPath();
    x.arc(c, c, R * 0.16, 0, Math.PI * 2);
    x.fill();
    x.fillStyle = mixHex(col, '#ffffff', 0.7);
    x.beginPath();
    x.arc(c, c, R * 0.07, 0, Math.PI * 2);
    x.fill();
  },
  /** 아래를 겨눈 독침: 깃 · 대 · 독 묻은 촉 (떨어질 때 세운 채) */
  needle(x, col) {
    const cx = 48;
    x.lineJoin = 'round';
    x.lineCap = 'round';
    // 깃
    x.fillStyle = mixHex(col, '#ffffff', 0.35);
    x.strokeStyle = INK;
    x.lineWidth = 3;
    for (const s of [-1, 1]) {
      x.beginPath();
      x.moveTo(cx, 10);
      x.lineTo(cx + s * 14, 4);
      x.lineTo(cx + s * 12, 30);
      x.lineTo(cx, 34);
      x.closePath();
      x.fill();
      x.stroke();
    }
    // 대
    x.strokeStyle = INK;
    x.lineWidth = 7;
    x.beginPath();
    x.moveTo(cx, 8);
    x.lineTo(cx, 70);
    x.stroke();
    x.strokeStyle = '#c9b48a';
    x.lineWidth = 3.5;
    x.stroke();
    // 촉 + 독 방울
    x.fillStyle = col;
    x.strokeStyle = INK;
    x.lineWidth = 3;
    x.beginPath();
    x.moveTo(cx - 9, 64);
    x.lineTo(cx + 9, 64);
    x.lineTo(cx, 92);
    x.closePath();
    x.fill();
    x.stroke();
    x.fillStyle = mixHex(col, '#ffffff', 0.6);
    x.beginPath();
    x.ellipse(cx - 2, 71, 2.5, 4, 0, 0, Math.PI * 2);
    x.fill();
  },
  /** 지옥불 덩이: 검은 숯 심 + 위로 날리는 불꽃 (떨어지는 쪽이 아래) */
  hellfire(x, col) {
    const cx = 48;
    const flame = (k: number, c0: string) => {
      x.fillStyle = c0;
      x.beginPath();
      x.moveTo(cx - 26 * k, 66);
      for (let i = 0; i <= 6; i++) {
        const t = i / 6;
        const px = cx + (t - 0.5) * 52 * k;
        const tip = i % 2 ? 4 + 22 * (1 - k) : 18 + 22 * (1 - k);
        x.quadraticCurveTo(px - 4 * k, 46, px, tip + Math.abs(t - 0.5) * 26);
      }
      x.quadraticCurveTo(cx + 30 * k, 62, cx + 26 * k, 66);
      x.arc(cx, 66, 26 * k, 0, Math.PI);
      x.fill();
    };
    flame(1, INK);
    flame(0.88, mixHex(col, '#ff5a1a', 0.5));
    flame(0.66, '#ffd84a');
    // 숯 심
    x.fillStyle = INK;
    x.beginPath();
    x.arc(cx, 70, 16, 0, Math.PI * 2);
    x.fill();
    x.strokeStyle = '#ff7a2a';
    x.lineWidth = 2.5;
    x.beginPath();
    x.moveTo(cx - 9, 66);
    x.lineTo(cx - 1, 72);
    x.lineTo(cx + 7, 64);
    x.moveTo(cx - 4, 78);
    x.lineTo(cx + 6, 76);
    x.stroke();
  },
  /** 옆으로 기는 뱀: 물결 몸 + 무늬 + 오른쪽을 보는 머리 */
  snake(x, col) {
    const pts: [number, number][] = [];
    for (let i = 0; i <= 28; i++) {
      const t = i / 28;
      pts.push([8 + t * 70, 52 + Math.sin(t * Math.PI * 2.2) * 14 * (0.4 + 0.6 * t)]);
    }
    x.lineCap = 'round';
    x.lineJoin = 'round';
    const body = (w: number, c0: string) => {
      x.strokeStyle = c0;
      x.lineWidth = w;
      x.beginPath();
      pts.forEach(([px, py], i) => (i ? x.lineTo(px, py) : x.moveTo(px, py)));
      x.stroke();
    };
    body(15, INK);
    body(10, col);
    // 등 무늬
    x.fillStyle = mixHex(col, '#000000', 0.45);
    for (let i = 3; i < pts.length - 2; i += 3) {
      x.beginPath();
      x.arc(pts[i][0], pts[i][1], 2.6, 0, Math.PI * 2);
      x.fill();
    }
    // 머리
    const [hx, hy] = pts[pts.length - 1];
    x.fillStyle = INK;
    x.beginPath();
    x.ellipse(hx + 7, hy, 13, 10, 0, 0, Math.PI * 2);
    x.fill();
    x.fillStyle = col;
    x.beginPath();
    x.ellipse(hx + 7, hy, 10, 7, 0, 0, Math.PI * 2);
    x.fill();
    x.fillStyle = '#ffe066';
    x.beginPath();
    x.arc(hx + 11, hy - 3, 2.2, 0, Math.PI * 2);
    x.fill();
    x.strokeStyle = '#d23a3a';
    x.lineWidth = 2;
    x.beginPath();
    x.moveTo(hx + 17, hy + 1);
    x.lineTo(hx + 24, hy + 1);
    x.lineTo(hx + 27, hy - 2);
    x.moveTo(hx + 24, hy + 1);
    x.lineTo(hx + 27, hy + 4);
    x.stroke();
  },
};

/**
 * 넓은 쓸기 벽: 화면 폭 전체를 덮는 물 · 눈 · 흙더미. front(x) = 앞머리 y (sim 판정과 같은 출렁임), 위로 쓸어 올라간다.
 * t = 나온 지 몇 초, col = 쓸기 띠 색 (물)
 */
export function drawSweepWall(ctx: CanvasRenderingContext2D, kind: SweepWall, W: number, front: (x: number) => number, t: number, col: string, id?: string): void {
  // 그림체로 구운 벽 조각이 있으면 그것을 잇는다 (fx/atkArt.ts)
  if (id && ATK_ART[id] && drawAtkWall(ctx, ATK_ART[id], W, front, t)) return;
  raw(() => {
    ctx.save();
    ctx.globalCompositeOperation = 'source-over';
    const rise = Math.min(1, t / 0.3);
    const depth = WALL.depth * (0.4 + 0.6 * rise);
    if (kind === 'water') water(ctx, W, front, t, col, depth, rise);
    else if (kind === 'snow') snow(ctx, W, front, t, depth, rise);
    else dirt(ctx, W, front, t, depth, rise);
    ctx.restore();
  });
}

function body(ctx: CanvasRenderingContext2D, W: number, front: (x: number) => number, depth: number, top: string, topA: number, bottom: string, botA: number): void {
  ctx.beginPath();
  for (let x = -10; x <= W + 10; x += 8) {
    const y = front(x);
    if (x === -10) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  const y0 = front(W / 2);
  ctx.lineTo(W + 10, y0 + depth + 30);
  ctx.lineTo(-10, y0 + depth + 30);
  ctx.closePath();
  const g = ctx.createLinearGradient(0, y0 - 6, 0, y0 + depth + 30);
  g.addColorStop(0, rgba(top, topA));
  g.addColorStop(0.55, rgba(bottom, botA));
  g.addColorStop(1, rgba(bottom, 0));
  ctx.fillStyle = g;
  ctx.fill();
}

/** 물 벽: 깊은 물 몸 + 앞으로 말리는 물마루 여럿 (갈퀴 거품) + 물보라 */
function water(ctx: CanvasRenderingContext2D, W: number, front: (x: number) => number, t: number, col: string, depth: number, rise: number): void {
  const deep = mixHex(col, '#0a2a5a', 0.55);
  body(ctx, W, front, depth, mixHex(col, '#ffffff', 0.15), 0.92, deep, 0.85);
  // 물결 줄무늬 (몸 안)
  ctx.strokeStyle = rgba('#ffffff', 0.35);
  ctx.lineWidth = 1.5;
  for (let k = 1; k <= 2; k++) {
    ctx.beginPath();
    for (let x = -10; x <= W + 10; x += 8) {
      const y = front(x) + depth * 0.32 * k + Math.sin(x / 23 + t * 5 + k) * 3;
      if (x === -10) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.stroke();
  }
  // 물마루: 앞(위)으로 말려 올라가는 혀 + 흰 갈퀴
  const step = WALL.crest;
  const off = (t * 26) % step;
  const h = 10 + 14 * rise;
  for (let cx = -step + off; cx < W + step; cx += step) {
    const y = front(cx);
    const wob = Math.sin(cx * 0.13 + t * 7) * 3;
    ctx.fillStyle = rgba(mixHex(col, '#ffffff', 0.1), 0.95);
    ctx.strokeStyle = rgba(deep, 0.9);
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(cx - step * 0.5, y + 4);
    ctx.quadraticCurveTo(cx - step * 0.2, y - h * 0.9, cx + step * 0.12, y - h - wob);
    ctx.quadraticCurveTo(cx + step * 0.3, y - h * 0.9 - wob, cx + step * 0.26, y - h * 0.45);
    ctx.quadraticCurveTo(cx + step * 0.14, y - h * 0.55, cx + step * 0.1, y - h * 0.3);
    ctx.quadraticCurveTo(cx + step * 0.3, y, cx + step * 0.5, y + 4);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    // 갈퀴 거품: 마루 끝에 흰 손가락
    ctx.fillStyle = '#ffffff';
    for (let i = 0; i < 4; i++) {
      const a = -0.4 + i * 0.45;
      const fx = cx + step * 0.12 + Math.cos(a) * 6;
      const fy = y - h - wob - 2 + Math.sin(a) * 4;
      ctx.beginPath();
      ctx.arc(fx, fy, 2.6 - i * 0.35, 0, Math.PI * 2);
      ctx.fill();
    }
  }
  // 앞머리 흰 거품 줄
  ctx.strokeStyle = rgba('#ffffff', 0.85);
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  for (let x = -10; x <= W + 10; x += 8) {
    const y = front(x) + 3;
    if (x === -10) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.stroke();
}

/** 눈 벽: 뭉게뭉게 눈더미 줄 + 구르는 눈덩이 + 푸른 그늘 */
function snow(ctx: CanvasRenderingContext2D, W: number, front: (x: number) => number, t: number, depth: number, rise: number): void {
  body(ctx, W, front, depth, '#f6fbff', 0.95, '#b9d4ec', 0.8);
  const step = 22;
  for (let i = 0, cx = -8; cx < W + 16; cx += step, i++) {
    const y = front(cx);
    const r = (9 + ((i * 7) % 5) * 1.6) * (0.6 + 0.4 * rise);
    ctx.fillStyle = '#9fbcd8';
    ctx.beginPath();
    ctx.arc(cx + 2, y + 3, r, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    ctx.arc(cx, y, r, 0, Math.PI * 2);
    ctx.fill();
  }
  // 앞서 구르는 눈덩이
  for (let i = 0; i < 5; i++) {
    const cx = ((i + 0.5) / 5) * W + Math.sin(i * 3.1) * 14;
    const y = front(cx) - 10 - (i % 2) * 6;
    const r = 7 + (i % 3) * 2;
    ctx.fillStyle = '#ffffff';
    ctx.strokeStyle = '#8fb0cf';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(cx, y, r, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    const a = t * 9 + i;
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(a) * r * 0.7, y + Math.sin(a) * r * 0.7);
    ctx.lineTo(cx - Math.cos(a) * r * 0.7, y - Math.sin(a) * r * 0.7);
    ctx.stroke();
  }
}

/** 흙더미 벽: 흙 · 돌 덩이 줄 (불도저가 민다) */
function dirt(ctx: CanvasRenderingContext2D, W: number, front: (x: number) => number, _t: number, depth: number, rise: number): void {
  body(ctx, W, front, depth * 0.7, '#9a7650', 0.95, '#5e4630', 0.75);
  const step = 18;
  for (let i = 0, cx = -6; cx < W + 12; cx += step, i++) {
    const y = front(cx);
    const r = (7 + ((i * 5) % 4) * 1.5) * (0.6 + 0.4 * rise);
    ctx.fillStyle = '#4a3624';
    ctx.beginPath();
    ctx.arc(cx + 1.5, y + 2.5, r, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = i % 3 === 0 ? '#8d8a82' : '#a07c54';
    ctx.beginPath();
    ctx.arc(cx, y, r, 0, Math.PI * 2);
    ctx.fill();
  }
}
