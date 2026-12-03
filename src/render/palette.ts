/** 어두운 배경 + 네온. 귀여운·파스텔 톤 금지 (기획서 아트 톤) */
export const COLORS = {
  letterbox: '#040508',
  bg: '#07080d',
  grid: 'rgba(110, 130, 255, 0.07)',
  line: '#ff3c6e',
  text: '#e9ecf5',
  dim: '#7a8099',
  charge: '#3cf0e0',
  xp: '#b54dff',
  life: '#ff4d6d',
  boss: '#ff3cc8',
  gold: '#ffd36b',
} as const;

/** 짝 폭발형 짝 색 (폭발형 주황과 겹치지 않게) */
export const PAIR_COLORS = ['#3cf0e0', '#9dff5a', '#c77dff'] as const;

/** 연쇄가 길어질수록 주황 → 분홍 → 보라 → 파랑 → 하양 */
export const CHAIN_COLORS = ['#ffb347', '#ff7a3c', '#ff3c6e', '#ff3cc8', '#b54dff', '#5a7cff', '#3ce0ff', '#e8fbff'] as const;

export function chainColor(kills: number): string {
  return CHAIN_COLORS[Math.min(CHAIN_COLORS.length - 1, Math.floor(kills / 4))];
}

const rgbaCache = new Map<string, string>();

export function rgba(hex: string, alpha: number): string {
  const a = Math.round(Math.max(0, Math.min(1, alpha)) * 100) / 100;
  const key = `${hex}|${a}`;
  let v = rgbaCache.get(key);
  if (!v) {
    const n = parseInt(hex.slice(1), 16);
    v = `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${a})`;
    if (rgbaCache.size > 4000) rgbaCache.clear();
    rgbaCache.set(key, v);
  }
  return v;
}

/**
 * 그림 결 (11-28 유저: "색감도 확실하게, 네온 느낌 싹 빼 버리자. 레이저 같은 것도 테두리 네온 느낌 때문에 너무 그렇다").
 * flat: 빛 번짐(둘레 빛 · 더해 밝히기 · 흰 심)을 빼고, 단단한 색 + 어두운 테두리. 렌더러가 그리기 직전에 맞춘다 (미리보기 카드마다 다를 수 있어서)
 */
/**
 * toon (12-03 c9 셀 그림 시안): 연출을 셀 결로 (평평한 2~3톤 · 남색 외곽선 · 계단식으로 사라짐). 켜면 flat 도 같이 켠다.
 * 공통 그리기(fx/toon.ts 의 ctx 갈고리 · effects.ts)가 받는다. 끄면 지금 그대로
 */
export const LOOK = { flat: true, toon: false };

/**
 * 셀 색 (12-03 유저: "너무 쨍한 느낌은 솔직히 좀 촌스러운 맛이 나서"): 같은 색조, 채도 0.6 배, 밝기 조금 낮추고 따뜻한 물감 쪽으로 10%.
 * 무기 · 갈래 색끼리는 그대로 갈린다 (색조를 안 건드림). 적 색에는 쓰지 않는다 (색맹 대응 규칙). LOOK.toon 일 때만 쓴다
 */
export const TOON_MUTE = { sat: 0.6, val: 0.84, lift: 0.05, warm: 0.1 } as const;
const WARM = [233, 220, 192] as const;
export function toonRGB(r: number, g: number, b: number): [number, number, number] {
  const mx = Math.max(r, g, b);
  const mn = Math.min(r, g, b);
  const v = mx / 255;
  const s = mx === 0 ? 0 : (mx - mn) / mx;
  // 색조는 그대로: 가장 밝은 채널 기준으로 채도 · 밝기만 바꾼다
  const v2 = Math.min(1, v * TOON_MUTE.val + TOON_MUTE.lift);
  const s2 = s * TOON_MUTE.sat;
  const ch = (c: number) => {
    const f = mx === mn ? 1 : (c - mn) / (mx - mn);
    // hsv: c = v·(1 − s·(1 − f))
    const out = 255 * v2 * (1 - s2 * (1 - f));
    return out;
  };
  const k = TOON_MUTE.warm;
  return [Math.round(ch(r) * (1 - k) + WARM[0] * k), Math.round(ch(g) * (1 - k) + WARM[1] * k), Math.round(ch(b) * (1 - k) + WARM[2] * k)];
}
const toonCache = new Map<string, string>();
/** 셀 색 (#rrggbb → #rrggbb). 어둡게 (테 · 외곽선) 는 toonShade, 밝게 (심 · 하이라이트) 는 toonTint */
export function toonColor(hex: string): string {
  if (hex[0] !== '#' || hex.length !== 7) return hex;
  let v = toonCache.get(hex);
  if (!v) {
    const n = parseInt(hex.slice(1), 16);
    const [r, g, b] = toonRGB((n >> 16) & 255, (n >> 8) & 255, n & 255);
    v = `#${((1 << 24) | (r << 16) | (g << 8) | b).toString(16).slice(1)}`;
    if (toonCache.size > 2000) toonCache.clear();
    toonCache.set(hex, v);
  }
  return v;
}
export function toonShade(hex: string): string {
  return mixHex(shade(toonColor(hex), 0.5), '#0e1019', 0.25);
}
export function toonTint(hex: string): string {
  return mixHex(toonColor(hex), '#fff6e0', 0.6);
}

/** 색을 어둡게 (k = 남길 밝기, 0~1) */
export function shade(hex: string, k: number): string {
  if (hex[0] !== '#' || hex.length !== 7) return hex;
  const n = parseInt(hex.slice(1), 16);
  const ch = (sh: number) => Math.round(((n >> sh) & 255) * k);
  return `#${((1 << 24) | (ch(16) << 16) | (ch(8) << 8) | ch(0)).toString(16).slice(1)}`;
}

/** 두 색 섞기 (k = b 의 몫, 0~1) */
export function mixHex(a: string, b: string, k: number): string {
  if (a.length !== 7 || b.length !== 7) return a;
  const na = parseInt(a.slice(1), 16);
  const nb = parseInt(b.slice(1), 16);
  const ch = (sh: number) => Math.round(((na >> sh) & 255) * (1 - k) + ((nb >> sh) & 255) * k);
  return `#${((1 << 24) | (ch(16) << 16) | (ch(8) << 8) | ch(0)).toString(16).slice(1)}`;
}
