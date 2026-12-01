import type { ThemeSet, ThemeSprite } from '../../../src/render/themeSprites';
import { THEME_ART } from './themes-data';

/**
 * 테마 그림 (themes-data.ts) → 렌더러 ThemeSet. 미리보기 themes · refine 이 같이 쓴다.
 * color: 그린 색 그대로 · light / dark: 둘레에 한 색 테두리 · duo: 두 색(어두운 회청 → 밝은 미색)으로 눌러 그림체가 달라도 한 판처럼
 */
export type ArtMode = 'color' | 'light' | 'dark' | 'duo';

/** 돌려서 그리는 갈래 (위에서 본 날 · 던지는 것). 나머지는 옆모습이라 세운 채로 */
const ROTATE = new Set(['spinner', 'throw', 'trap']);

function canvasOf(img: HTMLImageElement, pad: number): [HTMLCanvasElement, CanvasRenderingContext2D] {
  const c = document.createElement('canvas');
  c.width = img.width + pad * 2;
  c.height = img.height + pad * 2;
  return [c, c.getContext('2d')!];
}

/** 그림 둘레에 한 색 테두리 (그림 128px 기준 6px → 게임에서 1.3px 안팎) */
function outlined(img: HTMLImageElement | HTMLCanvasElement, col: string): HTMLCanvasElement {
  const R = 6;
  const c = document.createElement('canvas');
  c.width = img.width + R * 2;
  c.height = img.height + R * 2;
  const g = c.getContext('2d')!;
  for (let i = 0; i < 16; i++) {
    const a = (i / 16) * Math.PI * 2;
    g.drawImage(img, R + Math.cos(a) * R, R + Math.sin(a) * R);
  }
  g.globalCompositeOperation = 'source-in';
  g.fillStyle = col;
  g.fillRect(0, 0, c.width, c.height);
  g.globalCompositeOperation = 'source-over';
  g.drawImage(img, R, R);
  return c;
}

/** 밝기를 두 색 사이로 (알파는 그대로) */
function duotone(img: HTMLImageElement, dark: [number, number, number], light: [number, number, number]): HTMLCanvasElement {
  const [c, g] = canvasOf(img, 0);
  g.drawImage(img, 0, 0);
  const d = g.getImageData(0, 0, c.width, c.height);
  const p = d.data;
  for (let i = 0; i < p.length; i += 4) {
    if (p[i + 3] === 0) continue;
    const lum = (0.299 * p[i] + 0.587 * p[i + 1] + 0.114 * p[i + 2]) / 255;
    const t = Math.min(1, Math.max(0, (lum - 0.06) / 0.8)) ** 0.85;
    p[i] = dark[0] + (light[0] - dark[0]) * t;
    p[i + 1] = dark[1] + (light[1] - dark[1]) * t;
    p[i + 2] = dark[2] + (light[2] - dark[2]) * t;
  }
  g.putImageData(d, 0, 0);
  return c;
}

/** 그림 한 장 (무기 id · 갈래 · 크기 · 보는 쪽 · data URI) */
export interface Art { id: string; cat: string; w: number; h: number; face: 1 | -1; src: string }

const cache = new Map<string, Map<string, ThemeSprite>>();
export function sprites(mode: ArtMode, arts: readonly Art[] = THEME_ART, key = 'themes'): Map<string, ThemeSprite> {
  let m = cache.get(`${key}|${mode}`);
  if (m) return m;
  m = new Map();
  for (const a of arts) {
    const img = new Image();
    const sp: ThemeSprite = { img, w: a.w, h: a.h, upright: !ROTATE.has(a.cat), face: a.face };
    if (mode !== 'color') {
      img.onload = () => {
        const c = mode === 'duo' ? duotone(img, [74, 79, 94], [242, 237, 225]) : outlined(img, mode === 'light' ? '#f4f1e8' : '#050608');
        sp.img = c;
        sp.w = c.width;
        sp.h = c.height;
      };
    }
    img.src = a.src;
    m.set(a.id, sp);
  }
  cache.set(`${key}|${mode}`, m);
  return m;
}

/** actors = false: 받침 · 벽 총에만 (판 위를 움직이는 것은 지금 그림 또는 도형) */
export const themeSet = (mount: number, mode: ArtMode = 'color', unit = 1.2, actors = true): ThemeSet => ({ sprites: sprites(mode), mount, unit, actors });
