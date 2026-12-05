import { SKY_LOOK } from './fx-sky';

/**
 * 나는 것 빠르기 한 번 더 낮추기 (12-05 유저, c11 실제 판을 보고: "총알들 속도나 보면 너무 빠른 것 같은 느낌이 들 때가 있다.
 * 너무 조잡하거나 난잡해 보이지 않게"). 개선 꼬리표 'artpace' (RunConfig.olds 에 넣으면 전 빠르기).
 *
 * 잰 것 (tools/themes/speeds.ts, c11 대표 무기 64 · Lv3 혼자 20초, 한 프레임 이동 90번째):
 *   망치 · 닻 1000 px/초 · 낙하산 850 · 독수리 690 · 총알 550~600 · 혼 550 · 던지는 것 440~600
 * 떨어지는 것이 가장 빨라서 (0.3초에 화면 반) 가장 많이 줄이고, 총알 · 혼은 조금. 쏘는 박자 · 사거리 · 피해는 그대로
 * (총알 수명은 사거리 ÷ 빠르기라 같은 데까지 간다).
 */
export const ART_PACE = {
  /** 떨어지는 것: 처음 · 가속 · 끝 빠르기에 모두 곱한다 (모양마다) */
  fall: {
    [SKY_LOOK.drizzle]: 0.8,
    [SKY_LOOK.tumble]: 0.8,
    [SKY_LOOK.heavy]: 0.72,
    [SKY_LOOK.slam]: 0.66,
    [SKY_LOOK.meteor]: 0.75,
  } as Record<number, number>,
  /** 급강하 (독수리 · 맹금): 걸리는 시간 배 */
  swoop: 1.25,
  /** 보통 탄 · 저격: fx-shots.ts 로 줄인 빠르기에 한 번 더 */
  bullet: 0.82,
  snipe: 0.85,
  /** 처치한 적의 혼이 정령에게 가는 빠르기 */
  soul: 0.75,
  /**
   * 초당 피해를 전과 맞추는 배 (tools/chaos/shot-check.ts, ART=1: 총알 무기 57 혼자 Lv3, 움직이는 적, 씨앗 셋 → 여섯).
   * 보통 탄 가운데 ×0.99 (그대로). 4% 넘게 빠진 것만 되돌린다
   */
  dmg: { arm_water: 1.12, arm_revolver: 1.06, arm_sl_alien: 1.07, arm_rifle: 1.05 } as Record<string, number>,
} as const;
