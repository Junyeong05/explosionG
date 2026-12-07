/**
 * 무기 다듬기 2차 · 줄 · 날붙이 · 떼 (11-28 유저: "기본 무기들 기본 퀄리티 향상", docs/design/weapon-polish-audit.md #6 #7 #8 #11 #16).
 * 모양(kind) 전체에 같은 규칙. RunConfig.fxOld 면 전 모습 그대로.
 * 시간은 초, 각도는 라디안, 거리는 px.
 */
import type { Enemy } from '../sim/types';

/**
 * 광선 (beam).
 * - 쿨 chargeCd 초 이상: charge 초 동안 빛이 모이고 조준선이 깜박인 뒤, fire 초 동안 화면 끝까지 꿰뚫는 한 방.
 *   줄 위 적마다 큰 숫자 하나 (피해 = 무기 dmg × dmgMul, 꿰뚫을 때마다 × falloff), knock 만큼 밀린다.
 *   쉬는 동안도 가장 단단한 적을 겨눈다
 * - 나머지: 표적을 바꿀 때 끝점이 sweep 초에 걸쳐 쓸고 가고, 끝점에서 불똥이 튄다
 */
export const BEAM = {
  chargeCd: 2,
  charge: 0.5,
  fire: 0.15,
  /** 쏜 뒤 지나간 줄이 남아 사라지는 시간 (그림만) */
  after: 0.25,
  /** 쏘고 나서 다음 충전까지 최소 */
  rest: 0.25,
  /** 한 방 피해 배율 (전 모습: 한 적에 붙어 오래 지질수록 세지는 줄기와 피해를 맞춘 값) */
  dmgMul: 0.35,
  /** 맞는 폭: 데이터 width × hitW + 적 반지름 */
  hitW: 1.6,
  knock: 150,
  /** 한 마리 꿰뚫을 때마다 피해 × falloff */
  falloff: 0.8,
  /** 합성 고리에 넘기는 배율 (줄기의 '오래 붙음' 대신) */
  fuseRamp: 2,
  sweep: 0.12,
  /** 이보다 오래 쉬었던 줄기는 무기 자리에서 뻗어 나간다 */
  idle: 0.25,
} as const;

/** 번개 (zap): 늘 붙은 촉수 대신 tick 초마다 한 번 방전 (피해도 그만큼 모아서). show 초 동안 번쩍 */
export const ZAP = { tick: 0.4, show: 0.13, phase: 0.18 } as const;

/**
 * 회전체 (saw): gap 초 간격으로 ±spread, seekAfter 초 뒤 아직 안 벤 가장 가까운 적(seekR 안, 같은 무기의 다른 날이 쫓는 적은 뒤로)으로
 * turn 만큼 꺾으며 쫓고, 수명 끝 back 초는 무기 자리로 돌아온다. 벤 적은 recut 초 동안 다시 안 벤다 (한 적 둘레를 맴돌며 갈지 않게).
 * 합성 v2 짝 규칙이 모는 날 · 궤도에 묶인 날은 빼고.
 */
export const SAW = { gap: 0.1, spread: 0.35, seekAfter: 0.4, seekR: 220, turn: 3, back: 0.5, backTurn: 14, recut: 2.2 } as const;

/**
 * 개선 sawback (12-07 유저: "부메랑이 날아갔다 돌아올 때 휙 돌아서 오고 속도가 바뀌는 게 이상하다").
 * 전: 끝 0.5초에 초당 14 라디안으로 확 돌고, 남은 시간 안에 닿으려 빠르기를 올렸다.
 * 지금: back 초 전부터 빠르기 그대로 큰 호를 그리며 돌아온다. 꺾는 정도 = turn + near × 빠르기 ÷ 거리
 * (가까울수록 더 꺾어 자리 둘레를 맴돌지 않음, near > 1 이면 늘 안쪽으로 감긴다). 못 닿았으면 수명을 maxBack 초까지 늘려 자리에 닿고 끝.
 */
export const SAW_BACK = { back: 1.0, turn: 2.6, near: 1.15, maxBack: 3 } as const;

/**
 * 개선 sawmode (12-07 움직임 점검 4묶음: 회전체 15 가 전부 쫓다 받침으로 돌아왔다).
 * return = 돌아옴 (부메랑 · 쌍날 원반), ricochet = 안 쫓고 곧게 가다 적 · 벽에 튕김 (공), orbit = 무리 가운데를 돎 (궤도 · 법륜),
 * roam = 쫓되 안 돌아오고 끝에 가던 쪽으로 옅어짐 (톱 · 표창 · 원반 · 고리, 표에 없으면 이것).
 */
export type SawMode = 'return' | 'ricochet' | 'roam' | 'orbit';
export const SAW_MODE: Readonly<Record<string, SawMode>> = {
  arm_sp_boomerang: 'return',
  arm_sp_yoyo: 'return',
  arm_sp_basket: 'ricochet',
  arm_sp_soccer: 'ricochet',
  arm_sp_saturn: 'orbit',
  arm_sp_wheel: 'orbit',
};
export const sawModeOf = (id: string | undefined): SawMode => SAW_MODE[id ?? ''] ?? 'roam';
/** fade 끝에 옅어지는 초 · bounceK 튈 때 빠르기 배 (minK 바닥, 공은 튈 때 가까운 다음 적 쪽으로) · orbit 반지름 (orbitRecut 같은 적 다시 베는 초) · 초당 라디안 · 가운데 따라가는 빠르기 · backFrac 돌아오기 = 수명 × 이 배 (SAW_BACK.back 상한) */
export const SAW_FX = { fade: 0.35, bounceK: 0.9, minK: 0.7, orbitR: 62, orbitW: 2.5, orbitFollow: 60, orbitRecut: 0.7, backFrac: 0.4 } as const;
/** 크게 그리는 회전체 (그림 px, 기본 24). 맞는 범위도 같은 배 (기본 14) */
export const SAW_SIZE: Readonly<Record<string, number>> = { arm_sp_star: 34, arm_sp_saturn: 36, arm_sp_wheel: 30 };

/**
 * 떼 (swarm): k 마리가 gap 초 간격 · 부채꼴(데이터 spread, 없으면 spread) 로 흩어져 각자 쫓는다 (데이터 homing, 없으면 homing).
 * 처음 boost 초는 부채꼴 그대로 뻗고 그 뒤 homing × turn 으로 점점 세게 꺾는다. 나는 동안도 한 마리마다 bite 안 적을 0.25초마다 갉는다.
 * 다 닿거나 maxFly 초가 지나면 적 위에서 한 구름이 된다 (그 뒤는 예전 구름).
 */
export const SWARM = { gap: 0.06, spread: 1.1, homing: 3.5, turn: 0.7, boost: 0.15, speed: 1.25, maxFly: 1.3, spot: 0.7, formFade: 0.3, bite: 14 } as const;

/**
 * 개선 crawl (12-07 움직임 점검 7묶음): 기는 떼 (개미 · 거미 · 뱀, 피라냐는 물결) 는 날벌레처럼 빙빙 돌지 않고
 * 바닥에 흩어진 채 가는 쪽으로 머리를 두고, 적 위에서는 제자리에서 떤다 (그림만).
 */
export const SWARM_CRAWL: ReadonlySet<string> = new Set(['arm_sw_ants', 'arm_sw_spiders', 'arm_sw_snakes', 'arm_sw_piranha']);

/** 주문 (spell): 마법진 → 걸린 적(분신 · 가속은 무기 자리) 빛줄기 thread 초. 시간 정지는 정지한 동안 구역이 푸르고 시계 고리 */
export const SPELL = { thread: 0.75, reach: 0.18, maxThreads: 14 } as const;

// ── 그리기가 읽는 상태 (Chaos.fxLines) ──────────────────────────

export interface BeamCharge {
  /** 0 쉼 · 1 충전 · 2 발사 */
  ph: 0 | 1 | 2;
  t0: number;
  next: number;
  ang: number;
  ex: number;
  ey: number;
}
export interface BeamSweep {
  fx: number;
  fy: number;
  t0: number;
  /** 마지막으로 표적에 붙어 있던 시각 · 그때 끝점 */
  on: number;
  ex: number;
  ey: number;
}
export interface SawSeek {
  hx: number;
  hy: number;
  sp: number;
  /** 벤 적 → 벤 시각 */
  cut: Map<number, number>;
  tgt: Enemy | null;
  back: boolean;
  /** 돌아오기 시작한 시각 (개선 sawback) */
  bt?: number;
  /** 개선 sawmode: 움직임 (없으면 예전 = return) */
  mode?: SawMode;
  /** orbit: 가운데 · 각 · 도는 중 */
  cx?: number;
  cy?: number;
  oa?: number;
  orb?: boolean;
}
export interface FlockMember {
  x: number;
  y: number;
  vx: number;
  vy: number;
  /** 나가는 시각 (떼가 나온 뒤 몇 초) */
  d: number;
  sp: number;
  ox: number;
  oy: number;
  on: boolean;
}
export interface Flock {
  m: FlockMember[];
  t0: number;
  /** 구름이 된 시각 (아직이면 -1) */
  formed: number;
  homing: number;
}
export interface SpellFx {
  spell: string;
  x: number;
  y: number;
  t: number;
  targets: Enemy[];
  /** 분신 · 가속: 빛줄기가 가는 무기 */
  mounts: string[];
  /** 시간 정지: 이때까지, 구역 윗변 */
  until: number;
  top: number;
}
