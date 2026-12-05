/**
 * 그림체 연출 결 (12-05 유저: "무기 그림은 그림체가 들어갔는데 이펙트들은 그렇지가 않다. 공격 경로 점선이라든가
 * 공격 위치를 알려 주는 원이 조여 오는 것 같은").
 *
 * 무기마다 그림체 (c11, style-map.json) 가 있으면, 그 무기가 낸 연출 (조준 원 · 경로 점선 · 고리 · 장판 · 불똥 · 빛줄기) 을
 * 셀 갈고리 (toon.ts installToonHooks) 에서 그림체 결로 바꾼다. 무기 80여 곳을 손대지 않고:
 *  - 색: 그림체 물감 몇 가지로 (가장 가까운 색조 · 밝기). 아주 어두운 색 (외곽선) 은 그림체 선 색 (없으면 지운다)
 *  - 선: 외곽선 색 · 굵기 (납선은 두껍게), 붓은 번진 테 한 겹 더, 도면은 가늘게
 *  - 점선: 그림체 토막 (붓 · 납작 토막 · 도면 일점쇄선 · 픽셀 네모)
 *  - 번지는 빛 (lighter 로 겹치는 빛 그림): 잉크 · 붓 · 픽셀 · 도면은 거의 빼고, 유리 · 유화 · 아이콘은 남긴다
 */

export type ArtLine = 'ink' | 'brush' | 'lead' | 'tech' | 'pixel' | 'paint';

export interface ArtSkin {
  key: string;
  line: ArtLine;
  /** 물감 (판에 보이는 밝은 쪽 위주) */
  pal: readonly string[];
  /** 무채색 · 아주 밝은 색이 가는 곳 (종이 · 흰 선) */
  light: string;
  /** 외곽선 색. null 이면 외곽선 · 검은 테를 지운다 */
  outline: string | null;
  /** 외곽선 굵기 (선 굵기에 더함) */
  edge: number;
  /** 점선 토막 (선 굵기 1 기준, 늘려 씀) */
  dash: readonly number[];
  /** 번지는 빛 그림 알파 배 */
  glow: number;
  /** 공격 자리 표시 (떨어질 자리 · 깔린 함정 · 포격 자리) 색: 그림체에서 눈에 띄는 물감 하나 */
  mark: string;
  /** 표시 칠 결: 해칭 · 망점 · 없음 (artMarks.ts) */
  tex: 'hatch' | 'dots' | 'wash' | 'none';
}

/** 12-05 2차 유저: "공격 떨어질 위치에 보이는 게 지금 디자인 다듬는 거에서 잘 안 맞잖아" → 표시 색 · 칠 결을 그림체마다 */
const MARK: Record<string, [string, ArtSkin['tex']]> = {
  sumi: ['#e8e2d4', 'wash'], ukiyo: ['#d2492a', 'wash'], dancheong: ['#d84a2e', 'hatch'],
  pen: ['#ece6da', 'hatch'], noir: ['#c3262e', 'hatch'], greek: ['#df7a3c', 'hatch'], egypt: ['#d9a03e', 'hatch'],
  codex: ['#cf3d2d', 'hatch'], poster: ['#d82c22', 'dots'], popart: ['#e4352c', 'dots'],
  glass: ['#d02c40', 'none'], oil: ['#e8aa4c', 'wash'], nouveau: ['#ddb75c', 'wash'], gameicon: ['#ffb547', 'wash'],
  pixel: ['#ff004d', 'none'], blueprint: ['#e8f4ff', 'none'],
  // c12 새 그림체 9종 (12-05)
  stencil: ['#ff7a1a', 'dots'], retrosf: ['#3fd9e0', 'wash'], palekh: ['#d8a63a', 'none'], natural: ['#c48a3c', 'hatch'],
  norse: ['#b3392a', 'hatch'], deco: ['#d4af37', 'none'], persian: ['#d4a53a', 'none'], papercut: ['#c8202a', 'none'],
  tapestry: ['#b5542f', 'hatch'],
};

const S = (key: string, line: ArtLine, pal: string[], light: string, outline: string | null, edge: number, dash: number[], glow: number): ArtSkin => ({
  key, line, pal, light, outline, edge, dash, glow, mark: MARK[key]?.[0] ?? light, tex: MARK[key]?.[1] ?? 'none',
});

export const ART_SKINS: Record<string, ArtSkin> = {
  // 붓 (먹 · 판화 · 칠): 번진 테, 고르지 않은 토막
  sumi: S('sumi', 'brush', ['#e8e2d4', '#a9a395', '#6d685f'], '#efe9da', null, 0, [9, 3, 3, 5], 0.12),
  ukiyo: S('ukiyo', 'brush', ['#2f62a0', '#d2492a', '#e2b25c', '#3b8a8a', '#f2e6c9'], '#f2e6c9', '#1a1410', 2.4, [8, 3, 2, 4], 0.15),
  dancheong: S('dancheong', 'ink', ['#2f9a80', '#d84a2e', '#2f55a8', '#ecc24c', '#f4efe2'], '#f4efe2', '#f4efe2', 2.2, [6, 3], 0.2),
  // 잉크 (판화 · 인쇄 · 벽화): 단단한 외곽선, 납작한 토막, 빛 거의 없음
  pen: S('pen', 'ink', ['#ece6da', '#b9b3a8', '#7f7a71'], '#f2ede3', '#0a0a0a', 3, [5, 3], 0.08),
  noir: S('noir', 'ink', ['#e2ddd2', '#c3262e', '#e6b333'], '#e2ddd2', '#000000', 3.4, [7, 4], 0.1),
  greek: S('greek', 'ink', ['#df7a3c', '#f0e2c8', '#9b3a22'], '#f0e2c8', '#0d0b0a', 3, [6, 3], 0.08),
  egypt: S('egypt', 'ink', ['#3462b8', '#d9a03e', '#3fa99a', '#be4a2e', '#efe3c6'], '#efe3c6', '#5a2a18', 2.6, [6, 3], 0.1),
  codex: S('codex', 'ink', ['#2aa79c', '#cf3d2d', '#e3a53c', '#f0e6cf'], '#f0e6cf', '#141010', 3, [4, 2, 4, 5], 0.1),
  poster: S('poster', 'ink', ['#d82c22', '#efe4cc', '#c99c3c'], '#efe4cc', '#111111', 3, [10, 4], 0.1),
  popart: S('popart', 'ink', ['#e4352c', '#f6d52c', '#2373d6', '#f7f0e0'], '#f7f0e0', '#111111', 3.4, [6, 3], 0.12),
  // 납선 (유리): 굵은 어두운 선, 빛은 남김
  glass: S('glass', 'lead', ['#d02c40', '#2c61de', '#ecb53a', '#2fa660', '#9444c2', '#e9f0ff'], '#e9f0ff', '#120e0c', 4.6, [8, 2], 0.7),
  // 칠 (유화 · 아르누보 · 아이콘): 외곽선 대신 부드러운 색, 빛 남김
  oil: S('oil', 'paint', ['#e8aa4c', '#c24e30', '#5f86ba', '#f3e2bc'], '#f3e2bc', null, 0, [7, 4], 0.75),
  nouveau: S('nouveau', 'paint', ['#a3b98e', '#de9fa0', '#ddb75c', '#f1e7d3'], '#f1e7d3', '#6b4a2e', 2, [7, 3, 2, 3], 0.45),
  gameicon: S('gameicon', 'paint', ['#4fc3ff', '#ffb547', '#ff5d5d', '#7dff9a', '#c58cff', '#fff6e0'], '#fff6e0', '#0e1019', 2.4, [6, 4], 1),
  // 픽셀: 검은 1칸 테, 네모 토막
  pixel: S('pixel', 'pixel', ['#ff004d', '#ffa300', '#ffec27', '#00e436', '#29adff', '#ff77a8', '#fff1e8'], '#fff1e8', '#000000', 2, [4, 4], 0.15),
  // 도면: 가는 흰 선, 일점쇄선, 외곽선 없음
  blueprint: S('blueprint', 'tech', ['#e8f4ff', '#8fd0ff', '#ff5a4a'], '#e8f4ff', null, 0, [12, 3, 2, 3], 0.1),
  // c12 새 그림체 9종 (12-05): 스프레이 · 에어브러시 · 칠기 금선 · 도판 · 목각 · 아르데코 · 세밀화 · 전지 · 자수
  stencil: S('stencil', 'ink', ['#ff7a1a', '#c9c6bd', '#f2ee2a'], '#e6e3da', '#111111', 2.6, [9, 3], 0.1),
  retrosf: S('retrosf', 'paint', ['#e04bd0', '#3fd9e0', '#c7cbe0', '#6a5cff'], '#eef0ff', null, 0, [10, 4], 0.9),
  palekh: S('palekh', 'ink', ['#d8a63a', '#b3202a', '#2a8f86', '#f1efe6'], '#f1efe6', '#0b0908', 2, [3, 3], 0.2),
  natural: S('natural', 'ink', ['#8a8b4a', '#c48a3c', '#5f8f86', '#efe6cf'], '#efe6cf', '#3a2a1c', 1.6, [5, 3], 0.05),
  norse: S('norse', 'ink', ['#a0522d', '#b08a5a', '#7d8a8f', '#e8dcc2'], '#e8dcc2', '#1c120b', 3, [8, 3, 2, 3], 0.08),
  deco: S('deco', 'ink', ['#d4af37', '#1e8c8c', '#b3202a', '#efe6d0'], '#efe6d0', '#0d0d0d', 2.4, [10, 2, 2, 2], 0.3),
  persian: S('persian', 'ink', ['#2b4fa8', '#d4a53a', '#3fb0a5', '#d9542c', '#f4ecd8'], '#f4ecd8', '#1a1a2a', 1.6, [4, 2], 0.15),
  papercut: S('papercut', 'ink', ['#c8202a', '#d9a43a', '#f3e6d0'], '#f3e6d0', null, 0, [6, 2, 2, 2], 0.05),
  tapestry: S('tapestry', 'ink', ['#b5542f', '#7d8a3c', '#2f4a7a', '#c9973c', '#efe4cc'], '#efe4cc', '#2a2a3a', 1.8, [4, 2], 0.05),
};

/** 지금 그리는 연출의 그림체 (chaosDraw 가 무기마다 정하고 끈다). null 이면 셀 그대로 */
export const ART = {
  skin: null as ArtSkin | null,
  /** 무기 고유 색 → 그림체 (불똥 · 고리처럼 색만 아는 것) */
  byColor: new Map<string, ArtSkin>(),
};

interface Hsl {
  h: number;
  s: number;
  l: number;
}
function hsl(r: number, g: number, b: number): Hsl {
  r /= 255;
  g /= 255;
  b /= 255;
  const mx = Math.max(r, g, b);
  const mn = Math.min(r, g, b);
  const l = (mx + mn) / 2;
  const d = mx - mn;
  if (d < 1e-6) return { h: 0, s: 0, l };
  const s = d / (1 - Math.abs(2 * l - 1));
  let h = mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
  h *= 60;
  if (h < 0) h += 360;
  return { h, s, l };
}
function hex(c: string): [number, number, number] {
  const n = parseInt(c.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

const palCache = new Map<string, { rgb: [number, number, number]; hsl: Hsl }[]>();
function palOf(sk: ArtSkin) {
  let p = palCache.get(sk.key);
  if (!p) {
    p = sk.pal.map((c) => {
      const rgb = hex(c);
      return { rgb, hsl: hsl(...rgb) };
    });
    palCache.set(sk.key, p);
  }
  return p;
}

/**
 * 색 하나를 그림체 물감으로. 아주 어두운 색 (l < 0.12) 은 선 색 (없으면 투명), 무채색 · 아주 밝은 색은 light,
 * 나머지는 색조가 가장 가까운 물감 (무채색 물감은 밝기로 고른다). 알파는 그대로
 */
export function artRGB(sk: ArtSkin, r: number, g: number, b: number): [number, number, number] | null {
  const c = hsl(r, g, b);
  if (c.l < 0.12) {
    if (!sk.outline) return null;
    return hex(sk.outline);
  }
  if (c.s < 0.16 || c.l > 0.9) return hex(sk.light);
  let best = palOf(sk)[0];
  let bs = Infinity;
  for (const p of palOf(sk)) {
    const dh = Math.min(Math.abs(p.hsl.h - c.h), 360 - Math.abs(p.hsl.h - c.h)) / 180;
    const sc = (p.hsl.s > 0.2 ? dh * 1.6 : 0.55 + 0.4 * c.s) + Math.abs(p.hsl.l - c.l) * 0.7;
    if (sc < bs) ((bs = sc), (best = p));
  }
  return best.rgb;
}

/** 무기 id → 그림체 결 (styles 에 없거나 모르는 키면 null) */
export function skinOf(styles: ReadonlyMap<string, string> | null | undefined, id: string | null | undefined): ArtSkin | null {
  if (!styles || !id) return null;
  const k = styles.get(id);
  return k ? ART_SKINS[k] ?? null : null;
}
