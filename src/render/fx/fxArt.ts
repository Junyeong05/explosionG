import { C11_FX } from '../art/c11fx';

/**
 * 그림체마다 구운 공통 연출 (12-07, 유저: "그것도 구워"): 탄 · 광선 · 폭발 · 연기 · 충격 고리. 꼬리표 fxart.
 * 디자인 브랜치 samples_<그림체>.py 의 fx_<종류>_<그림체> 를 무기 카드와 같은 키트로 구운 것 (tools/art/gen-c11-atk.py → art/c11fx.ts).
 * 무기 (또는 연쇄를 시작한 무기) 의 그림체 그림으로 그린다. 그림이 없거나 안 읽혔으면 null → 예전 도형 그대로.
 */

export type FxKind = 'shot' | 'beam' | 'boom' | 'smoke' | 'ring';

/** Renderer 가 그릴 때마다 정한다: 그림 c11 판이고 고치기 전 (fxart) 이 아니면 켬 */
export const FX_ART = { on: false };

export interface FxImg {
  img: HTMLImageElement;
  w: number;
  h: number;
}
const SRC = new Map(C11_FX.map((a) => [`${a.id}:${a.style}`, a]));
const IMGS = new Map<string, FxImg>();

/** 그림체 style 의 구운 연출 (켜져 있고 읽혔을 때만) */
export function fxImg(kind: FxKind, style: string | null | undefined): FxImg | null {
  if (!FX_ART.on || !style) return null;
  const key = `${kind}:${style}`;
  let got = IMGS.get(key);
  if (!got) {
    const a = SRC.get(key);
    if (!a || typeof Image === 'undefined') return null;
    const img = new Image();
    img.src = a.src;
    got = { img, w: a.w, h: a.h };
    IMGS.set(key, got);
  }
  return got.img.complete && got.img.naturalWidth > 0 ? got : null;
}

/** 긴 변 = size, (x, y) 가운데, rot 라디안 */
export function fxPut(ctx: CanvasRenderingContext2D, a: FxImg, x: number, y: number, size: number, rot = 0, alpha = 1): void {
  const k = size / Math.max(a.w, a.h);
  const w = a.w * k;
  const h = a.h * k;
  ctx.save();
  ctx.globalCompositeOperation = 'source-over';
  ctx.translate(x, y);
  if (rot) ctx.rotate(rot);
  ctx.globalAlpha *= alpha;
  ctx.drawImage(a.img, -w / 2, -h / 2, w, h);
  ctx.restore();
}

/** 광선: 토막을 (x0,y0) → (x1,y1) 로 두께 thick 만큼 이어 붙인다 (토막 길이 = 두께 × 그림 비율) */
export function fxBeam(ctx: CanvasRenderingContext2D, a: FxImg, x0: number, y0: number, x1: number, y1: number, thick: number, alpha: number, scroll = 0): void {
  const len = Math.hypot(x1 - x0, y1 - y0);
  if (len < 1) return;
  const seg = thick * (a.w / a.h);
  ctx.save();
  ctx.globalCompositeOperation = 'source-over';
  ctx.translate(x0, y0);
  ctx.rotate(Math.atan2(y1 - y0, x1 - x0));
  ctx.globalAlpha *= alpha;
  ctx.beginPath();
  ctx.rect(0, -thick, len, thick * 2);
  ctx.clip();
  const off = -((scroll % 1) + 1) * seg;
  for (let x = off; x < len; x += seg * 0.92) ctx.drawImage(a.img, x, -thick / 2, seg, thick);
  ctx.restore();
}

interface Boom {
  x: number;
  y: number;
  r: number;
  t: number;
  life: number;
  style: string;
  rot: number;
  n: number;
  ang: number;
}
interface Ring {
  x: number;
  y: number;
  r0: number;
  r1: number;
  t: number;
  life: number;
  style: string;
  rot: number;
}

/**
 * 구운 폭발 · 충격 고리 (Renderer.onExplosion 이 그림 있을 때 Puffs · Rings 대신 넣는다).
 * 폭발: 0.13 동안 튀어 커졌다 (살짝 넘침) 자리 잡고, 0.42 부터 꺼지며 연기 덩이 셋 넷이 바깥 · 위로 흩어진다 (예전 셀 송이와 같은 박자)
 */
export class FxArtLayer {
  private booms: Boom[] = [];
  private rings: Ring[] = [];

  boom(x: number, y: number, r: number, life: number, style: string, n: number): void {
    if (this.booms.length > 160) this.booms.shift();
    this.booms.push({ x, y, r, t: 0, life, style, rot: (Math.random() - 0.5) * 0.6, n: Math.max(3, Math.min(5, n)), ang: Math.random() * Math.PI * 2 });
  }
  ring(x: number, y: number, r0: number, r1: number, life: number, style: string): void {
    if (this.rings.length > 120) this.rings.shift();
    this.rings.push({ x, y, r0, r1, t: 0, life, style, rot: Math.random() * Math.PI * 2 });
  }
  update(dt: number): void {
    for (const b of this.booms) b.t += dt;
    for (const r of this.rings) r.t += dt;
    this.booms = this.booms.filter((b) => b.t < b.life);
    this.rings = this.rings.filter((r) => r.t < r.life);
  }
  clear(): void {
    this.booms = [];
    this.rings = [];
  }
  draw(ctx: CanvasRenderingContext2D): void {
    ctx.save();
    ctx.globalCompositeOperation = 'source-over';
    for (const r of this.rings) {
      const a = fxImg('ring', r.style);
      if (!a) continue;
      const k = r.t / r.life;
      const e = 1 - (1 - k) * (1 - k);
      const R = r.r0 + (r.r1 - r.r0) * e;
      fxPut(ctx, a, r.x, r.y, R * 2, r.rot, k < 0.5 ? 1 : 1 - (k - 0.5) / 0.5);
    }
    for (const b of this.booms) {
      const k = b.t / b.life;
      const boom = fxImg('boom', b.style);
      const smoke = fxImg('smoke', b.style);
      if (k < 0.6 && boom) {
        const u = Math.min(1, k / 0.13);
        const s = u < 1 ? 0.35 + 0.8 * (1 - (1 - u) ** 3) : 1.15 - 0.15 * Math.min(1, (k - 0.13) / 0.12);
        const al = k < 0.42 ? 1 : 1 - (k - 0.42) / 0.18;
        fxPut(ctx, boom, b.x, b.y, b.r * 2.4 * s, b.rot, al);
      }
      if (k >= 0.38 && smoke) {
        const q = (k - 0.38) / 0.62;
        const e = 1 - (1 - q) ** 3;
        const al = q < 0.45 ? 1 : q < 0.75 ? 0.62 : 0.3;
        for (let i = 0; i < b.n; i++) {
          const g = b.ang + (i / b.n) * Math.PI * 2;
          const d = b.r * (0.35 + 0.8 * e);
          const sz = b.r * 1.1 * (0.85 - 0.55 * q);
          if (sz < 2) continue;
          fxPut(ctx, smoke, b.x + Math.cos(g) * d, b.y + Math.sin(g) * d - b.r * 0.4 * e, sz, g, al);
        }
      }
    }
    ctx.restore();
  }
}
