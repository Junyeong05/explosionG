import { ART } from './artSkin';
import { CappedList } from '../../core/pool';
import { TAU, easeOutCubic } from '../../core/math';
import { LOOK, rgba, shade, toonColor } from '../palette';
import { FEEL_V } from '../../data/feel-v';
import { INK, band, starPath, stepA, tones } from './toon';

/**
 * 연출 전용 효과들. 전부 고정 용량(CappedList)이라 후반에 폭발이 수백 개 터져도 메모리·그리기 비용이 상한을 넘지 않는다.
 * 연출이라 Math.random 을 써도 된다 (sim 결정론과 무관).
 */

/** 색별 방사형 글로우 스프라이트 캐시. shadowBlur 대신 써서 모바일에서도 가볍게 */
export class GlowCache {
  private readonly cache = new Map<string, HTMLCanvasElement>();

  get(color: string): HTMLCanvasElement {
    const key = LOOK.toon ? `t${color}` : LOOK.flat ? `f${color}` : color;
    let c = this.cache.get(key);
    if (!c) {
      c = document.createElement('canvas');
      c.width = c.height = 64;
      const g = c.getContext('2d')!;
      if (LOOK.toon) {
        // 셀: 번지는 빛 대신 남색 테 낀 평평한 별 (제 색 · 가운데 밝은 칸). 번쩍 자리 크기의 1/3 쯤
        const t = tones(toonColor(color[0] === '#' ? color : '#ffffff'));
        starPath(g, 32, 32, 20, 8.5, 4, Math.PI / 4);
        g.lineJoin = 'miter';
        g.lineWidth = 3;
        g.strokeStyle = INK;
        g.stroke();
        g.fillStyle = t.mid;
        g.fill();
        starPath(g, 31, 31, 10, 4, 4, Math.PI / 4);
        g.fillStyle = t.hi;
        g.fill();
      } else if (LOOK.flat) {
        // 네온 빼기: 번지는 빛 대신 작고 단단한 색 원 + 어두운 테두리 (그 무기 색이 또렷하게)
        g.beginPath();
        g.arc(32, 32, 12, 0, Math.PI * 2);
        g.fillStyle = rgba(color, 0.9);
        g.fill();
        g.lineWidth = 2.5;
        g.strokeStyle = rgba(shade(color, 0.45), 0.9);
        g.stroke();
      } else {
        const grad = g.createRadialGradient(32, 32, 0, 32, 32, 32);
        grad.addColorStop(0, rgba(color, 1));
        grad.addColorStop(0.25, rgba(color, 0.5));
        grad.addColorStop(1, rgba(color, 0));
        g.fillStyle = grad;
        g.fillRect(0, 0, 64, 64);
      }
      this.cache.set(key, c);
    }
    return c;
  }
}

interface Ring {
  alive: boolean;
  x: number;
  y: number;
  r0: number;
  r1: number;
  t: number;
  life: number;
  color: string;
  width: number;
}

export class Rings {
  private readonly list: CappedList<Ring>;

  constructor(capacity: number) {
    this.list = new CappedList(capacity, () => ({ alive: false, x: 0, y: 0, r0: 0, r1: 0, t: 0, life: 1, color: '#fff', width: 1 }));
  }

  /** 읽힘 2 (12-06 미리보기): 고리 수명 배율 (빨리 옅게) */
  lifeK = 1;

  add(x: number, y: number, r0: number, r1: number, color: string, life: number, width: number): void {
    const r = this.list.spawn();
    r.x = x; r.y = y; r.r0 = r0; r.r1 = r1; r.t = 0; r.life = life * this.lifeK; r.color = color; r.width = width;
  }

  update(dt: number): void {
    for (const r of this.list.items) {
      if (!r.alive) continue;
      r.t += dt;
      if (r.t >= r.life) r.alive = false;
    }
  }

  draw(ctx: CanvasRenderingContext2D, glow: GlowCache): void {
    for (const r of this.list.items) {
      if (!r.alive) continue;
      const p = r.t / r.life;
      const rr = r.r0 + (r.r1 - r.r0) * easeOutCubic(p);
      if (LOOK.toon) {
        // 셀: 굵은 평평한 띠 + 남색 테, 알파는 계단으로 (번지는 빛 · 옅은 칠 없이)
        const w = Math.max(2, r.width * 1.5) * (1 - 0.55 * p);
        ART.skin = ART.byColor.get(r.color) ?? null;
        band(ctx, r.x, r.y, rr, w, r.color, stepA(1 - p));
        ART.skin = null;
        continue;
      }
      if (LOOK.flat) {
        // 네온 빼기: 빛나는 고리 대신 옅게 찬 원 + 그 색 테두리 (터진 자리 크기가 그대로 보이게)
        ctx.beginPath();
        ctx.arc(r.x, r.y, rr, 0, TAU);
        ctx.globalAlpha = 0.22 * (1 - p);
        ctx.fillStyle = r.color;
        ctx.fill();
        ctx.globalAlpha = 0.9 * (1 - p);
        ctx.strokeStyle = shade(r.color, 0.75);
        ctx.lineWidth = Math.max(1.5, r.width * (1 - p * 0.6));
        ctx.stroke();
        continue;
      }
      if (p < 0.45) {
        ctx.globalAlpha = (1 - p / 0.45) * 0.85;
        const s = rr * 2.4;
        ctx.drawImage(glow.get(r.color), r.x - s / 2, r.y - s / 2, s, s);
      }
      ctx.globalAlpha = 1 - p;
      ctx.strokeStyle = r.color;
      ctx.lineWidth = r.width * (1 - p * 0.6);
      ctx.beginPath();
      ctx.arc(r.x, r.y, rr, 0, TAU);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
  }

  clear(): void {
    for (const r of this.list.items) r.alive = false;
  }

  // ─── 개선 ident2 (data/fix-ident2.ts) ───
  private ident2Saved: [Ring, string][] = [];
  /** 그리기 앞: fn 이 색을 주면 잠깐 그 색으로 (고른 무기 집중: 다른 무기 터짐을 막만큼 어둡게). ident2Restore 로 되돌린다 */
  ident2Swap(fn: (color: string) => string | null): void {
    for (const r of this.list.items) {
      if (!r.alive) continue;
      const c = fn(r.color);
      if (!c) continue;
      this.ident2Saved.push([r, r.color]);
      r.color = c;
    }
  }
  ident2Restore(): void {
    for (const [r, c] of this.ident2Saved) r.color = c;
    this.ident2Saved.length = 0;
  }
  /** 같은 색을 나중에 받은 무기 (mark 가 0 아님): 테두리 위에 어두운 점선을 겹쳐 점선 고리로 (네온 뺀 판만) */
  ident2Marks(ctx: CanvasRenderingContext2D, mark: (color: string) => number, dash: readonly (readonly number[])[], gap: number): void {
    for (const r of this.list.items) {
      if (!r.alive) continue;
      const mk = mark(r.color);
      if (!mk) continue;
      const p = r.t / r.life;
      ctx.beginPath();
      ctx.arc(r.x, r.y, r.r0 + (r.r1 - r.r0) * easeOutCubic(p), 0, TAU);
      ctx.setLineDash(dash[mk] as number[]);
      ctx.globalAlpha = 0.9 * (1 - p);
      ctx.strokeStyle = shade(r.color, gap);
      ctx.lineWidth = Math.max(1.5, r.width * (1 - p * 0.6)) + 0.6;
      ctx.stroke();
    }
    ctx.setLineDash([]);
    ctx.globalAlpha = 1;
  }
}

interface Particle {
  alive: boolean;
  x: number;
  y: number;
  vx: number;
  vy: number;
  t: number;
  life: number;
  color: string;
}

export class Particles {
  private readonly list: CappedList<Particle>;
  private readonly colors = new Set<string>();

  constructor(capacity: number) {
    this.list = new CappedList(capacity, () => ({ alive: false, x: 0, y: 0, vx: 0, vy: 0, t: 0, life: 1, color: '#fff' }));
  }

  burst(x: number, y: number, count: number, color: string, speedMin: number, speedMax: number, life: number): void {
    this.colors.add(color);
    for (let i = 0; i < count; i++) {
      const p = this.list.spawn();
      const a = Math.random() * TAU;
      const sp = speedMin + Math.random() * (speedMax - speedMin);
      p.x = x; p.y = y;
      p.vx = Math.cos(a) * sp;
      p.vy = Math.sin(a) * sp;
      p.t = 0;
      p.life = life * (0.6 + Math.random() * 0.6);
      p.color = color;
    }
  }

  update(dt: number): void {
    const drag = Math.exp(-4 * dt);
    for (const p of this.list.items) {
      if (!p.alive) continue;
      p.t += dt;
      if (p.t >= p.life) {
        p.alive = false;
        continue;
      }
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.vx *= drag;
      p.vy *= drag;
    }
  }

  /** 색 × 알파 4단계로 묶어서 한 번에 stroke (드로우콜 절약) */
  draw(ctx: CanvasRenderingContext2D): void {
    if (LOOK.toon) return this.drawToon(ctx);
    ctx.lineWidth = 1.6;
    ctx.lineCap = 'round';
    for (const color of this.colors) {
      for (let band = 0; band < 4; band++) {
        let any = false;
        ctx.beginPath();
        for (const p of this.list.items) {
          if (!p.alive || p.color !== color) continue;
          const k = 1 - p.t / p.life;
          if (Math.min(3, Math.floor(k * 4)) !== band) continue;
          any = true;
          ctx.moveTo(p.x, p.y);
          ctx.lineTo(p.x - p.vx * 0.04, p.y - p.vy * 0.04);
        }
        if (!any) continue;
        ctx.globalAlpha = (band + 1) / 4;
        ctx.strokeStyle = color;
        ctx.stroke();
      }
    }
    ctx.globalAlpha = 1;
    if (this.colors.size > 48) this.colors.clear();
  }

  /**
   * 셀 파편: 날아가는 쪽으로 뾰족한 마름모 조각. 남색 테 → 제 색 (마지막 칸은 밝은 칸), 색 × 알파 3칸으로 묶어서 (드로우콜 절약)
   */
  private drawToon(ctx: CanvasRenderingContext2D): void {
    ctx.lineJoin = 'miter';
    for (const color of this.colors) {
      const t = tones(color[0] === '#' ? color : '#ffffff');
      ART.skin = ART.byColor.get(color) ?? null;
      for (let band = 0; band < 3; band++) {
        let any = false;
        ctx.beginPath();
        for (const p of this.list.items) {
          if (!p.alive || p.color !== color) continue;
          const k = 1 - p.t / p.life;
          if (Math.min(2, Math.floor(k * 3)) !== band) continue;
          any = true;
          const sp = Math.hypot(p.vx, p.vy) || 1;
          const ux = p.vx / sp;
          const uy = p.vy / sp;
          const L = (2.2 + Math.min(5, sp * 0.03)) * (0.55 + 0.45 * k);
          const W = 1.7 * (0.6 + 0.4 * k);
          ctx.moveTo(p.x + ux * L, p.y + uy * L);
          ctx.lineTo(p.x - uy * W, p.y + ux * W);
          ctx.lineTo(p.x - ux * L * 1.2, p.y - uy * L * 1.2);
          ctx.lineTo(p.x + uy * W, p.y - ux * W);
          ctx.closePath();
        }
        if (!any) continue;
        ctx.globalAlpha = (band + 1) / 3;
        ctx.strokeStyle = INK;
        ctx.lineWidth = 2.4;
        ctx.stroke();
        ctx.fillStyle = band === 0 ? t.lo : t.mid;
        ctx.fill();
      }
    }
    ART.skin = null;
    ctx.globalAlpha = 1;
    ctx.lineJoin = 'round';
    if (this.colors.size > 48) this.colors.clear();
  }

  clear(): void {
    for (const p of this.list.items) p.alive = false;
  }

  // ─── 개선 ident2 (data/fix-ident2.ts) ───
  private ident2Off: Particle[] = [];
  /** 줄 하나 (draw 와 같은 모양) */
  private ident2Path(ctx: CanvasRenderingContext2D, ps: Iterable<Particle>, band: number): boolean {
    let any = false;
    ctx.beginPath();
    for (const p of ps) {
      if (band >= 0 && Math.min(3, Math.floor((1 - p.t / p.life) * 4)) !== band) continue;
      any = true;
      ctx.moveTo(p.x, p.y);
      ctx.lineTo(p.x - p.vx * 0.04, p.y - p.vy * 0.04);
    }
    return any;
  }
  /** 그리기 앞: keep 에 없는 색 불똥은 잠깐 빼고 (draw 가 안 그림) 여기서 alpha 배로 옅게 그린다. ident2Restore 로 되돌린다 */
  ident2Dim(ctx: CanvasRenderingContext2D, keep: ReadonlySet<string>, alpha: number): void {
    const by = new Map<string, Particle[]>();
    for (const p of this.list.items) {
      if (!p.alive || keep.has(p.color)) continue;
      p.alive = false;
      this.ident2Off.push(p);
      let l = by.get(p.color);
      if (!l) by.set(p.color, (l = []));
      l.push(p);
    }
    ctx.lineWidth = 1.6;
    ctx.lineCap = 'round';
    for (const [color, ps] of by) {
      for (let band = 0; band < 4; band++) {
        if (!this.ident2Path(ctx, ps, band)) continue;
        ctx.globalAlpha = ((band + 1) / 4) * alpha;
        ctx.strokeStyle = color;
        ctx.stroke();
      }
    }
    ctx.globalAlpha = 1;
  }
  ident2Restore(): void {
    for (const p of this.ident2Off) p.alive = true;
    this.ident2Off.length = 0;
  }
  /** 같은 색을 나중에 받은 무기의 불똥: 어두운 점선을 겹쳐 점 불똥으로 */
  ident2Marks(ctx: CanvasRenderingContext2D, mark: (color: string) => number, dash: readonly (readonly number[])[], gap: number): void {
    for (const color of this.colors) {
      const mk = mark(color);
      if (!mk) continue;
      const ps = this.list.items.filter((p) => p.alive && p.color === color);
      if (!this.ident2Path(ctx, ps, -1)) continue;
      ctx.setLineDash(dash[mk].map((v) => v * 0.6));
      ctx.globalAlpha = 0.85;
      ctx.strokeStyle = shade(color, gap);
      ctx.lineWidth = 2;
      ctx.lineCap = 'butt';
      ctx.stroke();
    }
    ctx.setLineDash([]);
    ctx.globalAlpha = 1;
  }
}

/** 셀 폭발 한 송이: 겹친 원 몇 개 (밝은 심 · 제 색 · 그늘) → 톤이 한 칸씩 내려가고 → 연기 덩어리 3~6개로 흩어져 사라진다 */
interface Puff {
  alive: boolean;
  x: number;
  y: number;
  r: number;
  t: number;
  life: number;
  color: string;
  n: number;
  /** 덩어리마다 방향 · 거리 · 크기 */
  ang: Float32Array;
  dist: Float32Array;
  size: Float32Array;
}

const PUFF_MAX = 6;
const SMOKE = '#3b4050';
const SMOKE_HI = '#596074';

export class Puffs {
  private readonly list: CappedList<Puff>;

  constructor(capacity: number) {
    this.list = new CappedList(capacity, () => ({
      alive: false, x: 0, y: 0, r: 0, t: 0, life: 1, color: '#fff', n: 0,
      ang: new Float32Array(PUFF_MAX), dist: new Float32Array(PUFF_MAX), size: new Float32Array(PUFF_MAX),
    }));
  }

  /** r = 송이 반지름 (폭발 반경보다 작게: 적을 덮지 않게), n = 덩어리 수 (3~6) */
  add(x: number, y: number, r: number, color: string, life: number, n: number): void {
    const p = this.list.spawn();
    p.x = x; p.y = y; p.r = r; p.t = 0; p.life = life; p.color = color;
    p.n = Math.max(3, Math.min(PUFF_MAX, n));
    const rot = Math.random() * TAU;
    for (let i = 0; i < p.n; i++) {
      p.ang[i] = rot + (i / p.n) * TAU + (Math.random() - 0.5) * 0.8;
      p.dist[i] = 0.35 + Math.random() * 0.3;
      p.size[i] = 0.5 + Math.random() * 0.25;
    }
  }

  update(dt: number): void {
    for (const p of this.list.items) {
      if (!p.alive) continue;
      p.t += dt;
      if (p.t >= p.life) p.alive = false;
    }
  }

  draw(ctx: CanvasRenderingContext2D): void {
    for (const p of this.list.items) {
      if (!p.alive) continue;
      const k = p.t / p.life;
      const t = tones(p.color[0] === '#' ? p.color : '#ffffff');
      if (k < 0.42) {
        // 터짐: 0.13 동안 튀어 커지고 (ease-out, 살짝 넘침), 톤이 두 번 한 칸씩 내려간다 (밝은 심 → 제 색 → 그늘)
        const u = Math.min(1, k / 0.13);
        const s = u < 1 ? 0.35 + 0.8 * easeOutCubic(u) : 1.15 - 0.15 * Math.min(1, (k - 0.13) / 0.12);
        const step = k < 0.2 ? 0 : k < 0.32 ? 1 : 2;
        const R = p.r * s;
        ctx.globalAlpha = 1;
        const ink = 1.6 / Math.max(1, R);
        // 칸마다: [그늘, 제 색, 밝은 칸] 이 한 칸씩 어두워지고 밝은 칸이 줄어든다
        this.cloud(ctx, p, R, INK, ink, 0);
        this.cloud(ctx, p, R, step === 2 ? shade(t.lo, 0.75) : t.lo, 0, 0);
        this.cloud(ctx, p, R, step === 2 ? t.lo : t.mid, -0.14, -R * 0.08);
        this.cloud(ctx, p, R, step === 0 ? t.hi : step === 1 ? t.hi : t.mid, step === 0 ? -0.24 : -0.4, -R * 0.17);
        if (step === 0) {
          ctx.fillStyle = '#ffffff';
          ctx.beginPath();
          ctx.arc(p.x - R * 0.24, p.y - R * 0.24, R * 0.16, 0, TAU);
          ctx.fill();
        }
        continue;
      }
      // 흩어짐: 덩어리가 바깥 · 위로 밀려 나가며 작아지고, 알파는 세 칸으로 툭툭
      const q = (k - 0.42) / 0.58;
      const e = easeOutCubic(q);
      ctx.globalAlpha = q < 0.45 ? 1 : q < 0.75 ? 0.62 : 0.3;
      const early = q < 0.18;
      for (let i = 0; i < p.n; i++) {
        const d = p.r * (p.dist[i] * 0.8 + 0.75 * e);
        const bx = p.x + Math.cos(p.ang[i]) * d;
        const by = p.y + Math.sin(p.ang[i]) * d - p.r * 0.35 * e;
        const br = p.r * p.size[i] * (0.7 - 0.5 * q);
        if (br < 0.6) continue;
        ctx.fillStyle = INK;
        ctx.beginPath();
        ctx.arc(bx, by, br + 1.3, 0, TAU);
        ctx.fill();
        ctx.fillStyle = early ? t.lo : SMOKE;
        ctx.beginPath();
        ctx.arc(bx, by, br, 0, TAU);
        ctx.fill();
        if (br > 2) {
          ctx.fillStyle = early ? t.mid : SMOKE_HI;
          ctx.beginPath();
          ctx.arc(bx - br * 0.22, by - br * 0.22, br * 0.55, 0, TAU);
          ctx.fill();
        }
      }
    }
    ctx.globalAlpha = 1;
  }

  /** 송이 모양 (가운데 원 + 덩어리) 을 한 경로로 칠한다. grow = 반지름 비율 더하기, dx = 왼쪽 위로 밀기 */
  private cloud(ctx: CanvasRenderingContext2D, p: Puff, R: number, fill: string, grow: number, dx: number): void {
    ctx.fillStyle = fill;
    ctx.beginPath();
    const r0 = R * (0.62 + grow);
    ctx.moveTo(p.x + dx + r0, p.y + dx);
    ctx.arc(p.x + dx, p.y + dx, r0, 0, TAU);
    for (let i = 0; i < p.n; i++) {
      const bx = p.x + dx + Math.cos(p.ang[i]) * R * p.dist[i] * 0.8;
      const by = p.y + dx + Math.sin(p.ang[i]) * R * p.dist[i] * 0.8;
      const br = R * (p.size[i] + grow);
      if (br <= 0) continue;
      ctx.moveTo(bx + br, by);
      ctx.arc(bx, by, br, 0, TAU);
    }
    ctx.fill();
  }

  clear(): void {
    for (const p of this.list.items) p.alive = false;
  }
}

interface DamageNumber {
  alive: boolean;
  x: number;
  y: number;
  value: number;
  t: number;
  crit: boolean;
  color: string;
  /** 글자 크기 (px). 0 = 예전 (11 · 치명 15) — 체감 (V): 한 방이 클수록 크게 */
  size: number;
}

const NUMBER_LIFE = 0.65;
const MERGE_WINDOW = 0.15;
/** 체감 (V): 이 크기(px)보다 큰 숫자는 동시에 BIG_MAX 개까지 (data/feel-v.ts num) */
const BIG_MIN = FEEL_V.num.min;
const BIG_MAX = FEEL_V.num.big;
const MERGE_DIST2 = 26 * 26;

/** 피해 숫자 합치기: 가까운 곳에서 짧은 시간 안에 난 피해는 숫자 하나로 (기획서 성능 항목) */
export class DamageNumbers {
  private readonly list: CappedList<DamageNumber>;

  constructor(capacity: number) {
    this.list = new CappedList(capacity, () => ({ alive: false, x: 0, y: 0, value: 0, t: 0, crit: false, color: '', size: 0 }));
  }

  /**
   * color: 낸 무기 갈래 색 (도파민 모드, 비면 흰색). 색이 다른 숫자끼리는 안 합친다.
   * size: 글자 크기 (0 = 예전). 큰 숫자(BIG_MIN 보다 큰 것)는 동시에 BIG_MAX 개까지, 넘치면 작게
   */
  add(x: number, y: number, value: number, crit: boolean, color = '', size = 0): void {
    if (size > BIG_MIN) {
      let big = 0;
      for (const n of this.list.items) if (n.alive && n.size > BIG_MIN) big++;
      if (big >= BIG_MAX) size = BIG_MIN;
    }
    for (const n of this.list.items) {
      if (!n.alive || n.t > MERGE_WINDOW || n.color !== color) continue;
      const dx = n.x - x;
      const dy = n.y - y;
      if (dx * dx + dy * dy <= MERGE_DIST2) {
        n.value += value;
        n.crit ||= crit;
        n.size = Math.max(n.size, size);
        return;
      }
    }
    const n = this.list.spawn();
    n.x = x; n.y = y; n.value = value; n.t = 0; n.crit = crit; n.color = color; n.size = size;
  }

  update(dt: number): void {
    for (const n of this.list.items) {
      if (!n.alive) continue;
      n.t += dt;
      if (n.t >= NUMBER_LIFE) n.alive = false;
    }
  }

  draw(ctx: CanvasRenderingContext2D, font: string): void {
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.lineWidth = 3;
    ctx.strokeStyle = 'rgba(0,0,0,0.75)';
    for (const n of this.list.items) {
      if (!n.alive) continue;
      const p = n.t / NUMBER_LIFE;
      ctx.globalAlpha = p < 0.7 ? 1 : 1 - (p - 0.7) / 0.3;
      ctx.font = n.size > 0 ? `${n.crit || n.size > BIG_MIN ? 900 : 800} ${Math.round(n.crit ? Math.max(15, n.size) : n.size)}px ${font}` : n.crit ? `900 15px ${font}` : `800 11px ${font}`;
      const y = n.y - 22 * easeOutCubic(p);
      const text = String(Math.max(1, Math.round(n.value)));
      ctx.strokeText(text, n.x, y);
      ctx.fillStyle = n.crit ? '#ffd36b' : n.color || '#f2f4fa';
      ctx.fillText(text, n.x, y);
    }
    ctx.globalAlpha = 1;
  }

  clear(): void {
    for (const n of this.list.items) n.alive = false;
  }

  // ─── 개선 ident2 (data/fix-ident2.ts) ───
  private ident2Saved: [DamageNumber, string][] = [];
  /** 그리기 앞: fn 이 색을 주면 잠깐 그 색으로 (고른 무기 집중: 다른 무기 숫자를 어둡게). ident2Restore 로 되돌린다 */
  ident2Swap(fn: (color: string) => string | null): void {
    for (const n of this.list.items) {
      if (!n.alive) continue;
      const c = fn(n.color);
      if (!c) continue;
      this.ident2Saved.push([n, n.color]);
      n.color = c;
    }
  }
  ident2Restore(): void {
    for (const [n, c] of this.ident2Saved) n.color = c;
    this.ident2Saved.length = 0;
  }
}

interface Bolt {
  alive: boolean;
  pts: Float32Array;
  t: number;
  life: number;
  color: string;
}

const BOLT_POINTS = 7;

export class Bolts {
  private readonly list: CappedList<Bolt>;

  constructor(capacity: number) {
    this.list = new CappedList(capacity, () => ({ alive: false, pts: new Float32Array(BOLT_POINTS * 2), t: 0, life: 1, color: '#fff' }));
  }

  add(x1: number, y1: number, x2: number, y2: number, color: string, life: number): void {
    const b = this.list.spawn();
    const len = Math.hypot(x2 - x1, y2 - y1);
    const nx = -(y2 - y1) / (len || 1);
    const ny = (x2 - x1) / (len || 1);
    for (let i = 0; i < BOLT_POINTS; i++) {
      const k = i / (BOLT_POINTS - 1);
      const j = i === 0 || i === BOLT_POINTS - 1 ? 0 : (Math.random() * 2 - 1) * Math.min(14, len * 0.08);
      b.pts[i * 2] = x1 + (x2 - x1) * k + nx * j;
      b.pts[i * 2 + 1] = y1 + (y2 - y1) * k + ny * j;
    }
    b.t = 0;
    b.life = life;
    b.color = color;
  }

  update(dt: number): void {
    for (const b of this.list.items) {
      if (!b.alive) continue;
      b.t += dt;
      if (b.t >= b.life) b.alive = false;
    }
  }

  draw(ctx: CanvasRenderingContext2D): void {
    if (LOOK.toon) {
      // 셀 번개: 꺾인 지그재그 · 남색 테 · 제 색 띠 · 흰 심, 알파 계단
      ctx.lineJoin = 'miter';
      ctx.lineCap = 'butt';
      for (const b of this.list.items) {
        if (!b.alive) continue;
        ctx.globalAlpha = stepA(1 - b.t / b.life);
        ART.skin = ART.byColor.get(b.color) ?? null;
        ctx.beginPath();
        ctx.moveTo(b.pts[0], b.pts[1]);
        for (let i = 1; i < BOLT_POINTS; i++) ctx.lineTo(b.pts[i * 2], b.pts[i * 2 + 1]);
        for (const [w, c] of [[6.5, INK], [3.6, b.color], [1.3, '#ffffff']] as const) {
          ctx.strokeStyle = c;
          ctx.lineWidth = w;
          ctx.stroke();
        }
        ART.skin = null;
      }
      ctx.globalAlpha = 1;
      ctx.lineJoin = 'round';
      return;
    }
    ctx.lineJoin = 'round';
    for (const b of this.list.items) {
      if (!b.alive) continue;
      ctx.globalAlpha = 1 - b.t / b.life;
      ctx.strokeStyle = b.color;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(b.pts[0], b.pts[1]);
      for (let i = 1; i < BOLT_POINTS; i++) ctx.lineTo(b.pts[i * 2], b.pts[i * 2 + 1]);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
  }

  clear(): void {
    for (const b of this.list.items) b.alive = false;
  }
}

/** 트라우마 방식 화면 흔들림: 폭발 크기에 비례해 쌓이고 빠르게 식는다 */
export class Shake {
  trauma = 0;

  add(amount: number): void {
    this.trauma = Math.min(1, this.trauma + amount);
  }

  update(dt: number): void {
    this.trauma = Math.max(0, this.trauma - dt * 1.8);
  }

  offset(maxPx: number): [number, number] {
    const s = this.trauma * this.trauma * maxPx;
    return [(Math.random() * 2 - 1) * s, (Math.random() * 2 - 1) * s];
  }
}
