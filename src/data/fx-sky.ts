/**
 * 무기 다듬기 2차 · 하늘에서 오는 것 (11-28 유저: "기본 무기들 기본 퀄리티 향상")
 * 비(rain) · 낙하(drop) · 기둥(columns · column) · 벼락(strikes) · 폭풍(storm) · 운석 사건(event meteor).
 * 모두 갈래 규칙 (무기 id 없음). RunConfig.fxOld 면 전 모습 그대로.
 */

const DEG = Math.PI / 180;

/** 하늘에서 떨어지는 모습 (낙하물마다 하나, 그리기도 씀) */
export const SKY_LOOK = {
  /** 빗발: 많고 작은 것 (산성비 · 칼날 비 · 우박 …) 빠르고 가늘게, 같은 바람에 기울어 */
  drizzle: 1,
  /** 낙하: 보통 (피자 · 폭격기 · 고추 …) 돌며 흔들리다 곧게 */
  tumble: 2,
  /** 덩이: 큰 것 (낙석 · 낙하산 폭탄 · 중력 폭우) 천천히 나와 세게 가속, 먼지 */
  heavy: 3,
  /** 낙하 무기의 무거운 것 (망치 · 고래 · 닻 …): 가속 · 착지 납작 */
  slam: 4,
  /** 낙하 무기의 작은 것 (독수리 · 맹금): 옆에서 들어와 곡선으로 급강하 */
  swoop: 5,
  /** 운석 사건 */
  meteor: 6,
  /** 개선 skyfall: 낙하산 (같은 빠르기로 흔들리며 내려옴) */
  chute: 7,
  /** 개선 skyfall: 풍선 (느리게 바람 따라 흘러옴) */
  float: 8,
} as const;

/** 떨어지는 빠르기: 처음 · 가속 · 끝 (px/s, px/s²) */
export const SKY_FALL: Record<number, { v0: number; acc: number; vmax: number }> = {
  [SKY_LOOK.drizzle]: { v0: 340, acc: 1500, vmax: 1050 },
  [SKY_LOOK.tumble]: { v0: 190, acc: 1150, vmax: 820 },
  [SKY_LOOK.heavy]: { v0: 110, acc: 1300, vmax: 900 },
  [SKY_LOOK.slam]: { v0: 90, acc: 1450, vmax: 1000 },
  [SKY_LOOK.meteor]: { v0: 230, acc: 1250, vmax: 950 },
  [SKY_LOOK.chute]: { v0: 170, acc: 0, vmax: 170 },
  [SKY_LOOK.float]: { v0: 120, acc: 0, vmax: 120 },
};

/**
 * 개선 skyfall (12-07 움직임 점검 6묶음): 하늘 비 모양을 수 · 반경이 아니라 무기로 먼저 고른다.
 * chute 낙하산 폭탄 · float 부유 기뢰 (느리게 흔들리며) · formation 급강하 편대 (한쪽에서 V 자로 들어와 저마다 급강하)
 * bomber 폭격기 · 소이 폭격 (비행기가 가로지르며 그 아래로 차례로 떨굼) · erupt 화산 (표적 발밑 땅에서 솟음, 전엔 방어선에서 던짐)
 */
export type SkyMode = 'chute' | 'float' | 'formation' | 'bomber' | 'erupt';
export const SKY_WEAPON: Readonly<Record<string, SkyMode>> = {
  arm_a_para: 'chute',
  arm_a_balloons: 'float',
  arm_a_ducks: 'formation',
  arm_a_bomber: 'bomber',
  arm_pizza: 'bomber',
  arm_volcano: 'erupt',
};
/** planeY 비행 높이 · planeSpeed px/s · duckGap V 자 줄마다 늦게 (초) · duckV 줄마다 높이 · duckX 줄마다 뒤로 · slowTtl 느린 것 수명 · erupt 솟는 자리 (발밑 아래 · 옆) · 흔들림 (px, Hz) */
/** 혼자 든 판 딜을 전과 맞추는 배율 [Lv1, Lv3, Lv5] (weapon-audit OLDS=skyfall 과 지금, 나머지는 ±10% 안이라 1) */
export const SKY_K: Record<string, [number, number, number]> = { arm_a_balloons: [1.1, 1.49, 1.38] };
export const SKY_FX = { planeY: 46, planeSpeed: 340, duckGap: 0.09, duckV: 14, duckX: 18, slowTtl: 8, eruptDy: 40, eruptX: 22, chuteSway: 10, chuteHz: 1, floatSway: 14, floatHz: 0.6, floatDrift: 26 } as const;

/**
 * 비 (rain 17): 위에서 한 줄로 기차처럼 → 0~0.9초에 흩어 출발, 같은 바람에 5~15° 기울어 (시작 x ±40~120),
 * 가속하며 떨어진다. 적 하나에 최대 둘 (둘째는 첫째 바로 뒤), 같은 때 닿는 것끼리 28px 띄움. 맡은 적을 따라가다 0.6초 전 자리를 굳히고 0.35초 전 그림자 예고.
 */
export const RAIN = {
  /** 출발을 이 시간 안에 고르게 흩는다 (초) */
  spread: 0.9,
  /** 한 번 쏟을 때 바람 기울기 (rad): 크기 min~max, 방향은 판마다 */
  tiltMin: 5 * DEG,
  tiltMax: 15 * DEG,
  /** 한 알마다 기울기 흔들림 (rad) */
  tiltJit: 3 * DEG,
  /** 나오는 높이: 화면 위 이만큼에서 (0~jit 더 위) */
  startY: -30,
  startJit: 60,
  /** 적 하나를 맡는 알 수 */
  perEnemy: 2,
  /** 떨어질 자리끼리 띄움 (px): 닿는 시각이 sameT 초 안쪽인 것끼리 */
  gap: 28,
  sameT: 0.15,
  /** 같은 적의 둘째 알: 첫째 뒤 이만큼 (초, min~max) */
  followMin: 0.18,
  followMax: 0.38,
  /** 그림자 예고 (초) */
  warn: 0.35,
  /** 닿기 이만큼 전부터는 맡은 적을 따라가지 않고 자리를 굳힌다 (초) */
  lock: 0.6,
  /** 이만큼 많으면 빗발 */
  drizzleCount: 16,
  /** 폭발이 이만큼 크면 (또는 크기가 있으면) 덩이 */
  heavyRadius: 38,
  /** 한 알 빠르기 흔들림 (±) */
  speedJit: 0.12,
  /** 바닥에서 솟는 비(화산): 빠르기 흔들림, 출발 x 흩음 */
  lobSpeed: 420,
  lobJit: 0.1,
  lobX: 30,
} as const;

/**
 * 낙하 (drop 10): 일정 속도 직선 · 둘째가 줄 섬 → 천천히 나와 가속, 시차 · x 흩음, 착지에 납작.
 * 크기가 작은 것(독수리 · 맹금)은 옆에서 들어와 곡선으로 급강하.
 */
export const DROP = {
  /** 둘째부터 이만큼씩 늦게 (초, min~max) */
  gapMin: 0.12,
  gapMax: 0.3,
  /** 출발 x: 떨어질 자리에서 옆으로 (px, min~max, 방향 랜덤) */
  xMin: 20,
  xMax: 70,
  /** 나오는 높이 */
  startY: -60,
  startJit: 40,
  /** 그림자 예고 (초) · 이만큼 전부터 맡은 적을 따라가지 않고 자리를 굳힌다 */
  warn: 0.5,
  lock: 0.5,
  /** 이만큼 크기 미만이면 급강하 (크기 없음 = 26) */
  swoopSize: 34,
  /** 급강하: 걸리는 시간 (min~max), 출발 높이 (떨어질 자리 위로 min~max), 가속 지수 */
  swoopMin: 0.75,
  swoopMax: 0.95,
  swoopUpMin: 150,
  swoopUpMax: 230,
  swoopEase: 1.8,
  /** 둘 이상 떨어뜨릴 때 떨어질 자리끼리 띄움 (px) */
  gap: 40,
} as const;

/** 운석 사건 (event meteor): 비 규칙 그대로 (흩어 출발 · 기울기 · 가속 · 적 하나에 둘 · 28px · 그림자 예고) */
export const METEOR = {
  spread: 0.9,
  tiltMin: 8 * DEG,
  tiltMax: 18 * DEG,
  startY: -40,
  startJit: 60,
} as const;

/** 기둥 (columns 4 · column 3): 예고 없이 · 같은 x 에 겹침 → 0.3초 조준선, x 28px 띄움, 시차, 바닥 섬광 */
export const COLUMN = {
  /** 조준선 시간 (초): 끝나는 순간 기둥이 내리꽂혀 맞힌다 */
  aim: 0.3,
  /** 기둥이 남는 시간 (초) */
  hold: 0.42,
  /** 기둥끼리 x 띄움 (px) */
  gap: 28,
  /** 둘째 줄부터: 안 겹치는 x 가운데 가장 많이 꿰는 줄의 이만큼 이상 꿰는 줄 아무거나 */
  pick: 0.75,
  /** 한 줄씩 늦게 (초) × 흔들림 */
  stagger: 0.12,
  jitMin: 0.55,
  jitMax: 1.45,
} as const;

/** 벼락 (strikes 4): 동시에 → 한 줄기씩 시차, 떨어지기 전 바닥에 예고점 (맡은 적을 따라감) */
export const STRIKE = {
  /** 예고점 시간 (초) */
  warn: 0.3,
  /** 한 줄기씩 늦게 (초) × 흔들림 */
  gap: 0.13,
  jitMin: 0.6,
  jitMax: 1.4,
} as const;

/** 폭풍 (storm 3): 0.15초 메트로놈 → 간격을 흔든다 (가끔 연달아 두세 번, 평균은 그대로) */
export const STORM = {
  /** 연달아 칠 확률 · 그때 간격 */
  burst: 0.3,
  burstMin: 0.035,
  burstMax: 0.075,
  /** 보통 간격 */
  min: 0.1,
  max: 0.27,
} as const;
