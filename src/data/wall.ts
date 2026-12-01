/**
 * 벽 (12-01 유저: "선에 닿는 애들이 5마리 되면 끝나는데, 상대 유닛 수가 엄청 많아서 그렇게 가는 게 아쉽다.
 * 벽 쪽에 자체 방어 — 상대가 벽 공격 시 몇 % 데미지를 되돌려줌, 주기적으로 벽 근처에서 폭발, 번개가 튐 — 추가 합성 갈래로").
 * → "그거 상대들 공격으로 만들고, 벽 기능으로 바꾸고, 스탯들 추가, 방벽 추가하면 새 규칙들 쫙".
 *
 * 목숨 5 대신 벽 체력. 방어선에 닿은 적은 사라지지 않고 벽에 붙어 친다 (치울 때까지 계속).
 * RunConfig.wall 이 켤 때만 (미리보기에서 보고 괜찮으면 기본으로).
 */
export const WALL = {
  /** 벽 최대 체력 (목숨 5 자리) */
  hp: 100,
  /** 판 밖 강화 '내구' 1 (목숨 +1) = 벽 체력 + 이만큼 · 체력 회복 1 도 이만큼 */
  perLife: 20,
  /** 적 한 번 칠 때 피해 = 적 정의 leak × perLeak (일반 1 → 6, 보스 3 → 18) */
  perLeak: 6,
  /** 최종 보스가 칠 때 */
  finalBossHit: 40,
  /** 치는 간격 (초). 빠른 적 (속도 > fastSpeed) 은 fastEvery */
  every: 1.1,
  fastEvery: 0.75,
  fastSpeed: 60,
  /** 붙은 뒤 첫 한 방까지 */
  first: 0.35,
  /** 붙는 자리: 방어선 위로 반지름 × 이만큼 */
  stand: 0.75,
  /** 위로 이만큼 넘게 밀리면 (px/s) 벽에서 떨어진다 */
  unstick: 30,
  /** 금 가는 몫 (그림) */
  cracks: [0.75, 0.5, 0.25],
  /** 방벽 무기가 보는 벽 앞 거리 */
  reach: 80,
} as const;

/** 벽 강화 (강화 카드, 벽 켤 때만 뜬다). 레벨마다 */
export const WALL_UP = {
  /** 벽 보강: 최대 체력 +25% (고를 때 늘어난 만큼 채움) */
  hpPer: 0.25,
  /** 벽 수리: 초당 회복 */
  mendPer: 0.5,
  /** 가시 박기: 벽을 친 적이 받는 피해 (× 무기 피해 D) */
  thornPer: 2.5,
  /** 두꺼운 벽: 받는 피해 −12% (곱, 최대 5레벨 ×0.53) */
  bracePer: 0.12,
} as const;

/** 벽 켤 때만 뜨는 무기 · 강화 */
export const WALL_ONLY: ReadonlySet<string> = new Set([
  'arm_wa_thorn', 'arm_wa_wire', 'arm_wa_mines', 'arm_wa_frost', 'arm_wa_shield', 'arm_wa_moat',
  'arm_wl_hp', 'arm_wl_mend', 'arm_wl_thorn', 'arm_wl_brace',
]);
