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
export const LOOK = { flat: true };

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
