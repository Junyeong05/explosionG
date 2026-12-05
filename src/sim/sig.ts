import { ARMS } from '../data/chaos';
import { SIG, SIG_TRIM, VERB, sigOf, type SigVerb } from '../data/fix-sig';
import { dist2 } from '../core/math';
import type { Actor, Chaos } from './chaos';
import type { Enemy } from './types';
import type { World } from './World';

/**
 * 개선 sig: 무기마다 맛 하나 (data/fix-sig.ts). 판 규칙만, 그림은 render/fx/sigFx.ts 가 Enemy.sig 와 'sig' 이벤트를 보고 그린다.
 *
 * 부르는 곳:
 *   World.hitEnemy: pre (피해 배율: 표적 · 금 · 돌 · 달아오름 · 여섯째 · 처형 · 맛 값) → 피해 → post (맞힐 때 맛)
 *   World.killEnemy: kill (잡을 때 맛)
 *   World.moveEnemies: move (기절 · 묶임 · 늪 · 혼란 · 튕김)
 *   Chaos.update: update (출혈 · 독 · 시한폭탄 · 메아리 · 대전)
 *   Chaos.bullet / stepBullet: shot · step · drillHit (나는 길)
 * 맛이 낸 피해 (파편 · 폭탄 · 메아리 …) 는 조용한 연쇄 (quiet) 라 다시 맛을 부르지 않는다.
 */

/** 적에게 남는 맛 상태 (그림도 이것을 본다) */
export interface SigMark {
  mark: number;
  crack: number;
  bleed: number;
  bleedDps: number;
  bleedN: number;
  bleedSrc: string;
  poison: number;
  poisonN: number;
  poisonBase: number;
  poisonSrc: string;
  stun: number;
  slow: number;
  back: number;
  tether: number;
  tetherX: number;
  tetherY: number;
  tetherAgain: number;
  static: number;
  staticSrc: string;
  staticBase: number;
  stone: number;
  stoneN: number;
  stoneAgain: number;
  bomb: number;
  bombDmg: number;
  bombSrc: string;
  shrink: number;
  flat: number;
  hop: number;
  hopDmg: number;
  hopSrc: string;
  hopAgain: number;
  /** 기절 · 납작을 세는 맞힘 수 */
  hits: number;
}

const MARK0: SigMark = {
  mark: 0, crack: 0, bleed: 0, bleedDps: 0, bleedN: 0, bleedSrc: '', poison: 0, poisonN: 0, poisonBase: 0, poisonSrc: '',
  stun: 0, slow: 0, back: 0, tether: 0, tetherX: 0, tetherY: 0, tetherAgain: 0, static: 0, staticSrc: '', staticBase: 0,
  stone: 0, stoneN: 0, stoneAgain: 0, bomb: 0, bombDmg: 0, bombSrc: '', shrink: 0, flat: 0, hop: 0, hopDmg: 0, hopSrc: '', hopAgain: 0, hits: 0,
};

/** 'sig' 이벤트 (그림): verb 와 자리 */
export type SigFxKind = SigVerb | 'echoHit' | 'hopLand' | 'poisonPop' | 'bombPop' | 'staticArc' | 'drillHit';

interface ShotState {
  ox: number;
  oy: number;
  base: number;
  speed: number;
  ang: number;
  side: number;
  done: boolean;
  drill: Enemy | null;
  drillN: number;
  drillT: number;
  vx: number;
  vy: number;
}

export class Sig {
  /** 맛이 낸 연쇄 (다시 맛을 부르지 않는다) */
  private readonly quiet = new Set<number>();
  /** 같은 적 · 같은 무기 맞힘 효과 간격: `${적}:${무기}` → 시각 */
  private readonly gapAt = new Map<string, number>();
  /** 무기마다: 달아오름 단계 · 마지막 맞힘 · 여섯째 세기 */
  private readonly src = new Map<string, { ramp: number; last: number; n: number }>();
  private readonly echoes: { e: Enemy; src: string; dmg: number; at: number }[] = [];
  private readonly shots = new WeakMap<Actor, ShotState>();
  private staticT = 0;
  private busy = false;

  constructor(private readonly c: Chaos) {}

  private get w(): World {
    return this.c.w;
  }

  get on(): boolean {
    return !this.w.isOld('sig');
  }

  verbOf(src: string | undefined): SigVerb | undefined {
    return this.on ? sigOf(src) : undefined;
  }

  /** 맛이 띄운 탄 (p.sigq) 이 낸 연쇄: 다시 맛을 부르지 않는다 (Chaos.hit) */
  quietChain(id: number): void {
    this.quiet.add(id);
  }

  reset(): void {
    this.quiet.clear();
    this.gapAt.clear();
    this.src.clear();
    this.echoes.length = 0;
  }

  private st(e: Enemy): SigMark {
    return (e.sig ??= { ...MARK0 });
  }

  private srcState(src: string): { ramp: number; last: number; n: number } {
    let s = this.src.get(src);
    if (!s) this.src.set(src, (s = { ramp: 0, last: -9, n: 0 }));
    return s;
  }

  /** 그 무기의 한 번 피해 (맛이 낸 피해의 기준) */
  base(src: string): number {
    const spec = ARMS[src];
    if (!spec) return this.c.D;
    const p = this.c.eff(spec).p;
    const v = sigOf(src);
    // 맛 값 · 무기 맞춤도 맛이 낸 피해에 (pre 는 조용한 연쇄를 건너뛰므로 여기서)
    const k = v ? VERB[v].cost * (SIG_TRIM[src.slice(4)] ?? 1) : 1;
    return this.c.D * this.c.dmgMul(spec) * (p.dmg ?? p.dps ?? 1) * k;
  }

  private emit(verb: SigFxKind, x: number, y: number, src: string, x2 = x, y2 = y, n = 0): void {
    this.w.emit({ type: 'sig', verb, x, y, x2, y2, n, src });
  }

  /** 맛이 직접 주는 피해 (조용한 연쇄) */
  private hurt(e: Enemy, dmg: number, src: string): void {
    if (e.dead || dmg <= 0) return;
    const save = this.c.curSrc;
    this.c.curSrc = src;
    const id = this.w.newChain(1);
    this.quiet.add(id);
    this.busy = true;
    this.c.hit(e, dmg, {}, id);
    this.busy = false;
    this.c.curSrc = save;
  }

  private blast(x: number, y: number, r: number, dmg: number, src: string): void {
    const save = this.c.curSrc;
    this.c.curSrc = src;
    const id = this.w.newChain(1);
    this.quiet.add(id);
    this.c.boom(x, y, r, dmg, undefined, false, id);
    this.c.curSrc = save;
  }

  /** 맛이 띄우는 작은 탄 (조용함: p.sigq) */
  private shard(src: string, x: number, y: number, ang: number, speed: number, ttl: number, dmg: number, skip: Enemy | null, look: { emoji?: string; color?: string; size?: number; homing?: number; pierce?: number }): void {
    const save = this.c.curSrc;
    this.c.curSrc = src;
    const p = { tracer: look.emoji ? ('emoji' as const) : ('ball' as const), emoji: look.emoji, color: look.color ?? '#ffffff', size: look.size ?? 3, homing: look.homing, sigq: true };
    const a = this.c.add('bullet', x, y, { vx: Math.cos(ang) * speed, vy: Math.sin(ang) * speed, ttl, p, dmg, hits: true, left: look.pierce ?? 0 });
    if (a) {
      a.emoji = look.emoji ?? null;
      a.src = src;
      if (skip) a.hits!.add(skip.id);
    }
    this.c.curSrc = save;
  }

  private near(x: number, y: number, r: number, skip: Enemy | null, n = 99): Enemy[] {
    const out = this.w.enemiesNear(x, y, r).filter((q) => !q.dead && q !== skip && q.charm <= 0);
    out.sort((a, b) => dist2(x, y, a.x, a.y) - dist2(x, y, b.x, b.y));
    return out.slice(0, n);
  }

  /** 강인함: 웨이브가 오를수록 멈춤 맛이 짧아진다 (SIG.tough) */
  tough(): number {
    return Math.max(SIG.tough.min, 1 / (1 + SIG.tough.perWave * Math.max(0, this.w.wave - 1)));
  }

  private gapOk(e: Enemy, src: string, gap: number = SIG.gap): boolean {
    const k = `${e.id}:${src}`;
    const t = this.w.time;
    if ((this.gapAt.get(k) ?? -9) + gap > t) return false;
    this.gapAt.set(k, t);
    if (this.gapAt.size > 2000) for (const [kk, v] of this.gapAt) if (t - v > 3) this.gapAt.delete(kk);
    return true;
  }

  // ─── 피해 전 ───

  /** 피해 배율. 적 쪽 (표적 · 금 · 돌) 은 누가 쳐도, 무기 쪽 (맛 값 · 달아오름 · 여섯째 · 처형) 은 그 무기만 */
  pre(e: Enemy, src: string | undefined, dmg: number, chainId: number): number {
    if (!this.on) return dmg;
    const s = e.sig;
    if (s) {
      if (s.mark > 0) dmg *= SIG.mark.mul;
      if (s.crack > 0) dmg *= 1 + SIG.crack.per * s.crack;
      if (s.stone > 0) dmg *= SIG.stone.mul;
    }
    const v = sigOf(src);
    if (!v || !src) return dmg;
    if (this.quiet.has(chainId)) return dmg;
    dmg *= VERB[v].cost * (SIG_TRIM[src.slice(4)] ?? 1);
    const t = this.w.time;
    if (v === 'ramp') {
      const S = this.srcState(src);
      if (t - S.last > SIG.ramp.cool) S.ramp = 0;
      else if (t - S.last > 0.03) S.ramp = Math.min(SIG.ramp.max, S.ramp + 1);
      S.last = t;
      dmg *= 1 + SIG.ramp.per * S.ramp;
      if (S.ramp >= 4 && S.ramp % 4 === 0) this.emit('ramp', e.x, e.y, src, e.x, e.y, S.ramp / SIG.ramp.max);
    } else if (v === 'nth') {
      const S = this.srcState(src);
      if (t - S.last > 0.03) {
        S.n++;
        S.last = t;
        if (S.n % SIG.nth.n === 0) {
          dmg *= SIG.nth.mul;
          this.emit('nth', e.x, e.y, src);
        }
      }
    } else if (v === 'execute' && !e.def.boss && e.hp > dmg && e.hp - dmg < SIG.execute.th * e.maxHp) {
      this.emit('execute', e.x, e.y, src);
      dmg = e.hp + 0.01;
    }
    return dmg;
  }

  // ─── 맞힌 뒤 (살아 있을 때) ───

  post(e: Enemy, src: string | undefined, dmg: number, chainId: number): void {
    if (!this.on || e.dead || !src || this.busy || this.quiet.has(chainId)) return;
    const v = sigOf(src);
    if (!v || VERB[v].on !== 'hit') return;
    if (v === 'ramp' || v === 'nth' || v === 'execute') return;
    const boss = !!e.def.boss;
    const t = this.w.time;
    // 맞힘 효과 간격 (출혈 · 독은 쌓이는 맛이라 조금 더 자주)
    if (!this.gapOk(e, src, v === 'crack' ? SIG.crack.gap : SIG.gap)) return;
    const s = this.st(e);
    switch (v) {
      case 'mark':
        if (s.mark <= 0) this.emit('mark', e.x, e.y, src);
        s.mark = SIG.mark.sec;
        break;
      case 'crack':
        if (s.crack < SIG.crack.max) {
          s.crack++;
          this.emit('crack', e.x, e.y, src, e.x, e.y, s.crack);
        }
        break;
      case 'shatter':
        if (e.frozen > 0) {
          e.frozen = 0;
          this.emit('shatter', e.x, e.y, src);
          for (const q of this.near(e.x, e.y, SIG.shatter.r, e, 6)) this.hurt(q, this.base(src) * SIG.shatter.mul, src);
        }
        break;
      case 'bleed':
        s.bleedN = Math.min(SIG.bleed.max, (s.bleed > 0 ? s.bleedN : 0) + 1);
        s.bleedDps = Math.max(s.bleedDps * (s.bleed > 0 ? 1 : 0), (Math.min(dmg, this.base(src) * 2) * SIG.bleed.part) / SIG.bleed.sec);
        s.bleed = SIG.bleed.sec;
        s.bleedSrc = src;
        break;
      case 'poison':
        s.poisonN = Math.min(SIG.poison.max, (s.poison > 0 ? s.poisonN : 0) + 1);
        s.poisonBase = Math.max(this.base(src), s.poisonBase);
        s.poison = SIG.poison.sec;
        s.poisonSrc = src;
        if (s.poisonN >= SIG.poison.max) {
          s.poisonN = 0;
          s.poison = 0;
          this.emit('poisonPop', e.x, e.y, src);
          this.blast(e.x, e.y, SIG.poison.popR, s.poisonBase * SIG.poison.popMul, src);
        }
        break;
      case 'stun':
      case 'flat': {
        s.hits++;
        const every = v === 'stun' ? SIG.stun.every : SIG.flat.every;
        if (!boss && s.hits % every === 0) {
          if (v === 'stun') s.stun = SIG.stun.sec * this.tough();
          else s.flat = SIG.flat.sec * this.tough();
          e.pack = null;
          this.emit(v, e.x, e.y, src);
        }
        break;
      }
      case 'launch':
        if (!boss) {
          this.c.push(e, e.x + this.w.rng.range(-6, 6), e.y + 20, SIG.launch.force);
          this.emit('launch', e.x, e.y, src);
        }
        break;
      case 'pull':
        this.emit('pull', e.x, e.y, src);
        for (const q of this.near(e.x, e.y, SIG.pull.r, e, 6)) this.c.push(q, 2 * q.x - e.x, 2 * q.y - e.y, SIG.pull.force);
        break;
      case 'scatter':
        this.emit('scatter', e.x, e.y, src);
        for (const q of this.near(e.x, e.y, SIG.scatter.r, e, 6)) this.c.push(q, e.x, e.y, SIG.scatter.force);
        break;
      case 'echo':
        this.echoes.push({ e, src, dmg: dmg * SIG.echo.part, at: t + SIG.echo.delay });
        break;
      case 'slow':
        if (!boss) {
          if (s.slow <= 0) this.emit('slow', e.x, e.y, src);
          s.slow = SIG.slow.sec * this.tough();
          e.pack = null;
        }
        break;
      case 'confuse':
        if (!boss && s.back <= 0 && this.w.rng.chance(SIG.confuse.chance)) {
          s.back = SIG.confuse.sec * this.tough();
          e.pack = null;
          this.emit('confuse', e.x, e.y, src);
        }
        break;
      case 'bomb':
        if (s.bomb <= 0) {
          s.bomb = SIG.bomb.sec;
          s.bombDmg = Math.max(dmg, this.base(src)) * SIG.bomb.mul;
          s.bombSrc = src;
          this.emit('bomb', e.x, e.y, src);
        }
        break;
      case 'split': {
        this.emit('split', e.x, e.y, src);
        const col = this.c.eff(ARMS[src]).p.color;
        for (const q of this.near(e.x, e.y, 120, e, SIG.split.n)) {
          this.shard(src, e.x, e.y, Math.atan2(q.y - e.y, q.x - e.x), SIG.split.speed, SIG.split.ttl, this.base(src) * SIG.split.part, e, { color: col });
        }
        break;
      }
      case 'tether':
        if (!boss && s.tether <= 0 && s.tetherAgain <= 0) {
          s.tether = SIG.tether.sec * this.tough();
          s.tetherAgain = SIG.tether.again;
          s.tetherX = e.x;
          s.tetherY = e.y;
          e.pack = null;
          this.emit('tether', e.x, e.y, src);
        }
        break;
      case 'static':
        if (s.static <= 0) this.emit('static', e.x, e.y, src);
        s.static = SIG.static.sec;
        s.staticSrc = src;
        s.staticBase = this.base(src);
        break;
      case 'stone':
        if (!boss && s.stone <= 0 && s.stoneAgain <= 0) {
          s.stoneN++;
          if (s.stoneN >= SIG.stone.hits) {
            s.stoneN = 0;
            s.stone = SIG.stone.sec * this.tough();
            s.stoneAgain = SIG.stone.again;
            e.pack = null;
            this.emit('stone', e.x, e.y, src);
          }
        }
        break;
      case 'shrink':
        if (!boss && s.shrink < SIG.shrink.max) {
          s.shrink++;
          e.radius *= 1 - SIG.shrink.per;
          e.speed *= 1 - SIG.shrink.per;
          this.emit('shrink', e.x, e.y, src, e.x, e.y, s.shrink);
        }
        break;
      case 'hop':
        if (!boss && s.hop <= 0 && s.hopAgain <= 0) {
          s.hop = SIG.hop.sec;
          s.hopAgain = SIG.hop.again;
          s.hopDmg = this.base(src) * SIG.hop.part;
          s.hopSrc = src;
          e.pack = null;
          this.emit('hop', e.x, e.y, src);
        }
        break;
      case 'spread':
        if (e.burn > 0) {
          for (const q of this.near(e.x, e.y, SIG.spread.r, e, SIG.spread.n)) {
            if (q.burn > 0 || q.def.boss) continue;
            q.burn = Math.max(q.burn, 3);
            this.c.auBurnSet(q, src);
            this.emit('spread', e.x, e.y, src, q.x, q.y);
          }
        }
        break;
    }
  }

  // ─── 잡을 때 ───

  kill(e: Enemy, src: string | undefined, chainId: number): void {
    if (!this.on || !src || this.quiet.has(chainId)) return;
    const v = sigOf(src);
    if (!v || VERB[v].on !== 'kill') return;
    const b = this.base(src);
    const col = ARMS[src] ? this.c.eff(ARMS[src]).p.color : undefined;
    switch (v) {
      case 'corpse':
        this.emit('corpse', e.x, e.y, src);
        this.blast(e.x, e.y, SIG.corpse.r, b * SIG.corpse.mul, src);
        break;
      case 'raise':
        if (this.w.rng.chance(SIG.raise.chance)) {
          const q = this.near(e.x, e.y, 220, e, 1)[0];
          this.emit('raise', e.x, e.y, src);
          this.shard(src, e.x, e.y, q ? Math.atan2(q.y - e.y, q.x - e.x) : -Math.PI / 2, SIG.raise.speed, SIG.raise.ttl, b * SIG.raise.mul, e, { emoji: '💀', size: 12, homing: 4, pierce: SIG.raise.bites - 1 });
        }
        break;
      case 'soul': {
        const q = this.near(e.x, e.y, 260, e, 1)[0];
        if (!q) break;
        this.emit('soul', e.x, e.y, src, q.x, q.y);
        this.shard(src, e.x, e.y, Math.atan2(q.y - e.y, q.x - e.x), SIG.soul.speed, 1.2, b * SIG.soul.mul, e, { color: '#e8f4ff', size: 4, homing: 7 });
        break;
      }
      case 'splinter': {
        this.emit('splinter', e.x, e.y, src);
        const a0 = this.w.rng.range(0, Math.PI * 2);
        for (let i = 0; i < SIG.splinter.n; i++) this.shard(src, e.x, e.y, a0 + (i / SIG.splinter.n) * Math.PI * 2, SIG.splinter.speed, SIG.splinter.ttl, b * SIG.splinter.mul, e, { color: col, size: 2 });
        break;
      }
      case 'refire': {
        const cd = this.c.cooldowns.get(src) ?? 0;
        if (cd > 0) this.c.cooldowns.set(src, Math.max(cd * SIG.refire.left, cd - SIG.refire.most));
        const m = this.c.mountOf(src);
        this.emit('refire', m?.x ?? e.x, m?.y ?? e.y, src, e.x, e.y);
        break;
      }
      case 'nova':
        this.emit('nova', e.x, e.y, src);
        for (const q of this.near(e.x, e.y, SIG.nova.r, e, 8)) if (!q.def.boss) q.frozen = Math.max(q.frozen, SIG.nova.sec * this.tough());
        break;
      case 'ember': {
        this.emit('ember', e.x, e.y, src);
        const save = this.c.curSrc;
        this.c.curSrc = src;
        const id = this.w.newChain(1);
        this.quiet.add(id);
        this.w.addZone({ x: e.x, y: e.y, radius: SIG.ember.r, dps: b * SIG.ember.dps, ttl: SIG.ember.sec, chainId: id, source: 'exp' });
        this.c.curSrc = save;
        break;
      }
      case 'fear':
        this.emit('fear', e.x, e.y, src);
        for (const q of this.near(e.x, e.y, SIG.fear.r, e, 8)) {
          if (q.def.boss) continue;
          const s = this.st(q);
          s.back = Math.max(s.back, SIG.fear.sec * this.tough());
          q.pack = null;
        }
        break;
      case 'breed': {
        const emoji = ARMS[src]?.p.emoji ?? ARMS[src]?.emoji;
        this.emit('breed', e.x, e.y, src);
        for (let i = 0; i < SIG.breed.n; i++) {
          const q = this.near(e.x, e.y, 200, e, 2)[i];
          this.shard(src, e.x, e.y, q ? Math.atan2(q.y - e.y, q.x - e.x) : this.w.rng.range(0, Math.PI * 2), SIG.breed.speed, SIG.breed.ttl, b * SIG.breed.mul, e, { emoji, size: 8, homing: 5 });
        }
        break;
      }
    }
  }

  // ─── 움직임: 1 = 그대로, 0 = 멈춤, 음수 = 거슬러 오름 ───

  /** 멈추게 하는 맛이 걸려 있나 (제어 저항 게이지가 센다, World.moveEnemies) */
  stops(e: Enemy): boolean {
    const s = e.sig;
    return !!s && this.on && (s.stun > 0 || s.flat > 0 || s.stone > 0 || s.hop > 0 || s.tether > 0 || s.back > 0);
  }

  move(e: Enemy, dt: number): number {
    const s = e.sig;
    if (!s || !this.on || e.ccImmune > 0) return 1;
    if (s.stun > 0 || s.flat > 0 || s.stone > 0 || s.hop > 0) return 0;
    if (s.tether > 0) {
      // 묶인 자리로 당긴다 (밀려나도 줄 길이 18px 안)
      const dx = s.tetherX - e.x;
      const dy = s.tetherY - e.y;
      const d = Math.hypot(dx, dy);
      if (d > 18) {
        e.x += (dx / d) * Math.min(d - 18, 400 * dt);
        e.y += (dy / d) * Math.min(d - 18, 400 * dt);
      }
      return 0;
    }
    if (s.back > 0) return -0.6;
    if (s.slow > 0) return SIG.slow.mul;
    return 1;
  }

  // ─── 매 스텝 ───

  update(dt: number): void {
    if (!this.on) return;
    const t = this.w.time;
    // 메아리
    for (let i = this.echoes.length - 1; i >= 0; i--) {
      const q = this.echoes[i];
      if (q.at > t) continue;
      this.echoes.splice(i, 1);
      if (q.e.dead) continue;
      this.emit('echoHit', q.e.x, q.e.y, q.src);
      this.hurt(q.e, q.dmg, q.src);
    }
    this.staticT += dt;
    const arc = this.staticT >= SIG.static.tick;
    if (arc) this.staticT = 0;
    const charged: Enemy[] = [];
    for (const e of this.w.enemies) {
      const s = e.sig;
      if (!s || e.dead) continue;
      const dec = (k: 'mark' | 'stun' | 'slow' | 'back' | 'tether' | 'tetherAgain' | 'stone' | 'stoneAgain' | 'flat' | 'hopAgain' | 'static') => {
        if (s[k] > 0) s[k] = Math.max(0, s[k] - dt);
      };
      dec('mark');
      dec('stun');
      dec('slow');
      dec('back');
      dec('tether');
      dec('tetherAgain');
      dec('stone');
      dec('stoneAgain');
      dec('flat');
      dec('hopAgain');
      dec('static');
      if (s.bleed > 0) {
        s.bleed -= dt;
        this.hurt(e, s.bleedDps * s.bleedN * dt, s.bleedSrc);
        if (s.bleed <= 0) (s.bleedN = 0), (s.bleedDps = 0);
      }
      if (e.dead) continue;
      if (s.poison > 0) {
        s.poison -= dt;
        this.hurt(e, s.poisonBase * SIG.poison.part * s.poisonN * dt, s.poisonSrc);
        if (s.poison <= 0) s.poisonN = 0;
      }
      if (e.dead) continue;
      if (s.bomb > 0) {
        s.bomb -= dt;
        if (s.bomb <= 0) {
          this.emit('bombPop', e.x, e.y, s.bombSrc);
          this.blast(e.x, e.y, SIG.bomb.r, s.bombDmg, s.bombSrc);
        }
      }
      if (s.hop > 0) {
        s.hop -= dt;
        if (s.hop <= 0) {
          this.emit('hopLand', e.x, e.y, s.hopSrc);
          for (const q of this.near(e.x, e.y, SIG.hop.r, null, 6)) this.hurt(q, s.hopDmg, s.hopSrc);
        }
      }
      if (arc && s.static > 0 && !e.dead) charged.push(e);
    }
    // 대전: 전기 띤 적끼리 번개 (가까운 짝 하나씩)
    if (charged.length > 1) {
      const done = new Set<Enemy>();
      for (const a of charged) {
        if (done.has(a)) continue;
        let best: Enemy | null = null;
        let bd = SIG.static.r * SIG.static.r;
        for (const b of charged) {
          if (b === a || done.has(b)) continue;
          const d = dist2(a.x, a.y, b.x, b.y);
          if (d < bd) (bd = d), (best = b);
        }
        if (!best) continue;
        done.add(a);
        done.add(best);
        const S = a.sig!;
        this.emit('staticArc', a.x, a.y, S.staticSrc, best.x, best.y);
        this.hurt(a, S.staticBase * SIG.static.part, S.staticSrc);
        this.hurt(best, S.staticBase * SIG.static.part, S.staticSrc);
      }
    }
    if (this.quiet.size > 600) {
      const keep = [...this.quiet].slice(-300);
      this.quiet.clear();
      for (const k of keep) this.quiet.add(k);
    }
  }

  // ─── 나는 길 (탄) ───

  /** 탄이 나올 때 (Chaos.bullet) */
  shot(a: Actor): void {
    const v = this.verbOf(a.src);
    if (!v || VERB[v].on !== 'path' || a.p?.sigq) return;
    const sp = Math.hypot(a.vx, a.vy) || 1;
    const S: ShotState = { ox: a.x, oy: a.y, base: a.dmg, speed: sp, ang: Math.atan2(a.vy, a.vx), side: this.w.rng.chance(0.5) ? 1 : -1, done: false, drill: null, drillN: 0, drillT: 0, vx: 0, vy: 0 };
    this.shots.set(a, S);
    if (v === 'accel') {
      a.vx *= SIG.accel.from;
      a.vy *= SIG.accel.from;
      a.ttl *= 1.3;
    } else if (v === 'curve') {
      // 휘어 들어가도록 처음엔 바깥쪽으로
      const ang = S.ang - S.side * 0.55;
      a.vx = Math.cos(ang) * sp;
      a.vy = Math.sin(ang) * sp;
      a.ttl *= 1.25;
    }
  }

  /** 탄이 움직이기 전 (Chaos.stepBullet). true = 이번 스텝은 여기서 끝 (파고드는 중) */
  step(a: Actor, dt: number): boolean {
    const S = this.shots.get(a);
    if (!S) return false;
    const v = sigOf(a.src);
    const t = a.t;
    switch (v) {
      case 'wave': {
        const ang = S.ang + SIG.wave.amp * Math.sin(t * SIG.wave.freq) * S.side;
        a.vx = Math.cos(ang) * S.speed;
        a.vy = Math.sin(ang) * S.speed;
        break;
      }
      case 'curve': {
        const cur = Math.atan2(a.vy, a.vx);
        const sp = Math.hypot(a.vx, a.vy);
        const ang = cur + S.side * SIG.curve.turn * dt * (t < 0.6 ? 1 : 0.3);
        a.vx = Math.cos(ang) * sp;
        a.vy = Math.sin(ang) * sp;
        break;
      }
      case 'accel': {
        const k = Math.min(SIG.accel.top, SIG.accel.from + t * 2.6);
        const cur = Math.atan2(a.vy, a.vx);
        a.vx = Math.cos(cur) * S.speed * k;
        a.vy = Math.sin(cur) * S.speed * k;
        const d = Math.min(1, Math.hypot(a.x - S.ox, a.y - S.oy) / SIG.accel.far);
        a.dmg = S.base * (SIG.accel.dmgNear + (SIG.accel.dmgFar - SIG.accel.dmgNear) * d);
        break;
      }
      case 'close': {
        const d = Math.hypot(a.x - S.ox, a.y - S.oy);
        a.dmg = S.base * (d < SIG.close.near ? SIG.close.nearMul : d < SIG.close.mid ? 1 : SIG.close.farMul);
        break;
      }
      case 'fork':
        if (!S.done && t >= a.ttl * SIG.fork.at) {
          S.done = true;
          const cur = Math.atan2(a.vy, a.vx);
          const sp = Math.hypot(a.vx, a.vy);
          this.emit('fork', a.x, a.y, a.src);
          for (const k of [-1, 1]) {
            const b = this.c.bullet(a.src, a.x, a.y, cur + k * SIG.fork.spread, { ...(a.p ?? {}), sigq: true }, a.dmg * SIG.fork.part, sp * (a.ttl - t), 0);
            if (b) {
              b.vx = Math.cos(cur + k * SIG.fork.spread) * sp;
              b.vy = Math.sin(cur + k * SIG.fork.spread) * sp;
              b.ttl = a.ttl - t;
              for (const id of a.hits ?? []) b.hits?.add(id);
            }
          }
        }
        break;
      case 'return':
        if (!S.done && t >= a.ttl * SIG.return.at) {
          S.done = true;
          const sp = Math.hypot(a.vx, a.vy);
          const ang = Math.atan2(S.oy - a.y, S.ox - a.x);
          a.vx = Math.cos(ang) * sp;
          a.vy = Math.sin(ang) * sp;
          a.ttl = t + Math.hypot(S.oy - a.y, S.ox - a.x) / sp;
          a.hits?.clear();
          a.left = Math.max(a.left, 1);
          this.emit('return', a.x, a.y, a.src);
        }
        break;
      case 'drill':
        if (S.drill) {
          const e = S.drill;
          if (e.dead || S.drillN >= SIG.drill.ticks) {
            S.drill = null;
            a.vx = S.vx;
            a.vy = S.vy;
            return false;
          }
          a.x = e.x;
          a.y = e.y;
          S.drillT += dt;
          if (S.drillT >= SIG.drill.gap) {
            S.drillT = 0;
            S.drillN++;
            this.emit('drillHit', e.x, e.y, a.src);
            this.hurt(e, S.base * SIG.drill.part, a.src);
          }
          a.t -= dt;
          return true;
        }
        break;
    }
    return false;
  }

  /** 파고들기: 첫 적에 박힌다 (Chaos.stepBullet 맞힘 뒤). true = 박혔다 */
  drillHit(a: Actor, e: Enemy): boolean {
    const S = this.shots.get(a);
    if (!S || S.done || sigOf(a.src) !== 'drill' || e.dead) return false;
    S.done = true;
    S.drill = e;
    S.vx = a.vx;
    S.vy = a.vy;
    a.vx = a.vy = 0;
    a.left = Math.max(a.left, 1);
    this.emit('drill', e.x, e.y, a.src);
    return true;
  }
}
