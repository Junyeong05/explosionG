/**
 * 무기 다듬기 2차 · 달리고 걷고 떠다니는 것 (11-28 유저: "다연발 미사일처럼 기본 무기들 기본 퀄리티 향상").
 * 점검 docs/design/weapon-polish-audit.md #2 돌격(stamp) · #3 소환수(walker) · #13 쓸기(sweep) · #18 정령(drone).
 * 무기마다가 아니라 모양(kind)마다 한 규칙. RunConfig.fxOld 면 전 모습 그대로.
 */

/** 돌격: 한 마리씩 늦게 나와 발 구르고, 느리게 출발해 가속, 앞쪽 가까운 적으로 꺾어 들이받고 옆으로 밀친다 */
export const STAMP = {
  /** 한 마리마다 늦게 나옴 (초) × 0.6~1.4 */
  gap: 0.14,
  /** 발 구르기 (제자리에서 땅을 차는 시간) */
  windup: 0.25,
  /** 출발 빠르기 → 최고 빠르기 (데이터 speed 배), 거기까지 걸리는 시간 */
  start: 0.3,
  top: 1.12,
  ramp: 0.4,
  /** 빠르기 흔들기 ± */
  speedJit: 0.08,
  /** 앞쪽 이 거리 안의 안 밟은 적으로 초당 이만큼 꺾는다 (위로 달리기 · 가로지르기), 처음 방향에서 이만큼까지 */
  look: 120,
  steerUp: 1.8,
  steerSide: 1.3,
  coneUp: 0.62,
  coneSide: 0.42,
  /** 위로 달리는 줄 간격 · 흔들기, 제 줄에서 옆으로 벗어나도 되는 만큼 (위로 · 가로) */
  laneGap: 40,
  laneJit: 4,
  laneUp: 8,
  laneSide: 12,
  /** 밟힌 적: 옆으로 밀침 (데이터 knock 가 있으면 그것), 앞쪽 섞음 */
  knock: 150,
  knockFwd: 1.2,
  /** 히트스톱: 돌격이 잠깐 멈춤 · 적이 잠깐 굳음, 다음 멈춤까지 최소 */
  stop: 0.05,
  stopGap: 0.16,
  held: 0.06,
} as const;

/** 소환수: 하나씩 늦게 ±30° 로 튀어나와 각자 빠르기로 흔들리며 가다, 가까우면 돌진해 들이받는다. 자폭은 부풀었다 터진다 */
/**
 * 개선 unitend (12-07 움직임 점검 8묶음: 소환수가 다 때리거나 시간이 다 되면 그 자리에서 뿅 사라졌다).
 * 근접은 마지막 한 대 뒤 exit 초 동안 돌아서 아래로 back px/s 물러나며 옅어진다, 시간이 다 된 소환수도 끝 exit 초에 옅어진다,
 * 자폭형 (근접 아님 · 폭발 있음) 은 못 닿고 시간이 다 되면 그 자리에서 터진다.
 */
/** 개선 train (12-07 움직임 점검 9묶음): 칸이 줄지어 가는 돌격 (전동차). 같은 높이 · 같은 빠르기 · 칸 간격 gap px, 안 꺾고 멈칫도 안 함 */
export const STAMP_TRAIN: ReadonlySet<string> = new Set(['arm_c_tram']);
export const TRAIN = { gap: 36 } as const;
/** 안 꺾게 한 만큼 혼자 든 판 딜을 전과 맞추는 배율 [Lv1, Lv3, Lv5] (weapon-audit OLDS=train 과 지금) */
export const TRAIN_K: Record<string, [number, number, number]> = { arm_c_tram: [1.13, 1.28, 1.72] };

export const UNIT_END = { exit: 0.4, back: 70 } as const;

export const WALKER = {
  /** 한 마리마다 늦게 (초) × 0.6~1.4 */
  gap: 0.11,
  /** 튀어나가는 각 (위에서 ±), 그 시간 · 빠르기 배 */
  pop: 0.52,
  popSec: 0.28,
  popSpeed: 1.6,
  /** 빠르기 ± */
  speedJit: 0.15,
  /** 초당 꺾기, 이 거리 안이면 곧장 */
  turn: 5,
  direct: 70,
  /** 흔들림 (옆으로 px · 초당 바퀴) */
  wobble: 5,
  wobbleHz: 2.2,
  /** 이 거리 안이면 돌진 (빠르기 배) */
  dashR: 60,
  dash: 1.7,
  /** 근접: 한 대마다 들이받고 물러남 (px) */
  recoil: 5,
  /** 자폭: 닿으면 이만큼 부풀었다 터진다 */
  swell: 0.22,
} as const;

/** 쓸기: 띠 하나가 아래에서 차오르다 가속해 물결치며 올라간다. 맞은 적은 밀려 올라갔다 옆으로 튕긴다 */
export const SWEEP = {
  /** 차오르는 시간 · 그동안 빠르기 (px/s) */
  rise: 0.3,
  riseSpeed: 70,
  /** 가속 시간 · 최고 빠르기 (데이터의 넓은 띠 220 · 좁은 공 300 배) */
  ramp: 0.35,
  top: 1.2,
  /** 물결 (px · 파장 px · 초당) */
  wave: 7,
  waveLen: 90,
  waveHz: 1.6,
  /** 맞은 적: 위로 (데이터 knock 없으면 이것), 옆으로 튕김 */
  lift: 110,
  bounce: 70,
  /** 좁은 공 (볼링 · 롤러): 핀처럼 옆으로 더 세게 */
  pinBounce: 150,
} as const;

/** 정령 · 드론: 도는 자리가 가까운 적 쪽으로 옮겨 가고, 쏠 때 반동, 정령마다 다른 리듬 */
export const DRONE = {
  /** 도는 자리: 적 아래 이만큼에 서려 한다, 옮기는 빠르기 (초당 비율), 방어선 위 이만큼 사이에서만 */
  below: 120,
  follow: 1.1,
  farY: 230,
  nearY: 70,
  /** 도는 둘레 (가로 · 세로 px) */
  rx: 46,
  ry: 22,
  /** 도는 빠르기 · 쏘는 간격 흔들기 ± */
  spin: 1.4,
  spinJit: 0.35,
  cdJit: 0.15,
  /** 쏠 때 뒤로 밀림 (px), 사라지는 빠르기 (초당) */
  recoil: 7,
  recoilDecay: 12,
} as const;

/** 쓸기 띠 색 (데이터에 색이 없어 그림 열쇠로) */
export const SWEEP_COLOR: Record<string, string> = {
  '🌊': '#4dd2ff',
  '💦': '#5ab8ff',
  '🏄': '#3ce0ff',
  '🏔️': '#dff4ff',
  '🏗️': '#ffc94d',
  '🎳': '#e8e8f0',
  '🛞': '#b8b2a0',
};

/** 두 각의 차 (-π ~ π) */
export function angDiff(a: number, b: number): number {
  let d = a - b;
  while (d > Math.PI) d -= Math.PI * 2;
  while (d < -Math.PI) d += Math.PI * 2;
  return d;
}

/** 넓은 쓸기 띠의 앞머리가 x 에서 얼마나 출렁이나 (sim 판정 · 그리기가 같이 쓴다) */
export function sweepWave(x: number, t: number): number {
  const ramp = Math.min(1, t / SWEEP.rise);
  return SWEEP.wave * ramp * Math.sin((x / SWEEP.waveLen + t * SWEEP.waveHz) * Math.PI * 2);
}

/** 돌격 · 소환수 · 쓸기 · 정령이 따로 갖는 움직임 상태 (Actor 를 늘리지 않으려고 id 로 둔다, Chaos.unitFx) */
export interface UnitFx {
  /** 처음 방향 · 지금 방향 (돌격 · 소환수) */
  base: number;
  head: number;
  /** 마지막으로 정한 빠르기 (밖에서 바꾸면 따라간다) · 기본 빠르기 */
  sp: number;
  speed: number;
  /** 빠르기 배 (저마다) · 흔들림 위상 */
  mul: number;
  ph: number;
  /** 돌격: 다음 히트스톱까지 · 소환수: 튀어나가는 남은 시간 */
  gap: number;
  /** 소환수: 마지막 흔들림 (옆으로 px) */
  wob: number;
  /** 정령: 겨눈 각 · 쏜 시각 (그리기) */
  aim: number;
  shot: number;
}

export const UFX0: UnitFx = { base: -Math.PI / 2, head: -Math.PI / 2, sp: 0, speed: 0, mul: 1, ph: 0, gap: 0, wob: 0, aim: -Math.PI / 2, shot: -9 };
