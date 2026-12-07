/**
 * 체감 (G · 성장): 몫 상한 + 넘침 나눔 · 새 무기 따라잡기 · 카드 값 어림 (죽은 카드 거르기 · "화력 +N%" 칩).
 * 수치는 data/feel-g.ts, 회의 docs/design/feel-meeting.md (종합 G).
 *
 * 결정론: 판 시간과 맞힌 피해만 본다 (난수 없음). 카드를 바꿀 때 뽑기는 roll 이 넘긴 w.rng 로.
 */
import { ARMS, MAX_LEVEL, TOSS_BOUNCE, effective, type WeaponSpec } from '../data/chaos';
import { parseFuse } from '../data/combineV4';
import { FEEL_G, STEP_W } from '../data/feel-g';
import { GRADE_MUL, gated } from '../data/fuseRules';
import type { Chaos } from './chaos';
import { LVFIX } from '../data/fix-lvfix';
import { AUDIT } from '../data/fix-audit';
import type { UpKey } from '../data/chaosUp';

type UpD = Record<string, number>;

/** Lv L → L+1 이 그 무기 피해를 몇 배 올리나 (어림, 0.28 = +28%). 레벨 업 효과 키마다 지금 수치에 견준다 */
export function levelStep(spec: WeaponSpec, L: number, old = false): number {
  if (L < 1 || L >= MAX_LEVEL) return 0;
  const up = spec.up[L - 1];
  if (!up) return 0;
  const d = up.d as UpD;
  const keys = Object.keys(d);
  // 손공격 폭탄 탭: 효과가 능력치(반경 +10%)에 있다
  if (keys.length === 0) return 0.1;
  const p = effective(spec, L).p as unknown as Record<string, number | undefined>;
  let s = 1;
  for (const k of keys) {
    const v = d[k];
    let g = 0;
    if (k === 'dmg') g = v;
    else if (k === 'cd') g = 1 / v - 1;
    else if (k === 'count' || k === 'burst' || k === 'melee') g = v / Math.max(1, p[k] ?? 1);
    else if (k === 'ttl') g = v / Math.max(0.5, p.ttl ?? 2);
    else if (k === 'boom' || k === 'radius') {
      const r = p[k] ?? 0;
      g = r > 0 ? ((r + v) / r) ** 2 - 1 : 0.3;
    } else if (k === 'width') {
      const r = p.width ?? 0;
      g = r > 0 ? v / r : 0.2;
    } else if (k === 'range') g = v / Math.max(120, p.range ?? 280);
    else if (k === 'chain') g = v / ((p.chain ?? 0) + 1);
    // 개선 lvfix: 줄기 광선 관통 · 도탄 튕김이 먹게 됐다 (전: 값 0 이라 죽은 카드로 걸러졌다). 총알 관통은 줄에 적이 드물어 그대로 0
    else if (!old && ((k === 'pierce' && spec.kind === 'beam') || (k === 'bounce' && spec.kind === 'gun'))) g = v / ((p[k] ?? 0) + 1);
    s *= 1 + g * (k === 'dmg' || k === 'cd' ? 1 : STEP_W[k as keyof typeof STEP_W] ?? LVFIX.stepW[k as keyof typeof LVFIX.stepW] ?? 0);
  }
  return s - 1;
}

/**
 * 개선 audit: levelStep + lvfix 가 값을 안 준 단계 중 판 피해가 실제로 오르는 것 (data/fix-audit.ts):
 * 투척 튕김 (지금 튕김 대비 늘어난 몫 × tossBounceW) · 총알 관통 (늘어난 수 / (지금 관통 + 1)² × gunPierceW, 1 까지)
 */
export function auditStep(spec: WeaponSpec, L: number, old = false): number {
  const d = (L >= 1 && L < MAX_LEVEL ? spec.up[L - 1]?.d : undefined) as UpD | undefined;
  // 거품 · 끌어모으기의 "지속 +" 는 붙잡는 시간 (피해 아님, AUDIT.holdKinds)
  if (d?.ttl && AUDIT.holdKinds.includes(spec.kind)) {
    const { ttl: _t, ...rest } = d;
    return auditStep({ ...spec, up: spec.up.map((u, i) => (i === L - 1 ? { ...u, d: rest } : u)) }, L, old);
  }
  const s0 = levelStep(spec, L, old);
  if (!d || !(d.bounce || d.pierce)) return s0;
  const p = effective(spec, L).p as unknown as Record<string, number | undefined>;
  let m = 1;
  if (d.bounce && spec.kind === 'toss') m *= 1 + (d.bounce / ((p.bounce ?? TOSS_BOUNCE) + 1)) * AUDIT.tossBounceW;
  if (d.pierce && spec.kind === 'gun') m *= 1 + Math.min(1, d.pierce / ((p.pierce ?? 0) + 1) ** 2) * AUDIT.gunPierceW;
  return (1 + s0) * m - 1;
}

/** 강화(패시브) 한 레벨이 모든 · 일부 무기 피해를 몇 배: [무엇에, 몇 배] (화력과 상관없는 것은 0) */
function passiveStep(id: string, n: number): { on: (spec: WeaponSpec) => boolean; g: number } {
  const all = () => true;
  const cdStep = (L: number) => Math.max(0.5, 1 - 0.08 * L) / Math.max(0.5, 1 - 0.08 * (L + 1)) - 1;
  switch (id) {
    // 뒤에 곱한 수: 봇 측정에 맞춤 (화력 ½ · 속사 ⅓ · 치명타 0.4 만큼 잰다: 겹쳐 치기 · 넘친 피해 · 12초 안에 다시 못 쏘는 긴 쿨)
    case 'arm_power':
      return { on: all, g: ((1 + 0.12 * (n + 1)) / (1 + 0.12 * n) - 1) * 0.55 };
    case 'arm_haste':
      return { on: (s) => s.cat !== 'hand', g: cdStep(n) * 0.35 };
    case 'arm_gunsmith':
      return { on: (s) => s.kind === 'gun' || s.kind === 'beam', g: cdStep(n) * 0.35 };
    case 'arm_archmage':
      return { on: (s) => s.cat === 'magic', g: cdStep(n) * 0.35 };
    case 'arm_summoner':
      return { on: (s) => s.cat === 'summon', g: ((1 + 0.2 * (n + 1)) / (1 + 0.2 * n) - 1) * 0.55 };
    case 'arm_crit':
      return { on: all, g: ((1 + 0.09 * (n + 1)) / (1 + 0.09 * n) - 1) * 0.4 };
    case 'arm_retrigger':
      // 폭발만 (피해의 절반쯤)
      return { on: all, g: ((1 + 0.06 * (n + 1)) / (1 + 0.06 * n) - 1) * 0.2 };
    case 'arm_explosive':
      // 불타거나 언 적만 (넷에 하나쯤)
      return { on: all, g: ((1 + 0.12 * (n + 1)) / (1 + 0.12 * n) - 1) * 0.1 };
    case 'arm_area':
      return { on: all, g: ((1 + 0.1 * (n + 1)) / (1 + 0.1 * n) - 1) * 0.35 };
    case 'arm_multi':
      // 1·3·5레벨에만 수 +1
      return { on: all, g: Math.floor((n + 2) / 2) > Math.floor((n + 1) / 2) ? 0.12 : 0 };
    case 'arm_duration':
      return { on: (s) => s.cat === 'summon' || s.cat === 'field' || s.cat === 'trap', g: 0.03 };
    default:
      return { on: all, g: 0 };
  }
}

/** 카드 값 어림: 판 피해가 몇 배 오르나 (0.12 = +12%). 합성 카드는 몸 배율도 */
export interface CardEst {
  gain: number;
  /** 합성: 두 무기를 따로 가진 것보다 이 몸이 ×lo (지금 등급) ~ ×hi (재료를 다 키우면) */
  body?: [number, number];
}

export class FeelG {
  /** 몸(뿌리) 몫을 잴 피해: 무기(제 이름) → 최근 맞힌 피해 (반감 capHalf, 넘침 나눔 뒤 = 판 끝 피해 표와 같은 셈) */
  private readonly capD = new Map<string, number>();
  /** 카드 값: 무기 → 최근 날 피해 (넘침 나눔 전, 반감 estHalf) · 가진 시간 (같은 반감) → 피해 속도 */
  private readonly estD = new Map<string, number>();
  private readonly estW = new Map<string, number>();
  private last = 0;
  private nextUpd = 0;
  /** 깎인 몸 (없으면 null) · 그 배율 */
  capped: string | null = null;
  capF = 1;
  /** 넘침을 받는 몸들 · 그 배율 */
  boosted = new Set<string>();
  boost = 1;

  constructor(private readonly c: Chaos) {}

  /** 이 무기의 맞힘 피해 배율 */
  mul(src: string): number {
    if (!FEEL_G.on || !ARMS[src]) return 1;
    this.tick();
    if (this.capF === 1 && this.boost === 1) return 1;
    // 개선 spill (12-07 점검 docs/design/dmg-buffs.md): 넘침 나눔은 말없이 최대 ×10 을 붙여 화면 숫자만 ×2 키우고 실제 딜은 +2% 라 끔. 고치기 전 꼬리표 'spill'
    if (!this.c.w.isOld('spill')) return 1;
    const r = this.c.rootOf(src);
    // 12-01: noCut 이면 센 몸은 깎지 않고 (내가 키운 게 그대로), 나머지에 나눠 주기만
    if (r === this.capped) return FEEL_G.noCut ? 1 : this.capF;
    if (this.boosted.has(r)) return this.boost;
    return 1;
  }

  /** 맞힘 하나 (World.hitEnemy): 몫 상한 · 넘침 배율을 곱한 피해를 돌려주고, 날 피해 · 맞힌 피해를 쌓는다 (체력 넘친 만큼은 뺌) */
  hit(src: string, dmg: number, hp: number): number {
    if (!FEEL_G.on || !(dmg > 0) || !ARMS[src] || ARMS[src].cat === 'passive') return dmg;
    const m = this.mul(src);
    const out = dmg * m;
    const left = Math.max(0, hp);
    this.estD.set(src, (this.estD.get(src) ?? 0) + Math.min(dmg, left));
    this.capD.set(src, (this.capD.get(src) ?? 0) + Math.min(out, left));
    return out;
  }

  /** 판의 주인공 실험: 몸(뿌리) → 최근 맞힌 피해 몫 (반감 capHalf) */
  rootShares(): Map<string, number> {
    this.tick();
    const by = new Map<string, number>();
    let T = 0;
    for (const [src, v] of this.capD) {
      if (this.c.lv(src) <= 0) continue;
      const r = this.c.rootOf(src);
      by.set(r, (by.get(r) ?? 0) + v);
      T += v;
    }
    if (T > 0) for (const [k, v] of by) by.set(k, v / T);
    return by;
  }

  /** 넘침 선: 깎인 몸 → 받는 몸들 (보일 때만) */
  spill(): { from: string; to: string[]; k: number } | null {
    if (!FEEL_G.on || !this.capped || this.capF > FEEL_G.lineBelow || this.boost <= 1.02) return null;
    return { from: this.capped, to: [...this.boosted], k: 1 - this.capF };
  }

  private tick(): void {
    const t = this.c.w.time;
    if (t < this.nextUpd) return;
    this.nextUpd = t + FEEL_G.capTick;
    const dt = Math.max(0, t - this.last);
    this.last = t;
    const kc = Math.pow(0.5, dt / FEEL_G.capHalf);
    const ke = Math.pow(0.5, dt / FEEL_G.estHalf);
    for (const [k, v] of this.capD) this.capD.set(k, v * kc);
    for (const [k, v] of this.estD) this.estD.set(k, v * ke);
    for (const [k, v] of this.estW) this.estW.set(k, v * ke);
    const atk = this.c.attackOwned();
    for (const id of atk) this.estW.set(id, (this.estW.get(id) ?? 0) + dt);
    this.updateCap(atk);
  }

  /**
   * 몫 상한 (판 시간 capTick 마다): 최근 맞힌 피해에서 1등 몸 몫 s 가 cap 을 넘으면 그 몸 배율을 cap 쪽으로 낮추고,
   * 깎인 양(그 몸이 배율 없이 더 냈을 피해)을 따로 무기의 피해 배율로 나눠 준다. s 가 cap 아래로 내려가면 천천히 1 로.
   */
  private updateCap(atk: string[]): void {
    const c = this.c;
    const roots = atk.filter((id) => !c.parent.has(id));
    const by = new Map<string, number>();
    let T = 0;
    for (const [src, v] of this.capD) {
      if (c.lv(src) <= 0) continue;
      const r = c.rootOf(src);
      by.set(r, (by.get(r) ?? 0) + v);
      T += v;
    }
    let top: string | null = null;
    let best = 0;
    for (const [r, v] of by)
      if (v > best) {
        best = v;
        top = r;
      }
    const on = FEEL_G.capOn && roots.length >= FEEL_G.capMinBodies && !!top && T > 0;
    const sh = on ? best / T : 0;
    if (on && sh > FEEL_G.cap && top !== this.capped) {
      // 새 1등부터 (옛 1등은 바로 1)
      this.capped = top;
      this.capF = 1;
      this.boost = 1;
    }
    if (on && this.capped === top) {
      const cap = FEEL_G.cap;
      if (sh > cap + 0.01) this.capF = Math.max(FEEL_G.capMinF, this.capF * Math.pow(((1 - sh) / sh) * (cap / (1 - cap)), FEEL_G.capEase));
      else if (sh < cap - 0.03) this.capF = Math.min(1, this.capF * FEEL_G.capRelax);
      // 받는 몸: 따로 무기 (없으면 다른 몸 모두)
      let to = roots.filter((r) => r !== top && c.bodyMembers(r).length === 1);
      if (!to.length) to = roots.filter((r) => r !== top);
      let other = 0;
      for (const r of to) other += by.get(r) ?? 0;
      const rawB = other / (this.boosted.size ? this.boost : 1);
      const cut = best * (1 / this.capF - 1);
      const want = rawB > 0 ? Math.min(FEEL_G.capMaxBoost, 1 + cut / rawB) : 1;
      this.boost += (want - this.boost) * FEEL_G.capEase;
      this.boosted = new Set(to);
    } else {
      this.capF = Math.min(1, this.capF * FEEL_G.capRelax);
      this.boost = 1 + (this.boost - 1) * 0.7;
    }
    if (this.capF > 0.998) this.capF = 1;
    if (this.boost < 1.002) this.boost = 1;
    if (this.capF === 1 && this.boost === 1) {
      this.capped = null;
      this.boosted.clear();
    }
  }

  // ─── 새 무기 따라잡기 ──────────────────────────────

  /** 새 공격 무기가 시작할 레벨: 가진 몸(뿌리) 레벨 가운데 − 1, 최소 1 (몸 레벨 = 그 몸 안 가장 높은 레벨) */
  catchUpLevel(except?: string): number {
    const c = this.c;
    const ls = c
      .attackOwned()
      .filter((x) => x !== except && !c.parent.has(x))
      .map((x) => Math.max(...c.bodyMembers(x).map((m) => c.lv(m))))
      .sort((a, b) => a - b);
    if (!ls.length) return 1;
    return Math.max(1, Math.min(MAX_LEVEL, ls[Math.floor(ls.length / 2)] - FEEL_G.catchUp));
  }

  /** 카드로 새 무기를 막 얻었다 (World.choose): 따라잡기 레벨까지 올린다 */
  caughtUp(id: string): void {
    if (!FEEL_G.on) return;
    const c = this.c;
    const spec = ARMS[id];
    if (!spec || spec.cat === 'passive' || spec.fusion || c.lv(id) !== 1) return;
    const target = this.catchUpLevel(id);
    for (let L = 1; L < target; L++) c.w.augments.acquire(id, c.w);
  }

  // ─── 카드 값 어림 ──────────────────────────────

  /** 무기 피해 속도 (날 피해 / 초, 반감 estHalf). 가진 지 얼마 안 됐으면 null */
  private rate(id: string): number | null {
    const w = this.estW.get(id) ?? 0;
    if (w < FEEL_G.estMinOwned * 0.5) return null;
    return (this.estD.get(id) ?? 0) / w;
  }

  /** 판 피해 속도 (가진 공격 무기 모두) */
  private total(): number {
    let T = 0;
    for (const id of this.c.attackOwned()) T += this.rate(id) ?? 0;
    return T;
  }

  /** 카드 한 장이 판 피해를 몇 배 올리나 (어림). 모르면 null (판 처음 · 기록 없음). 읽기만 한다 (카드 화면이 불러도 sim 그대로) */
  estimate(id: string): CardEst | null {
    if (!FEEL_G.on) return null;
    const c = this.c;
    const T = this.total();
    if (!(T > 0)) return null;
    const fz = parseFuse(id);
    if (fz) return this.fuseEst(fz[0], fz[1], T);
    const spec = ARMS[id];
    if (!spec) return { gain: 0 };
    const n = c.lv(id);
    if (spec.cat === 'passive') {
      const ps = passiveStep(id, n);
      if (!ps.g) return { gain: 0 };
      let on = 0;
      for (const a of c.attackOwned()) if (ps.on(ARMS[a])) on += this.rate(a) ?? 0;
      return { gain: (ps.g * on) / T };
    }
    if (n <= 0) return { gain: this.newEst() };
    const r = this.rate(id);
    if (r === null) return null;
    let gain = (r / T) * (c.auOld ? levelStep : auditStep)(c.lvfixUp(spec), n, c.lvOld) * FEEL_G.upMul;
    // 합친 몸: 가장 낮은 재료를 올리면 등급이 올라 몸 안 B 반응이 모두 세진다
    const root = c.rootOf(id);
    if (gated(c.fuseRule) && c.fusion.kids.has(root)) {
      const ls = c.bodyMembers(root).map((m) => c.lv(m));
      const g = Math.min(...ls);
      if (n === g && ls.filter((x) => x === g).length === 1 && g < MAX_LEVEL) {
        let kidR = 0;
        for (const m of c.bodyMembers(root).slice(1)) kidR += this.rate(m) ?? 0;
        gain += (kidR / T) * (GRADE_MUL[g + 1] / GRADE_MUL[g] - 1) * FEEL_G.upMul;
      }
    }
    return { gain: Math.min(FEEL_G.maxGain, gain) };
  }

  /** 몸(공격 무기 뿌리) 수 */
  private bodies(): number {
    const c = this.c;
    return c.attackOwned().filter((x) => !c.parent.has(x)).length;
  }

  /** 새 무기 (따라잡기 레벨로): 몸이 많을수록 작다 (newA / 몸 수^newPow, 봇 측정에 맞춤) */
  private newEst(): number {
    return Math.min(FEEL_G.maxGain, FEEL_G.newA / Math.pow(Math.max(1, this.bodies()), FEEL_G.newPow));
  }

  /** 합친 몸 배율 (두 무기를 따로 가진 것에 견줘): 1 + bodyK × 등급 배율 */
  private bodyMul(g: number): number {
    const gm = gated(this.c.fuseRule) ? GRADE_MUL[Math.max(1, Math.min(MAX_LEVEL, g))] : 1;
    return 1 + FEEL_G.bodyK * gm;
  }

  /** 합성 A>B: 이 몸 ×(지금 등급) ~ ×(재료를 다 키운 등급), 판 몫은 두 무기 몫 (판 안이 너무 작으면 몸 수로 본 몫) */
  private fuseEst(a: string, b: string, T: number): CardEst {
    const c = this.c;
    let sh = (this.rate(b) ?? 0) / T;
    for (const m of c.bodyMembers(a)) sh += (this.rate(m) ?? 0) / T;
    const g = Math.min(c.lv(b), ...c.bodyMembers(a).map((m) => c.lv(m)));
    const lo = this.bodyMul(g);
    const hi = this.bodyMul(MAX_LEVEL);
    const n = Math.max(2, this.bodies());
    return { gain: Math.min(FEEL_G.maxGain, (lo - 1) * Math.max(sh, FEEL_G.fuseA / (n * n))), body: [lo, hi] };
  }

  /**
   * 죽은 카드 거르기 (Chaos.roll 끝): 값이 floor 아래인 카드를 다른 후보로 바꾼다 (후보 무게대로, w.rng).
   * 바꿀 게 없으면 그대로 둔다 (빈 카드 없음). 합성 카드는 그대로.
   */
  filter(out: string[], cand: { id: string; wt: number }[]): void {
    if (!FEEL_G.on || !FEEL_G.filter) return;
    // 개선 hero 2 (data/fix-hero.ts): 가진 공격 무기 레벨 업은 안 거름 (합성 재료 2레벨)
    const keep = (id: string) => this.c.hero && !!ARMS[id] && ARMS[id].cat !== 'passive' && this.c.lv(id) > 0;
    const val = (id: string) => (keep(id) ? Number.POSITIVE_INFINITY : (this.estimate(id)?.gain ?? Number.POSITIVE_INFINITY));
    const rng = this.c.w.rng;
    for (let i = 0; i < out.length; i++) {
      if (parseFuse(out[i]) || !ARMS[out[i]] || val(out[i]) >= FEEL_G.floor || this.auUtility(out[i])) continue;
      const rest = cand.filter((x) => !out.includes(x.id));
      const ok = rest.filter((x) => val(x.id) >= FEEL_G.floor || !!this.auUtility(x.id));
      let pick = ok.length ? rng.weighted(ok, (x) => x.wt) : null;
      // 다 아래면 남은 것 중 가장 나은 것 (지금 카드보다 나을 때만)
      if (!pick && FEEL_G.fallbackBest)
        for (const x of rest) if (val(x.id) > val(pick?.id ?? out[i])) pick = x;
      if (!pick) continue;
      out[i] = pick.id;
      cand.splice(cand.indexOf(pick), 1);
    }
  }

  /** 측정용: 지금 몸들 (피해 속도 · 레벨 · 무기 수) */
  debugRoots(): { r: string; rate: number; L: number; n: number; T: number }[] {
    const c = this.c;
    const T = this.total();
    return c
      .attackOwned()
      .filter((x) => !c.parent.has(x))
      .map((r) => {
        const ms = c.bodyMembers(r);
        let rate = 0;
        for (const m of ms) rate += this.rate(m) ?? 0;
        return { r, rate, L: Math.max(...ms.map((m) => c.lv(m))), n: ms.length, T };
      });
  }

  /** 측정용: 이 무기 몫 (최근 피해 속도) */
  debugShare(id: string): number {
    return (this.rate(id) ?? 0) / Math.max(1e-9, this.total());
  }

  /** 측정용: 합성 A>B 의 재료 (A 몸 몫 · B 몫 · 합친 뒤 등급 · B 레벨) */
  debugFuse(a: string, b: string): { sA: number; sB: number; g: number; LB: number; LA: number } {
    const c = this.c;
    const T = Math.max(1e-9, this.total());
    let body = 0;
    for (const m of c.bodyMembers(a)) body += this.rate(m) ?? 0;
    const g = Math.min(c.lv(b), ...c.bodyMembers(a).map((m) => c.lv(m)));
    return { sA: body / T, sB: (this.rate(b) ?? 0) / T, g, LB: c.lv(b), LA: c.lv(a) };
  }

  /** 카드 칩: "화력 +N%" · 합성은 "이 몸 ×a~b · 판 +N%" (모르면 null). tier 1 작음 · 2 +6% 넘음 · 3 +15% 넘음 */
  chipInfo(id: string): { text: string; tier: 1 | 2 | 3 } | null {
    const e = this.estimate(id);
    if (!e) return null;
    const pct = Math.max(0, Math.round(e.gain * 100));
    const tier = e.gain >= 0.15 ? 3 : e.gain >= 0.06 ? 2 : 1;
    if (e.body) {
      const [lo, hi] = e.body;
      const m = hi > lo + 0.05 ? `×${lo.toFixed(1)}~${hi.toFixed(1)}` : `×${lo.toFixed(1)}`;
      return { text: `이 몸 ${m} · 판 +${pct}%`, tier };
    }
    // 개선 audit: 피해가 아닌 단계 (얼림 · 밀어내기 · 퍼짐 · 속도 · 유도) 는 "화력 +0%" 대신 그 말 그대로
    const u = this.auUtility(id);
    if (u?.pure) return { text: u.label, tier: u.keys.some((k) => AUDIT.cc.includes(k)) ? 2 : 1 };
    return { text: `화력 +${pct}%`, tier };
  }
  chip(id: string): string | null {
    return this.chipInfo(id)?.text ?? null;
  }

  // ─── 개선 audit ───

  /**
   * 레벨 업 카드의 다음 단계에 피해가 아닌 효과 (AUDIT.utility: 얼림 · 밀어내기 · 퍼짐 · 속도 · 유도) 가 있으면 그 키 · 글 (pure = 그것만).
   * 이런 카드는 죽은 카드 거르기에서 빼고 칩은 그 글 그대로. 고치기 전 (꼬리표 audit) · 새 무기 · 강화 · 합성은 null
   */
  auUtility(id: string): { keys: UpKey[]; label: string; pure: boolean } | null {
    const c = this.c;
    if (c.auOld || parseFuse(id)) return null;
    const spec = ARMS[id];
    if (!spec || spec.cat === 'passive') return null;
    const n = c.lv(id);
    if (n <= 0 || n >= MAX_LEVEL) return null;
    const up = c.lvfixUp(spec).up[n - 1];
    if (!up) return null;
    const all = Object.keys(up.d) as UpKey[];
    const keys = all.filter((k) => AUDIT.utility.includes(k) || (k === 'ttl' && AUDIT.holdKinds.includes(spec.kind)));
    return keys.length ? { keys, label: up.label, pure: keys.length === all.length } : null;
  }
}
