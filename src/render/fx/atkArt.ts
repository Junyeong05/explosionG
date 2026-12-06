import type { PatchFx, ZoneFx } from '../../data/fx-artfx';
import { C11_ATK } from '../art/c11atk';
import { rgba } from '../palette';

/**
 * 그림체로 구운 공격 조각 (12-07, 유저: "그림체 정한 게 전혀 반영 안 된 느낌"). 꼬리표 atkart.
 * 디자인 브랜치 samples_<그림체>.py 의 atk_* 모델을 무기 카드와 같은 키트로 구운 것 (tools/art/gen-c11-atk.py → art/c11atk.ts).
 * 벽 조각 (해일 · 홍수 · 눈사태 · 흙더미) · 날아가는 몸 (원반 · 독침 · 지옥불 · 뱀) · 장판 (불고리 · 번개 · 장미창 · 독꽃) · 바닥 자국 (타르 · 얼음 · 눈밭).
 * 그림이 없거나 아직 안 읽혔으면 false / null → 부르는 쪽이 벡터 모양 그대로 (atkLook.ts · weaponFx.ts).
 */

/** Renderer 가 그릴 때마다 정한다: 그림 c11 판이고 고치기 전 (atkart) 이 아니면 켬 */
export const ATK_ART = { on: false };

export interface AtkImg {
  img: HTMLImageElement;
  w: number;
  h: number;
}
const SRC = new Map(C11_ATK.map((a) => [a.id, a]));
const IMGS = new Map<string, AtkImg>();

/** 구운 공격 조각 (켜져 있고 읽혔을 때만) */
export function atkImg(id: string): AtkImg | null {
  if (!ATK_ART.on) return null;
  let got = IMGS.get(id);
  if (!got) {
    const a = SRC.get(id);
    if (!a || typeof Image === 'undefined') return null;
    const img = new Image();
    img.src = a.src;
    got = { img, w: a.w, h: a.h };
    IMGS.set(id, got);
  }
  return got.img.complete && got.img.naturalWidth > 0 ? got : null;
}

/** 긴 변 = size 로, (x, y) 가운데에 (rot 라디안) */
function put(ctx: CanvasRenderingContext2D, a: AtkImg, x: number, y: number, size: number, rot = 0, alpha = 1, ax = 0.5, ay = 0.5): void {
  const k = size / Math.max(a.w, a.h);
  const w = a.w * k;
  const h = a.h * k;
  ctx.save();
  ctx.translate(x, y);
  if (rot) ctx.rotate(rot);
  ctx.globalAlpha *= alpha;
  ctx.drawImage(a.img, -w * ax, -h * ay, w, h);
  ctx.restore();
}

/** 그림 안 한 줄 띠의 평균 색 (벽 몸 색) */
const BAND = new Map<string, string>();
function bandColor(id: string, a: AtkImg, y0: number, y1: number): string {
  const key = `${id}:${y0}`;
  const got = BAND.get(key);
  if (got) return got;
  const c = document.createElement('canvas');
  c.width = 24;
  c.height = 24;
  const x = c.getContext('2d', { willReadFrequently: true })!;
  x.drawImage(a.img, 0, a.img.naturalHeight * y0, a.img.naturalWidth, a.img.naturalHeight * (y1 - y0), 0, 0, 24, 24);
  const d = x.getImageData(0, 0, 24, 24).data;
  let r = 0, g = 0, b = 0, n = 0;
  for (let i = 0; i < d.length; i += 4) {
    if (d[i + 3] < 200) continue;
    r += d[i]; g += d[i + 1]; b += d[i + 2]; n++;
  }
  const hex = (v: number) => Math.round(v / Math.max(1, n)).toString(16).padStart(2, '0');
  const col = n ? `#${hex(r)}${hex(g)}${hex(b)}` : '#3a5a8a';
  BAND.set(key, col);
  return col;
}

/** 시드 난수 0~1 */
function rnd(seed: number): number {
  const s = Math.sin(seed * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
}

/**
 * 넓은 쓸기 벽: 구운 조각을 화면 가로로 겹쳐 잇는다 (뒷줄은 작고 어둡게, 앞줄은 앞머리에). 아래로 조각 몸 색 띠.
 * front(x) = 앞머리 y. 그림이 없으면 false
 */
export function drawAtkWall(ctx: CanvasRenderingContext2D, id: string, W: number, front: (x: number) => number, t: number): boolean {
  const a = atkImg(id);
  if (!a) return false;
  const rise = Math.min(1, t / 0.3);
  const step = 40;
  const tw = 60 * (0.75 + 0.25 * rise);
  const th = tw * (a.h / a.w);
  const body = bandColor(id, a, 0.72, 0.98);
  ctx.save();
  ctx.globalCompositeOperation = 'source-over';
  // 몸: 조각 아래 1/3 높이부터 아래로 몸 색이 옅어짐
  const y0 = front(W / 2) + th * 0.1;
  const depth = 16 + 14 * rise;
  ctx.beginPath();
  for (let x = -10; x <= W + 10; x += 8) {
    const y = front(x) + th * 0.1;
    if (x === -10) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.lineTo(W + 10, y0 + depth);
  ctx.lineTo(-10, y0 + depth);
  ctx.closePath();
  const g = ctx.createLinearGradient(0, y0, 0, y0 + depth);
  g.addColorStop(0, rgba(body, 0.7));
  g.addColorStop(1, rgba(body, 0));
  ctx.fillStyle = g;
  ctx.fill();
  // 뒷줄 (반 칸 어긋나 조금 뒤 · 작게 · 어둡게) → 앞줄
  const drift = (t * 18) % step;
  for (const row of [1, 0]) {
    const sc = row ? 0.8 : 1;
    const off = row ? step / 2 : 0;
    for (let cx = -step + drift + off; cx < W + step; cx += step) {
      const bob = Math.sin(cx * 0.11 + t * 6 + row) * 2;
      const y = front(cx) + (row ? 8 : 0) + bob;
      // 조각 밑변이 앞머리 조금 아래 (몸과 이어지게)
      put(ctx, a, cx, y + th * sc * 0.15, tw * sc, 0, row ? 0.75 : 1, 0.5, 0.85);
    }
  }
  ctx.restore();
  return true;
}

/** 장판 위 구운 조각. 그림이 없으면 false (예전 벡터) */
export function drawAtkZone(ctx: CanvasRenderingContext2D, kind: ZoneFx, z: { x: number; y: number; R: number; end: number; id: number; t: number }): boolean {
  const id = kind === 'firering' ? 'atk_firering' : kind === 'electric' ? 'atk_electric' : kind === 'holy' ? 'atk_holy' : 'atk_flowers';
  const a = atkImg(id);
  if (!a) return false;
  const { x, y, R, end, t } = z;
  ctx.save();
  ctx.globalCompositeOperation = 'source-over';
  ctx.globalAlpha = end;
  if (kind === 'firering') {
    // 원 둘레에 불꽃 혀 (끝이 바깥), 천천히 돌며 일렁
    const n = Math.max(8, Math.min(16, Math.round((R * 2 * Math.PI) / 22)));
    const sz = Math.max(16, Math.min(34, R * 0.42));
    for (let i = 0; i < n; i++) {
      const ang = (i / n) * Math.PI * 2 + t * 0.4;
      const fl = 0.85 + 0.15 * Math.sin(t * 11 + i * 1.7);
      put(ctx, a, x + Math.cos(ang) * R, y + Math.sin(ang) * R, sz * fl, ang + Math.PI / 2, 1, 0.5, 0.85);
    }
  } else if (kind === 'electric') {
    // 번개 줄기 몇 개가 자리를 바꿔 가며 번쩍
    const tick = Math.floor(t * 12);
    const n = 2 + Math.min(3, Math.floor(R / 26));
    for (let i = 0; i < n; i++) {
      const s = z.id * 31 + tick * 7 + i * 13;
      if (rnd(s + 5) < 0.25) continue;
      const ang = rnd(s) * Math.PI * 2;
      const rr = R * 0.75 * Math.sqrt(rnd(s + 1));
      put(ctx, a, x + Math.cos(ang) * rr, y + Math.sin(ang) * rr, R * (0.45 + 0.3 * rnd(s + 2)), (rnd(s + 3) - 0.5) * 0.9, 0.85 + 0.15 * rnd(s + 4));
    }
  } else if (kind === 'holy') {
    // 바닥에 펼친 장미창이 천천히 돌며 숨쉼
    const pulse = 0.55 + 0.15 * Math.sin(t * 3 + z.id);
    put(ctx, a, x, y, R * 2.05, t * 0.35, pulse);
  } else {
    // 독꽃이 장판 안에 피어남 (자리 고정, 살랑)
    const n = 3 + Math.min(4, Math.floor(R / 18));
    for (let i = 0; i < n; i++) {
      const s = z.id * 17 + i * 5;
      const ang = rnd(s) * Math.PI * 2;
      const rr = R * 0.78 * Math.sqrt(rnd(s + 1));
      const grow = 0.4 + 0.6 * end;
      put(ctx, a, x + Math.cos(ang) * rr, y + Math.sin(ang) * rr * 0.8, Math.max(14, R * 0.38) * grow, Math.sin(t * 2.5 + i) * 0.12, 1, 0.5, 0.9);
    }
  }
  ctx.restore();
  return true;
}

/** 얼린 자리 바닥 자국 (타르 · 얼음 · 눈밭). 그림이 없으면 false */
export function drawAtkPatch(ctx: CanvasRenderingContext2D, kind: PatchFx, x: number, y: number, r: number, age: number, ttl: number, id: number): boolean {
  const a = atkImg(kind === 'tar' ? 'atk_tar' : kind === 'ice' ? 'atk_ice' : 'atk_snow');
  if (!a) return false;
  const fin = Math.min(1, age / 0.18);
  const fout = Math.min(1, (ttl - age) / 0.35);
  ctx.save();
  ctx.globalCompositeOperation = 'source-over';
  put(ctx, a, x, y, r * 2.15 * (0.7 + 0.3 * fin), rnd(id) * Math.PI * 2, Math.max(0, Math.min(fin, fout)) * 0.95);
  ctx.restore();
  return true;
}
