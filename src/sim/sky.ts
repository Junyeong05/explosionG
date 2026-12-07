/**
 * 무기 다듬기 2차 · 하늘에서 떨어지는 것 (비 · 낙하 · 운석 사건). 수치는 data/fx-sky.ts.
 * 다듬은 낙하물만 SKY 에 상태가 있다 (없으면 예전 움직임). 그리기(chaosDraw)도 SKY 를 읽어 그림자 예고 · 모양을 고른다.
 */
import { clamp, dist2 } from '../core/math';
import { DROP, METEOR, RAIN, SKY_FALL, SKY_FX, SKY_LOOK, SKY_WEAPON } from '../data/fx-sky';
import { ART_PACE } from '../data/fx-artpace';
import type { WeaponParams } from '../data/chaos';
import type { Actor, Chaos } from './chaos';
import type { Enemy } from './types';

export interface SkyFall {
  /** SKY_LOOK */
  look: number;
  /** 빠르기 · 가속 · 끝 빠르기 */
  v: number;
  acc: number;
  vmax: number;
  /** 맡은 적과 그 적에서 떨어질 자리까지 (예고 전까지 따라간다) */
  e: Enemy | null;
  ox: number;
  oy: number;
  /** 마지막으로 정한 떨어질 자리 (밖에서 바꾸면 따라가기를 멈춘다: 합성 그림자 끌기) */
  lx: number;
  ly: number;
  /** 그림자 예고 시간 · 따라가기를 멈추는 시간 · 닿기까지 남은 시간 (초) */
  warn: number;
  lock: number;
  eta: number;
  /** 급강하: 출발점 · 걸리는 시간 · 들어온 쪽 (-1 왼쪽, 1 오른쪽) */
  x0: number;
  y0: number;
  dur: number;
  side: number;
}

/** 다듬은 낙하물의 상태 (낙하물 → 상태). 사라진 낙하물은 저절로 빠진다 */
export const SKY = new WeakMap<Actor, SkyFall>();

export interface SkyPick {
  x: number;
  y: number;
  e: Enemy | null;
  /** 늦게 출발 (초) */
  delay: number;
}

/**
 * 떨어질 자리 n 개.
 * 1) 맡을 적: 사거리 안 적 가운데 아직 cap 이 안 찬 아무 적 (다 찼으면 아무 적), 적이 없으면 빈 자리
 * 2) 늦는 시간: when(맡은 적들)
 * 3) 닿는 시각이 sameT 안쪽인 자리끼리 gap 보다 가까우면 옆으로 민다 (한꺼번에 겹쳐 터지지 않게)
 */
export function skyPicks(
  c: Chaos, n: number, range: number, cap: number, gap: number, first: Enemy | null,
  when: (es: readonly (Enemy | null)[]) => number[], sameT = Infinity,
): SkyPick[] {
  const w = c.w;
  const rng = w.rng;
  const W = w.field.width;
  const top = c.LINE - range;
  const pool = c.inZone(undefined, range);
  const used = new Map<number, number>();
  const es: (Enemy | null)[] = [];
  for (let i = 0; i < n; i++) {
    let e: Enemy | null = i === 0 && first ? first : null;
    if (!e && pool.length) {
      // 아직 cap 이 안 찬 적 가운데 아무나
      const ok = (q: Enemy): boolean => (used.get(q.id) ?? 0) < cap;
      let free = 0;
      for (const q of pool) if (ok(q)) free++;
      if (free > 0) {
        let k = rng.int(free);
        for (const q of pool) {
          if (!ok(q)) continue;
          if (k-- === 0) {
            e = q;
            break;
          }
        }
      } else e = pool[rng.int(pool.length)];
    }
    if (e) used.set(e.id, (used.get(e.id) ?? 0) + 1);
    es.push(e);
  }
  const ds = when(es);
  const out: SkyPick[] = [];
  const g2 = gap * gap;
  const nearest = (x: number, y: number, t: number): number => {
    let m = Infinity;
    for (const o of out) if (Math.abs(o.delay - t) < sameT) m = Math.min(m, dist2(x, y, o.x, o.y));
    return m;
  };
  for (let i = 0; i < n; i++) {
    const e = es[i];
    const t = ds[i] ?? 0;
    let x = e ? e.x : rng.range(40, W - 40);
    let y = e ? e.y : rng.range(top, c.LINE - 30);
    if (out.length && nearest(x, y, t) < g2) {
      let bx = x;
      let by = y;
      let bd = -1;
      for (let k = 0; k < 6 && bd < g2; k++) {
        const ang = rng.range(0, Math.PI * 2);
        const rr = gap * rng.range(1, 1.5);
        const cx = clamp(x + Math.cos(ang) * rr, 12, W - 12);
        const cy = clamp(y + Math.sin(ang) * rr, top, c.LINE - 20);
        const d = nearest(cx, cy, t);
        if (d > bd) {
          bd = d;
          bx = cx;
          by = cy;
        }
      }
      x = bx;
      y = by;
    }
    out.push({ x, y, e, delay: t });
  }
  return out;
}

/**
 * 비의 늦는 시간: 처음 맡은 알들은 spread 안에 고르게 흩고, 같은 적의 둘째 알은 첫째 바로 뒤 follow 초에 (언 적 · 불붙은 적을 이어 친다)
 */
function rainWhen(c: Chaos, es: readonly (Enemy | null)[], spread: number): number[] {
  const rng = c.w.rng;
  const occ = new Map<number, number>();
  const second = es.map((e) => {
    if (!e) return false;
    const o = (occ.get(e.id) ?? 0) + 1;
    occ.set(e.id, o);
    return o === 2;
  });
  const slots = second.filter((f) => !f).length;
  const firstAt = new Map<number, number>();
  let s = 0;
  return es.map((e, i) => {
    if (second[i] && e) return (firstAt.get(e.id) ?? 0) + rng.range(RAIN.followMin, RAIN.followMax);
    const d = (spread * (s++ + rng.range(0.1, 0.9))) / Math.max(1, slots);
    if (e && !firstAt.has(e.id)) firstAt.set(e.id, d);
    return d;
  });
}

/** 거리 d 를 빠르기 v 에서 가속 acc (끝 vmax) 로 가는 데 걸리는 시간 */
function etaOf(d: number, v: number, acc: number, vmax: number): number {
  if (d <= 0) return 0;
  if (v >= vmax || acc <= 0) return d / Math.max(1, v);
  const t1 = (vmax - v) / acc;
  const d1 = v * t1 + 0.5 * acc * t1 * t1;
  if (d1 >= d) return (-v + Math.sqrt(v * v + 2 * acc * d)) / acc;
  return t1 + (d - d1) / vmax;
}

/** 12-05 나는 것 빠르기 한 번 더 (fx-artpace.ts): 모양마다 배, 꼬리표 artpace 면 1 */
function pace(c: Chaos, look: number): number {
  return c.w.isOld('artpace') ? 1 : ART_PACE.fall[look] ?? 1;
}

/** 낙하물을 다듬은 움직임으로: 모양 · 맡은 적 · 늦게 출발 */
function launch(a: Actor, look: number, pk: SkyPick, delay: number, warn: number, k: number, lock = warn): SkyFall {
  const f = SKY_FALL[look] ?? SKY_FALL[SKY_LOOK.tumble];
  const s: SkyFall = {
    look, v: f.v0 * k, acc: f.acc * k, vmax: f.vmax * k,
    e: pk.e, ox: pk.e ? pk.x - pk.e.x : 0, oy: pk.e ? pk.y - pk.e.y : 0, lx: a.tx, ly: a.ty,
    warn, lock, eta: 0, x0: a.x, y0: a.y, dur: 0, side: 0,
  };
  s.eta = etaOf(Math.hypot(a.tx - a.x, a.ty - a.y), s.v, s.acc, s.vmax);
  SKY.set(a, s);
  a.t = -delay;
  return s;
}

/**
 * 한 걸음. true = 아직 떨어지는 중, false = 떨어질 자리에 닿음 (a 를 그 자리에 둔다: 부르는 쪽이 예전 착지 코드로 터뜨린다).
 * 예고 전까지 맡은 적을 따라가고, 예고(그림자)가 뜨면 자리를 굳힌다.
 */
export function skyMove(c: Chaos, a: Actor, dt: number): boolean {
  const s = SKY.get(a);
  if (!s) return false;
  const W = c.w.field.width;
  if (s.e && (a.tx !== s.lx || a.ty !== s.ly || s.e.dead || s.eta <= s.lock)) s.e = null;
  if (s.e) {
    a.tx = clamp(s.e.x + s.ox, 8, W - 8);
    a.ty = s.e.y + s.oy;
    s.lx = a.tx;
    s.ly = a.ty;
  }
  if (s.look === SKY_LOOK.swoop) {
    // 옆 높이에서 들어와 떨어질 자리 위에서 꺾여 내리꽂힌다 (이차 곡선, 갈수록 빠르게)
    s.eta = Math.max(0, s.dur - a.t);
    const u = clamp(a.t / s.dur, 0, 1);
    if (u >= 1) {
      a.x = a.tx;
      a.y = a.ty;
      return false;
    }
    const q = Math.pow(u, DROP.swoopEase);
    const cx = a.tx + s.side * 30;
    const cy = s.y0;
    const nx = (1 - q) * (1 - q) * s.x0 + 2 * (1 - q) * q * cx + q * q * a.tx;
    const ny = (1 - q) * (1 - q) * s.y0 + 2 * (1 - q) * q * cy + q * q * a.ty;
    a.vx = (nx - a.x) / Math.max(1e-3, dt);
    a.vy = (ny - a.y) / Math.max(1e-3, dt);
    a.x = nx;
    a.y = ny;
    return true;
  }
  s.v = Math.min(s.vmax, s.v + s.acc * dt);
  const dx = a.tx - a.x;
  const dy = a.ty - a.y;
  const d = Math.hypot(dx, dy);
  const k = s.v * dt;
  if (d <= k) {
    a.x = a.tx;
    a.y = a.ty;
    s.eta = 0;
    return false;
  }
  a.vx = (dx / d) * s.v;
  a.vy = (dy / d) * s.v;
  a.x += (dx / d) * k;
  a.y += (dy / d) * k;
  s.eta = etaOf(d - k, s.v, s.acc, s.vmax);
  return true;
}

/** 비의 모양: 많고 작으면 빗발, 크면 덩이, 나머지 보통 */
export function rainLook(p: WeaponParams, n: number, blast: number): number {
  if (n >= RAIN.drizzleCount) return SKY_LOOK.drizzle;
  if (blast >= RAIN.heavyRadius || p.size) return SKY_LOOK.heavy;
  return SKY_LOOK.tumble;
}

/** 비 (rain): 흩어 출발 · 같은 바람에 기울어 · 가속 · 적 하나에 둘 · 28px 띄움 · 그림자 예고 */
export function rainFire(c: Chaos, src: string, p: WeaponParams, n: number, blast: number, range: number, dmg: number): void {
  const w = c.w;
  const rng = w.rng;
  const W = w.field.width;
  const picks = skyPicks(c, n, range, RAIN.perEnemy, RAIN.gap, null, (es) => rainWhen(c, es, RAIN.spread), RAIN.sameT);
  // 개선 skyfall: 무기마다 모양 (낙하산 · 풍선 · 편대 · 폭격기 · 화산)
  const mode = w.isOld('skyfall') ? undefined : SKY_WEAPON[src];
  const look = mode === 'chute' ? SKY_LOOK.chute : mode === 'float' ? SKY_LOOK.float : rainLook(p, n, blast);
  const tilt = (rng.chance(0.5) ? 1 : -1) * rng.range(RAIN.tiltMin, RAIN.tiltMax);
  // 폭격기: 비행기 한 대가 가로지르고, 폭탄은 비행기가 그 x 위를 지날 때 떨어진다
  const dir = rng.chance(0.5) ? 1 : -1;
  const px0 = dir > 0 ? -40 : W + 40;
  if (mode === 'bomber') {
    const pl = c.add('plane', px0, SKY_FX.planeY, { vx: SKY_FX.planeSpeed * dir, dir, ttl: (W + 80) / SKY_FX.planeSpeed, left: -1 });
    if (pl && src === 'arm_a_bomber') pl.src = src;
  }
  // 편대: 앞장 (가운데) 부터 V 자로, 줄마다 조금 늦고 높게 · 뒤로
  const mid = (n - 1) / 2;
  for (let i = 0; i < n; i++) {
    const pk = picks[i];
    const delay = pk.delay;
    if (mode === 'formation') {
      const k = Math.abs(i - mid);
      const x0 = (dir > 0 ? -30 : W + 30) - dir * k * SKY_FX.duckX;
      const y0 = clamp(pk.y - DROP.swoopUpMax, 12, Math.max(12, pk.y - 60)) - k * SKY_FX.duckV;
      const fa = c.add('faller', x0, y0, { tx: pk.x, ty: pk.y, ttl: 5, p, emoji: p.emoji ?? '🦆', dmg, r: blast });
      if (!fa) continue;
      const s = launch(fa, SKY_LOOK.swoop, pk, k * SKY_FX.duckGap, DROP.warn, 1, DROP.lock);
      s.dur = rng.range(DROP.swoopMin, DROP.swoopMax) * (w.isOld('artpace') ? 1 : ART_PACE.swoop);
      s.side = -dir;
      s.eta = s.dur;
      if (c.fusion.active && c.fusion.has(src)) c.fusion.shot(src, fa);
      continue;
    }
    if (mode === 'bomber') {
      const fa = c.add('faller', pk.x, SKY_FX.planeY + 8, { tx: pk.x, ty: pk.y, ttl: 6, p, emoji: p.emoji ?? '💣', dmg, r: blast });
      if (!fa) continue;
      launch(fa, SKY_LOOK.tumble, pk, Math.max(0, ((pk.x - px0) * dir) / SKY_FX.planeSpeed), RAIN.warn, pace(c, SKY_LOOK.tumble), RAIN.lock);
      if (c.fusion.active && c.fusion.has(src)) c.fusion.shot(src, fa);
      continue;
    }
    if (p.fromBottom) {
      // 바닥에서 솟는 비 (화산): 같은 흩음 · 자리 규칙, 빠르기(높이)만 조금씩. 개선 skyfall: 표적 발밑 땅에서 솟는다
      const erupt = mode === 'erupt';
      const a = erupt
        ? c.lob('thrown', clamp(pk.x + rng.range(-SKY_FX.eruptX, SKY_FX.eruptX), 10, W - 10), Math.min(c.LINE, pk.y + SKY_FX.eruptDy), pk.x, pk.y, RAIN.lobSpeed * (1 + rng.range(-RAIN.lobJit, RAIN.lobJit)))
        : c.lob('thrown', clamp(pk.x + rng.range(-RAIN.lobX, RAIN.lobX), 10, W - 10), c.LINE + 20, pk.x, pk.y, RAIN.lobSpeed * (1 + rng.range(-RAIN.lobJit, RAIN.lobJit)));
      if (a) {
        a.p = { ...p, boom: blast };
        a.emoji = p.emoji ?? null;
        a.dmg = dmg;
        a.t = -delay;
      }
      continue;
    }
    const ang = tilt + rng.range(-RAIN.tiltJit, RAIN.tiltJit);
    const sy = RAIN.startY - rng.range(0, RAIN.startJit);
    const sx = pk.x - Math.tan(ang) * (pk.y - sy);
    const fa = c.add('faller', sx, sy, { tx: pk.x, ty: pk.y, ttl: mode === 'chute' || mode === 'float' ? SKY_FX.slowTtl : 5, p, emoji: p.emoji ?? '☄️', dmg, r: blast });
    if (!fa) continue;
    launch(fa, look, pk, delay, RAIN.warn, (1 + rng.range(-RAIN.speedJit, RAIN.speedJit)) * pace(c, look), RAIN.lock);
    if (c.fusion.active && c.fusion.has(src)) c.fusion.shot(src, fa);
  }
}

/** 낙하 (drop): 첫째는 고른 적, 나머지는 다른 적 · 시차 · x 흩음. 작은 것은 옆에서 급강하, 큰 것은 가속해 쿵 */
export function dropFire(c: Chaos, src: string, p: WeaponParams, first: Enemy, n: number, range: number, dmg: number): void {
  const w = c.w;
  const rng = w.rng;
  const W = w.field.width;
  // 둘째부터 DROP.gapMin~Max 씩 늦게 (모두 서로 띄움)
  const picks = skyPicks(c, n, range, 1, DROP.gap, first, (es) => {
    let d = 0;
    return es.map((_, i) => (i > 0 ? (d += rng.range(DROP.gapMin, DROP.gapMax)) : 0));
  });
  const swoop = (p.size ?? 26) < DROP.swoopSize;
  const r = (p.radius ?? 80) + (p.boom ?? 0);
  for (let i = 0; i < n; i++) {
    const pk = picks[i];
    const delay = pk.delay;
    const o = { tx: pk.x, ty: pk.y, ttl: 5, p, emoji: p.emoji ?? '🔨', dmg, r };
    let fa: Actor | null;
    if (swoop) {
      const side = rng.chance(0.5) ? -1 : 1;
      const x0 = side < 0 ? -30 : W + 30;
      const y0 = clamp(pk.y - rng.range(DROP.swoopUpMin, DROP.swoopUpMax), 12, Math.max(12, pk.y - 60));
      fa = c.add('faller', x0, y0, o);
      if (fa) {
        const s = launch(fa, SKY_LOOK.swoop, pk, delay, DROP.warn, 1, DROP.lock);
        s.dur = rng.range(DROP.swoopMin, DROP.swoopMax) * (c.w.isOld('artpace') ? 1 : ART_PACE.swoop);
        s.side = side;
        s.eta = s.dur;
      }
    } else {
      const sx = pk.x + (rng.chance(0.5) ? -1 : 1) * rng.range(DROP.xMin, DROP.xMax);
      fa = c.add('faller', sx, DROP.startY - rng.range(0, DROP.startJit), o);
      if (fa) launch(fa, SKY_LOOK.slam, pk, delay, DROP.warn, pace(c, SKY_LOOK.slam), DROP.lock);
    }
    if (fa && c.fusion.active && c.fusion.has(src)) c.fusion.shot(src, fa);
  }
}

/** 운석 사건: 비 규칙 그대로 */
export function meteorFire(c: Chaos, n: number, range: number): void {
  const rng = c.w.rng;
  const picks = skyPicks(c, n, range, RAIN.perEnemy, RAIN.gap, null, (es) => rainWhen(c, es, METEOR.spread), RAIN.sameT);
  const tilt = (rng.chance(0.5) ? 1 : -1) * rng.range(METEOR.tiltMin, METEOR.tiltMax);
  for (let i = 0; i < n; i++) {
    const pk = picks[i];
    const delay = pk.delay;
    const ang = tilt + rng.range(-RAIN.tiltJit, RAIN.tiltJit);
    const sy = METEOR.startY - rng.range(0, METEOR.startJit);
    const a = c.add('meteor', pk.x - Math.tan(ang) * (pk.y - sy), sy, { tx: pk.x, ty: pk.y, ttl: 5 });
    if (a) launch(a, SKY_LOOK.meteor, pk, delay, RAIN.warn, (1 + rng.range(-RAIN.speedJit, RAIN.speedJit)) * pace(c, SKY_LOOK.meteor), RAIN.lock);
  }
}
