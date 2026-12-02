import { PUNCH } from '../data/fix-punch';
import { getEnemyDef } from '../data/lookup';
import type { SimEvent } from '../sim/events';
import type { Enemy } from '../sim/types';

/** 한 스텝의 묵직한 순간: 멈칫 · 흔들림 · 소리/진동 세기 */
export interface PunchMoment {
  /** 화면 멈칫 초 (0 = 이번엔 안 멈춤: 간격 상한) */
  stop: number;
  /** 흔들림에 더할 트라우마 (1초 상한을 넘으면 줄어든 값) */
  shake: number;
  /** 소리 · 진동 세기: 0 없음 · 1 작은 순간 · 2 큰 순간 · 3 보스 처치 (멈칫과 같이만) */
  heavy: number;
  /** 무엇 때문 (측정 · 미리보기 글): multi · chain · big · over · boss · bossKill · blast */
  why: string;
  /** 연쇄 이정표에 닿았으면 그 처치 수 (큰 고리용), 아니면 0 */
  mile: number;
  x: number;
  y: number;
}

/** 순간을 고르는 데 쓰는 판 상태 (World 가 이 꼴) */
export interface PunchWorld {
  time: number;
  activeBoss(): Enemy | null;
}

/**
 * 개선 punch: sim 이벤트 한 스텝 → 묵직한 순간 (data/fix-punch.ts). 화면 멈칫(히트스톱) 시계도 여기.
 * 연출만 고른다: sim 을 바꾸지 않고, 멈칫은 루프의 timeScale 에만 곱한다 (sim 결정론 그대로, SlowMo 와 같은 길).
 * DOM 이 없어 봇 측정(tools/meeting/punch.ts)도 같은 것을 쓴다.
 */
export class Punch {
  /** 멈칫 남은 시간 (실제 시간) */
  private left = 0;
  /** 마지막 멈칫이 끝난 뒤 지난 시간 */
  private since = 99;
  /** 흔들림 1초 상한 (새는 양동이: 더한 양, 초당 perSec 씩 샌다) */
  private used = 0;
  /** 멈춘 시간 몫 상한 (새는 양동이: 멈춘 초, 초당 share 씩 샌다, burst 까지) */
  private frozen = 0;
  /** window 초 안의 처치 시각 (판 시간) */
  private recent: number[] = [];
  /** 보스가 받은 피해 (0.5초) */
  private bossDmg: { t: number; a: number }[] = [];
  private lastBoss = -99;
  /** 멈칫 · 흔들림 횟수 (미리보기 글 · 측정) */
  stops = 0;

  reset(): void {
    this.left = 0;
    this.since = 99;
    this.used = 0;
    this.frozen = 0;
    this.recent.length = 0;
    this.bossDmg.length = 0;
    this.lastBoss = -99;
    this.stops = 0;
  }

  /** 지금 멈춰 있나 */
  get stopping(): boolean {
    return this.left > 0;
  }

  /** 실제 시간으로 줄어든다. 멈칫 중이면 0 (루프 · 그림 시간에 곱한다), 아니면 1 */
  update(realDt: number): number {
    this.used = Math.max(0, this.used - realDt * PUNCH.shake.perSec);
    this.frozen = Math.max(0, this.frozen - realDt * PUNCH.stop.share);
    if (this.left > 0) {
      this.left -= realDt;
      if (this.left <= 0) this.since = 0;
      return 0;
    }
    this.since += realDt;
    return 1;
  }

  /** 한 스텝의 이벤트 → 순간 (없으면 null). w = 그 스텝이 끝난 판, over = 이 스텝 처치 중 가장 크게 넘친 피해 (적 체력의 배, 그림 쪽이 안다) */
  step(events: readonly SimEvent[], w: PunchWorld, over = 0): PunchMoment | null {
    const P = PUNCH;
    const S = P.stop;
    const now = w.time;
    const boss = w.activeBoss();
    let kills = 0;
    let mile = 0;
    let big = false;
    let bossKill = false;
    let bossHit = 0;
    let blast = 0;
    let x = 0;
    let y = 0;
    for (const e of events) {
      switch (e.type) {
        case 'kill':
          kills++;
          this.recent.push(now);
          x = e.x;
          y = e.y;
          if (e.chainKills > mile && (P.milestones as readonly number[]).includes(e.chainKills)) mile = e.chainKills;
          if (!e.boss && getEnemyDef(e.kind).radius >= S.bigR) big = true;
          break;
        case 'bossKill':
          bossKill = true;
          x = e.x;
          y = e.y;
          break;
        case 'hit':
          if (boss && Math.abs(e.x - boss.x) < 3 && Math.abs(e.y - boss.y) < 3) bossHit += e.amount;
          break;
        case 'explosion':
          if (e.radius >= P.shake.bigBlast && e.radius > blast) {
            blast = e.radius;
            if (!kills) ((x = e.x), (y = e.y));
          }
          break;
        default:
          break;
      }
    }
    if (this.recent.length) this.recent = this.recent.filter((t) => now - t <= S.window);
    if (bossHit > 0) this.bossDmg.push({ t: now, a: bossHit });
    if (this.bossDmg.length) this.bossDmg = this.bossDmg.filter((b) => now - b.t <= 0.5);

    let stop = 0;
    let shake = 0;
    let heavy = 0;
    let why = '';
    if (bossKill) {
      // 보스 처치: 길게 멈춤 (흔들림 · 번쩍은 원래 있던 것)
      stop = S.bossKill;
      heavy = 3;
      why = 'bossKill';
    } else {
      if (mile) {
        const i = P.milestones.indexOf(mile as (typeof P.milestones)[number]);
        stop = Math.min(S.chainMax, S.chain + 0.0015 * i);
        shake = P.shake.chain + P.shake.perStep * i;
        heavy = mile >= 15 ? 2 : 1;
        why = 'chain';
      }
      const n = this.recent.length;
      if (n >= S.multi) {
        const s = Math.min(S.max, S.min + S.perKill * (n - S.multi));
        if (s > stop) stop = s;
        shake = Math.max(shake, P.shake.multi + P.shake.perKill * (n - S.multi));
        heavy = Math.max(heavy, n >= S.multi * 2 ? 2 : 1);
        why ||= 'multi';
        this.recent.length = 0;
      }
      if (big && !stop) {
        stop = S.big;
        shake = Math.max(shake, P.shake.big);
        heavy = Math.max(heavy, 1);
        why = 'big';
      }
      if (kills && over >= S.over && !stop) {
        stop = S.overSec;
        heavy = Math.max(heavy, 1);
        why = 'over';
      }
      if (boss && this.bossDmg.length && now - this.lastBoss >= S.bossGap) {
        let sum = 0;
        for (const b of this.bossDmg) sum += b.a;
        if (sum >= S.bossFrac * boss.maxHp) {
          stop = Math.max(stop, S.boss);
          shake = Math.max(shake, P.shake.boss);
          heavy = Math.max(heavy, 1);
          why ||= 'boss';
          if (!kills) ((x = boss.x), (y = boss.y));
          this.lastBoss = now;
          this.bossDmg.length = 0;
        }
      }
      if (blast) {
        const b = P.shake.blastK * (blast / 100);
        if (b > shake) {
          shake = b;
          why ||= 'blast';
        }
      }
    }
    if (stop <= 0 && shake <= 0) return null;
    // 멈칫: 끝나고 gap 초는 다시 안 멈춤 (보스 처치는 늘)
    let st = 0;
    if (stop > 0 && (bossKill || (this.left <= 0 && this.since >= S.gap && this.frozen + stop <= S.burst))) {
      st = stop;
      this.left = Math.max(this.left, stop);
      this.frozen += stop;
      this.stops++;
    }
    // 흔들림: 1초에 perSec 까지만
    const sh = Math.max(0, Math.min(shake, P.shake.perSec - this.used));
    this.used += sh;
    return { stop: st, shake: sh, heavy: st > 0 ? heavy : 0, why, mile, x, y };
  }
}
