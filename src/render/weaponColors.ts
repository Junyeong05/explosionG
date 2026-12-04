import { ARMS } from '../data/chaos';
import type { Chaos } from '../sim/chaos';
import { IDENT } from '../data/fix-ident';
// 개선 ident2
import { shade } from './palette';

/**
 * 무기마다 고유 색 (11-28 유저: "합성이 돼도 똑같아서 어떤 건지 구분이 전혀 안 된다. 무기마다 main source 가 되는 색깔을 하나씩,
 * 얻을 때마다. 합성되면 메인인 애가 가진 색만 유지. 그 무기에서 생성된 애들도 그 톤을 띄게").
 *
 * 그리기 쪽에서만 정한다 (판 규칙 · 난수와 무관). 얻은 순서대로 팔레트에서 아직 안 쓴 색을 하나씩.
 * 합치면 안에 든 무기의 색은 풀려서 다음에 얻는 무기가 쓰고, 그 몸이 낸 것(안에 든 무기의 반응까지)은 모두 몸(뿌리)의 색.
 * 어두운 바탕 · 적 색(빨강 · 주황 · 노랑 · 파랑 · 청록 · 보라)과 나란히 놓여도 서로 갈리게. 앞쪽일수록 또렷한 색 (많이 쓰이니까).
 * 체감 (V) D7 (11-28 회의): 예전 금 · 보라 · 주황 · 청록이 적 색과 ΔE 8~14 라 적과 섞여 보였고 흰색은 흰 번쩍과 겹쳤다 →
 * 모든 색이 모든 적 색(보스 포함)과 ΔE(CIE76) 25 이상, 흰색 뺌, 색끼리도 ΔE2000 18 이상 (tests/feel-v.test.ts)
 */
export const WEAPON_PALETTE = [
  '#00ccee', // 하늘
  '#7dff4d', // 연두
  '#ff88cc', // 분홍
  '#ff5500', // 다홍
  '#88aaff', // 연파랑
  '#11aa00', // 초록
  '#ffcc88', // 살구
  '#00aa88', // 청록
  '#ff9988', // 연어
  '#aaaa33', // 올리브
  '#bb8844', // 갈색
] as const;

export class WeaponColors {
  /** 몸(뿌리) → 색 */
  private readonly col = new Map<string, string>();
  /** 가진 무기 → 그 몸(뿌리). 매 프레임 update 에서 */
  private readonly root = new Map<string, string>();

  reset(): void {
    this.col.clear();
    this.root.clear();
  }

  /** 가진 무기를 보고 색을 맞춘다 (매 프레임 한 번) */
  update(c: Chaos): void {
    this.root.clear();
    const roots: string[] = [];
    for (const id of c.owned()) {
      if (ARMS[id]?.cat === 'passive') continue;
      const r = c.rootOf(id);
      this.root.set(id, r);
      if (r === id) roots.push(id);
    }
    // 몸이 아니게 된 무기(합쳐져 안에 든 무기 · 사라진 무기)의 색은 푼다
    for (const id of [...this.col.keys()]) if (!roots.includes(id)) this.col.delete(id);
    const used = new Set(this.col.values());
    for (const id of roots) {
      if (this.col.has(id)) continue;
      const free = WEAPON_PALETTE.find((p) => !used.has(p)) ?? WEAPON_PALETTE[this.col.size % WEAPON_PALETTE.length];
      this.col.set(id, free);
      used.add(free);
    }
  }

  /** 이 무기(또는 그 무기가 든 몸)의 색. 모르는 무기면 null */
  of(id: string | undefined | null): string | null {
    if (!id) return null;
    return this.col.get(this.root.get(id) ?? id) ?? null;
  }

  // ─── 개선 ident: 같은 갈래(같은 모양)끼리 먼 색 · 색이 모자라면 손 · 다른 갈래와 나눠 쓴다 (data/fix-ident.ts) ───
  /** identFix 가 고른 색. update 가 새로 준 색만 다시 고른다 (한 번 정한 색은 판 끝까지 그대로) */
  private readonly identPicked = new Map<string, string>();
  private identOf: Chaos | null = null;

  /** update 바로 뒤에 부른다 (고치기 전 모습 olds 'ident' 이면 안 부름). 판이 바뀌면 처음부터 */
  identFix(c: Chaos): void {
    if (this.identOf !== c) {
      this.identOf = c;
      this.identPicked.clear();
    }
    for (const id of [...this.identPicked.keys()]) if (!this.col.has(id)) this.identPicked.delete(id);
    const fresh = [...this.col.keys()].filter((id) => this.identPicked.get(id) !== this.col.get(id));
    if (!fresh.length) return;
    for (const id of fresh) this.col.delete(id);
    for (const id of fresh) {
      const p = this.identPick(id);
      this.col.set(id, p);
      this.identPicked.set(id, p);
    }
  }

  private identPick(id: string): string {
    const cat = ARMS[id]?.cat;
    const held = [...this.col];
    const used = new Set(held.map(([, p]) => p));
    const same = held.filter(([r]) => ARMS[r]?.cat === cat).map(([, p]) => p);
    const far = (p: string) => (same.length ? Math.min(...same.map((q) => identDE(p, q))) : 99);
    const free = WEAPON_PALETTE.filter((p) => !used.has(p));
    if (free.length) {
      // 팔레트 순서 (앞쪽이 또렷한 색) 에서 같은 갈래와 충분히 먼 첫 색, 없으면 가장 먼 색
      const ok = free.find((p) => far(p) >= IDENT.sameCatDE);
      if (ok) return ok;
      return free.reduce((b, p) => (far(p) > far(b) ? p : b), free[0]);
    }
    // 색이 모자라다: 같은 갈래가 쓰는 색은 피하고, 손(누른 자리에서 터져 누가 낸 건지 안다)이 쓰는 색 · 덜 나눈 색을 먼저
    const hand = cat === 'hand';
    let best: string = WEAPON_PALETTE[0];
    let bs = -Infinity;
    WEAPON_PALETTE.forEach((p, i) => {
      const hs = held.filter(([, q]) => q === p).map(([r]) => ARMS[r]?.cat);
      const s = (hs.includes(cat) ? -100 : 0) + (hand || hs.every((h) => h === 'hand') ? 10 : 0) - hs.length * 5 - i * 0.01;
      if (s > bs) {
        bs = s;
        best = p;
      }
    });
    return best;
  }

  // ─── 개선 ident2: 같은 색을 나눠 쓰는 무기 (무기 12+) 는 나중에 그 색을 받은 쪽에 무늬 (data/fix-ident2.ts) ───
  /**
   * identFix 바로 뒤에 부른다 (고치기 전 모습 olds 'ident2' 이면 안 부름). 같은 색(팔레트 색)을 쓰는 몸을 받은 순서대로 보고
   * 둘째부터 "쌍둥이 색" (그 색과 한 화소 단위만 다른 문자열: 눈으로는 같은 색) 을 준다. 그림 쪽은 identMark(색) 으로 무늬를 안다.
   * 먼저 받은 무기 모습은 그대로, 짝이 사라지면 (합쳐짐) 무늬도 뗀다
   */
  ident2Mark(): void {
    const groups = new Map<string, string[]>();
    for (const [id, p] of this.col) {
      const base = MARK_BASE.get(p) ?? p;
      let g = groups.get(base);
      if (!g) groups.set(base, (g = []));
      g.push(id);
    }
    for (const [base, ids] of groups)
      ids.forEach((id, i) => {
        const want = identTwin(base, Math.min(i, 2));
        if (this.col.get(id) === want) return;
        this.col.set(id, want);
        if (this.identPicked.has(id)) this.identPicked.set(id, want);
      });
  }
}

/** 개선 ident2: 쌍둥이 색 → 무늬 (1 점선 · 2 짧은 점), 쌍둥이 색 → 본디 색. 터짐 불똥 색 (× IDENT.bitsShade) 도 같이 */
const MARK = new Map<string, number>();
const MARK_BASE = new Map<string, string>();
/** base 의 k 번째 쌍둥이 (k = 0 이면 그대로): 파랑(1) · 초록(2) 칸을 2 만큼 (불똥 색으로 어둡게 해도 본디와 갈리게) */
function identTwin(base: string, k: number): string {
  if (k <= 0 || base[0] !== '#' || base.length !== 7) return base;
  const n = parseInt(base.slice(1), 16);
  const sh = k === 1 ? 0 : 8;
  const v = (n >> sh) & 255;
  const t = (n & ~(255 << sh)) | ((v >= 2 ? v - 2 : v + 2) << sh);
  const twin = `#${((1 << 24) | t).toString(16).slice(1)}`;
  if (!MARK.has(twin)) {
    MARK.set(twin, k);
    MARK_BASE.set(twin, base);
    const bits = shade(twin, IDENT.bitsShade);
    if (bits !== shade(base, IDENT.bitsShade)) MARK.set(bits, k);
  }
  return twin;
}
/** 개선 ident2: 이 색 (무기 색 · 그 터짐 불똥 색) 에 실린 무늬. 0 = 없음 */
export function identMark(color: string): number {
  return MARK.get(color) ?? 0;
}
/** 개선 ident2: 쌍둥이 색이면 본디 팔레트 색 (색 비교 · 진단용) */
export function identBase(color: string): string {
  return MARK_BASE.get(color) ?? color;
}

/** 개선 ident: 색 거리 ΔE2000 (sRGB #rrggbb, D65) */
function identLab(hex: string): [number, number, number] {
  const n = parseInt(hex.slice(1, 7), 16);
  const lin = (v: number) => {
    const c = v / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  const r = lin((n >> 16) & 255);
  const g = lin((n >> 8) & 255);
  const b = lin(n & 255);
  const f = (t: number) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
  const x = f((0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047);
  const y = f(0.2126 * r + 0.7152 * g + 0.0722 * b);
  const z = f((0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883);
  return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
}
export function identDE(a: string, b: string): number {
  const [L1, a1, b1] = identLab(a);
  const [L2, a2, b2] = identLab(b);
  const rad = Math.PI / 180;
  const Cm = (Math.hypot(a1, b1) + Math.hypot(a2, b2)) / 2;
  const G = 0.5 * (1 - Math.sqrt(Cm ** 7 / (Cm ** 7 + 25 ** 7)));
  const p1 = a1 * (1 + G);
  const p2 = a2 * (1 + G);
  const C1 = Math.hypot(p1, b1);
  const C2 = Math.hypot(p2, b2);
  const hue = (x: number, y: number) => ((Math.atan2(y, x) / rad) + 360) % 360;
  const h1 = hue(p1, b1);
  const h2 = hue(p2, b2);
  let dh = h2 - h1;
  if (Math.abs(dh) > 180) dh -= Math.sign(dh) * 360;
  const dH = 2 * Math.sqrt(C1 * C2) * Math.sin((dh / 2) * rad);
  const Lm = (L1 + L2) / 2;
  const Cp = (C1 + C2) / 2;
  let hm = h1 + h2;
  if (Math.abs(h1 - h2) > 180) hm += 360;
  hm /= 2;
  const T = 1 - 0.17 * Math.cos((hm - 30) * rad) + 0.24 * Math.cos(2 * hm * rad) + 0.32 * Math.cos((3 * hm + 6) * rad) - 0.2 * Math.cos((4 * hm - 63) * rad);
  const SL = 1 + (0.015 * (Lm - 50) ** 2) / Math.sqrt(20 + (Lm - 50) ** 2);
  const SC = 1 + 0.045 * Cp;
  const SH = 1 + 0.015 * Cp * T;
  const RT = -2 * Math.sqrt(Cp ** 7 / (Cp ** 7 + 25 ** 7)) * Math.sin(60 * Math.exp(-(((hm - 275) / 25) ** 2)) * rad);
  const dL = (L2 - L1) / SL;
  const dC = (C2 - C1) / SC;
  const dHs = dH / SH;
  return Math.sqrt(dL * dL + dC * dC + dHs * dHs + RT * dC * dHs);
}
