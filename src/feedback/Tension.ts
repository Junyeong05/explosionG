import { BALANCE } from '../data/balance';
import { TENSION } from '../data/fix-tension';
import type { SimEvent } from '../sim/events';
import type { Enemy } from '../sim/types';

const LINE = BALANCE.field.defenseLineY;
const CELLS = Math.ceil(BALANCE.field.width / TENSION.tick.cell);

/** 긴장 신호를 고르는 데 쓰는 판 상태 (World 가 이 꼴) */
export interface TensionWorld {
  readonly enemies: readonly Enemy[];
  life: number;
  stats: { maxLife: number };
  time: number;
}

/** 소리 · 진동이 가져가는 몫 (Renderer.tensionTake) */
export interface TensionCue {
  /** 심장 박동 수 (마지막 목숨) */
  beat: number;
  /** 아슬 처치 수 */
  clutch: number;
  /** 깎인 목숨 */
  leak: number;
  /** 가까운 적이 있어 박동이 빠른가 */
  fast: boolean;
}

/** 한 스텝의 신호 (측정 · 시험): 선 눈금 칸 · 적 표시 · 심장 · 아슬 · 깎임 · 멈칫 */
export interface TensionMoment {
  ticks: number;
  marks: number;
  beat: boolean;
  clutch: number;
  clutchShown: number;
  leak: number;
  stop: number;
}

/** 아슬 글: 자리 · 이어 잡은 수 · 나이 · 커짐 시계 · 마지막 처치 판 시각 */
export interface ClutchTag {
  x: number;
  y: number;
  n: number;
  t: number;
  pop: number;
  at: number;
}

/**
 * 개선 tension: 판 상태 · sim 이벤트 → 방어선 앞 긴장 신호 (data/fix-tension.ts). 화면 멈칫 시계도 여기.
 * 연출만 고른다 (sim 을 바꾸지 않음). DOM 이 없어 봇 측정 (tools/meeting/tension.ts) 도 같은 것을 쓴다.
 */
export class Tension {
  /** 선 눈금: 칸마다 지금 보이는 가까움 (0~1, 적이 사라져도 tick.fall 로 내려간다) */
  readonly cells = new Float32Array(CELLS);
  /** 이번 프레임 칸마다 가까움 */
  private readonly want = new Float32Array(CELLS);
  /** 적 표시: 선 close 안 가장 가까운 적 (q = 가까움 0~1) */
  readonly marks: { x: number; y: number; r: number; q: number }[] = [];
  /** 아슬 글 */
  readonly tags: ClutchTag[] = [];
  /** 선 zone 안 가장 가까운 적의 가까움 (0 = 없음) */
  nearest = 0;
  /** 마지막 목숨인가 */
  last = false;
  /** 심장 박동 시계 (0 ~ 주기) */
  private heartT = 0;
  private heartOn = false;
  /** 멈칫 남은 실제 시간 · 마지막 아슬 멈칫 / 깎임 멈칫 뒤 */
  private left = 0;
  private clutchSince = 99;
  private leakSince = 99;
  private cue: TensionCue = { beat: 0, clutch: 0, leak: 0, fast: false };
  /** 멈칫 횟수 (미리보기 글 · 측정) */
  stops = 0;
  /** 이번 스텝 (측정): 아슬 · 새 글 · 깎임 · 멈칫 */
  private stepClutch = 0;
  private stepShown = 0;
  private stepLeak = 0;
  private stepStop = 0;

  reset(): void {
    this.cells.fill(0);
    this.want.fill(0);
    this.marks.length = 0;
    this.tags.length = 0;
    this.nearest = 0;
    this.last = false;
    this.heartT = 0;
    this.heartOn = false;
    this.left = 0;
    this.clutchSince = this.leakSince = 99;
    this.cue = { beat: 0, clutch: 0, leak: 0, fast: false };
    this.stops = 0;
    this.stepClutch = this.stepShown = this.stepLeak = this.stepStop = 0;
  }

  /** 실제 시간으로 줄어든다. 멈칫 중이면 0 (루프 · 그림 시간에 곱한다), 아니면 1 */
  update(realDt: number): number {
    this.clutchSince += realDt;
    this.leakSince += realDt;
    if (this.left > 0) {
      this.left -= realDt;
      return 0;
    }
    return 1;
  }

  /** 이벤트 하나 (아슬 · 깎임) → 글 · 멈칫 · 소리 몫. time = 판 시각 */
  note(e: SimEvent, time: number): void {
    if (e.type === 'clutch') {
      const C = TENSION.clutch;
      this.cue.clutch++;
      this.stepClutch++;
      // 이어 잡으면 같은 글의 ×N 이 오른다 (가까운 자리, link 초 안)
      let tag: ClutchTag | undefined;
      for (const g of this.tags) if (time - g.at <= C.link && Math.abs(g.x - e.x) < 90 && (!tag || g.at > tag.at)) tag = g;
      if (tag) {
        tag.n++;
        tag.at = time;
        tag.t = 0;
        tag.pop = 0;
        tag.x += (e.x - tag.x) * 0.35;
        tag.y += (e.y - tag.y) * 0.35;
      } else {
        if (this.tags.length >= 4) this.tags.shift();
        this.tags.push({ x: e.x, y: e.y, n: 1, t: 0, pop: 0, at: time });
        this.stepShown++;
      }
      if (e.d <= C.stopZone && this.clutchSince >= C.stopGap) this.stopFor(C.stop, 'clutch');
    } else if (e.type === 'leak') {
      this.cue.leak += e.damage;
      this.stepLeak += e.damage;
      if (this.leakSince >= TENSION.leak.gap) this.stopFor(TENSION.leak.stop, 'leak');
    }
  }

  private stopFor(sec: number, why: 'clutch' | 'leak'): void {
    if (why === 'clutch') this.clutchSince = 0;
    else this.leakSince = 0;
    if (sec > this.left) this.left = sec;
    this.stops++;
    this.stepStop = Math.max(this.stepStop, sec);
  }

  /** 프레임마다: 판 상태 → 선 눈금 · 적 표시 · 심장 (dt = 그림 시간, 멈칫 · 멈춤이면 0) */
  frame(w: TensionWorld, dt: number): void {
    const T = TENSION;
    const want = this.want;
    want.fill(0);
    this.marks.length = 0;
    let nearest = 0;
    const cell = T.tick.cell;
    for (const e of w.enemies) {
      if (e.dead || e.atWall) continue;
      const d = LINE - e.y;
      if (d > T.zone || d < -e.radius) continue;
      const q = Math.min(1, Math.max(0, 1 - d / T.zone));
      if (q > nearest) nearest = q;
      const a = Math.max(0, Math.floor((e.x - e.radius) / cell));
      const b = Math.min(CELLS - 1, Math.floor((e.x + e.radius) / cell));
      for (let i = a; i <= b; i++) if (q > want[i]) want[i] = q;
      if (d <= T.close) this.markAdd(e.x, e.y, e.radius, 1 - Math.max(0, d) / T.close);
    }
    this.nearest = nearest;
    // 눈금: 오를 땐 바로, 내려갈 땐 천천히
    const fall = T.tick.fall * dt;
    for (let i = 0; i < CELLS; i++) this.cells[i] = want[i] >= this.cells[i] ? want[i] : Math.max(want[i], this.cells[i] - fall);
    // 아슬 글 나이
    for (const g of this.tags) ((g.t += dt), (g.pop += dt));
    for (let i = this.tags.length - 1; i >= 0; i--) if (this.tags[i].t >= T.clutch.life) this.tags.splice(i, 1);
    // 마지막 목숨: 박동 (가까운 적이 있으면 빨리)
    this.last = w.stats.maxLife >= 2 && w.life > 0 && w.life <= 1;
    if (this.last) {
      const fast = nearest >= 1 - T.close / T.zone;
      const period = fast ? T.heart.fast : T.heart.period;
      // 마지막 목숨이 된 순간 첫 박동
      if (!this.heartOn && dt > 0) ((this.heartOn = true), this.cue.beat++);
      this.heartT += dt;
      if (this.heartT >= period) {
        this.heartT -= period;
        this.cue.beat++;
      }
      this.cue.fast = fast;
    } else ((this.heartT = 0), (this.heartOn = false));
  }

  /** 가장 가까운 max 마리만 (가까움 큰 것부터) */
  private markAdd(x: number, y: number, r: number, q: number): void {
    const M = this.marks;
    const max = TENSION.mark.max;
    if (M.length < max) M.push({ x, y, r, q });
    else {
      let lo = 0;
      for (let i = 1; i < M.length; i++) if (M[i].q < M[lo].q) lo = i;
      if (M[lo].q >= q) return;
      M[lo] = { x, y, r, q };
    }
  }

  /** 박동 세기 0~1 (쿵 · 짝 두 번, 그림용) */
  heartPulse(): number {
    if (!this.last) return 0;
    const t = this.heartT;
    const a = Math.exp(-((t / 0.07) ** 2));
    const b = 0.7 * Math.exp(-(((t - 0.2) / 0.07) ** 2));
    return Math.max(a, b);
  }

  /** 소리 · 진동 몫을 가져가고 비운다 */
  take(): TensionCue {
    const c = this.cue;
    this.cue = { beat: 0, clutch: 0, leak: 0, fast: c.fast };
    return c;
  }

  /** 측정 · 시험: 한 스텝 (update → 이벤트 → 프레임) 의 신호 */
  step(w: TensionWorld, events: readonly SimEvent[], dt: number): TensionMoment {
    this.stepClutch = this.stepShown = this.stepLeak = this.stepStop = 0;
    this.update(dt);
    for (const e of events) this.note(e, w.time);
    this.frame(w, dt);
    let ticks = 0;
    for (let i = 0; i < CELLS; i++) if (this.want[i] > 0) ticks++;
    this.take();
    return { ticks, marks: this.marks.length, beat: this.last, clutch: this.stepClutch, clutchShown: this.stepShown, leak: this.stepLeak, stop: this.stepStop };
  }
}
