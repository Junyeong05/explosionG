import { BALANCE } from '../data/balance';
import { TAP, type TapMode } from '../data/tap';
import type { Chaos } from './chaos';
import type { Enemy } from './types';

/** 탭 시안 (data/tap.ts): 탭 = 배선의 첫 방아쇠. 이은 무기는 원래대로도 쏘고, 탭한 자리에서 한 번 더 열린다 */
export class TapRoot {
  /** 탭에 이은 무기 (순서 = 열리는 순서) */
  kids: string[] = [];
  /** gather: 0~1 */
  gauge = 0;
  /** rally: 다시 누를 수 있기까지 */
  cd = 0;
  /** pop · rally: 다음에 열릴 이은 무기 */
  next = 0;
  /** rally: 지금 표시한 자리 */
  spot: { x: number; y: number; until: number } | null = null;
  /** 누른 수 (헛탭 빼고) · 탭이 연 수 */
  presses = 0;
  opens = 0;

  private tokens: number = TAP.pop.tokens;
  private since = 9;
  private openCd = 0;
  private budget = 0;
  private kills = 0;
  private readonly marks = new Map<Enemy, number>();
  private queue: { at: number; id: string; x: number; y: number; k: number }[] = [];

  constructor(private readonly c: Chaos, readonly mode: TapMode) {}

  link(ids: readonly string[]): void {
    this.kids = ids.slice(0, TAP.slots);
    this.next = 0;
  }

  /** gather: 장전된 이은 무기 수 */
  loaded(): number {
    return Math.min(this.kids.length, Math.floor(this.gauge * TAP.slots + 1e-6));
  }

  /** 누름. 아무 일도 안 났으면 false (헛탭) */
  press(x: number, y: number): boolean {
    const w = this.c.w;
    const fever = this.c.fever > 0 ? BALANCE.chaos.feverDamage : 1;
    if (this.mode === 'pop') {
      const P = TAP.pop;
      if (this.since < P.minGap) return false;
      this.since = 0;
      this.c.tapBlast(x, y, P.r, P.dmg * fever);
      if (this.tokens >= 1 && this.kids.length) {
        this.tokens--;
        this.push(this.kids[this.next++ % this.kids.length], x, y, P.k, 0);
      }
    } else if (this.mode === 'gather') {
      const G = TAP.gather;
      const n = this.loaded();
      if (n === 0) return this.dry(x, y);
      this.gauge = 0;
      this.c.tapBlast(x, y, G.r[n - 1], G.dmg[n - 1] * fever);
      for (let i = 0; i < n; i++) this.push(this.kids[i], x, y, G.k[n - 1], i);
    } else {
      const R = TAP.rally;
      if (this.cd > 0) return this.dry(x, y);
      this.cd = R.cd / (this.c.fever > 0 ? 2 : 1);
      this.spot = { x, y, until: w.time + R.ttl };
      this.marks.clear();
      for (const e of w.enemiesNear(x, y, R.r)) this.marks.set(e, w.time + R.ttl);
      this.budget = R.max;
      this.openCd = 0;
      this.c.tapBlast(x, y, R.r, R.dmg * fever);
    }
    this.presses++;
    return true;
  }

  private dry(x: number, y: number): false {
    this.c.w.emit({ type: 'dryTap', x, y });
    return false;
  }

  private push(id: string, x: number, y: number, k: number, i: number): void {
    this.queue.push({ at: this.c.w.time + 0.05 + i * TAP.gap, id, x, y, k });
  }

  /** rally: 표시된 적이 있으면 그 적들만 노린다 (Chaos.pickTarget) */
  filter(pool: Enemy[]): Enemy[] {
    if (this.marks.size === 0) return pool;
    const mk = pool.filter((e) => this.marked(e));
    return mk.length ? mk : pool;
  }

  marked(e: Enemy): boolean {
    return (this.marks.get(e) ?? 0) > this.c.w.time;
  }

  /** rally: 표시된 적이 맞음 (World.hitEnemy) */
  onHit(e: Enemy): void {
    if (this.mode !== 'rally' || this.budget <= 0 || this.openCd > 0 || !this.kids.length || !this.marked(e)) return;
    this.openCd = TAP.rally.every;
    this.budget--;
    this.push(this.kids[this.next++ % this.kids.length], e.x, e.y, TAP.rally.k, 0);
  }

  update(dt: number): void {
    const w = this.c.w;
    this.since += dt;
    this.cd = Math.max(0, this.cd - dt);
    this.openCd = Math.max(0, this.openCd - dt);
    this.tokens = Math.min(TAP.pop.tokens, this.tokens + TAP.pop.rate * dt * (this.c.fever > 0 ? 2 : 1));
    if (this.mode === 'gather') this.gauge = Math.min(1, this.gauge + (dt / TAP.gather.sec[Math.min(TAP.slots - 1, Math.floor(this.gauge * TAP.slots))] / TAP.slots) * this.c.gaugeRateMul() + (w.kills - this.kills) * TAP.gather.perKill);
    this.kills = w.kills;
    if (this.spot && this.spot.until <= w.time) this.spot = null;
    for (const [e, t] of this.marks) if (e.dead || t <= w.time) this.marks.delete(e);
    const due = this.queue.filter((q) => q.at <= w.time);
    if (!due.length) return;
    this.queue = this.queue.filter((q) => q.at > w.time);
    for (const q of due) if (this.c.openTap(q.id, q.x, q.y, q.k)) this.opens++;
  }
}
