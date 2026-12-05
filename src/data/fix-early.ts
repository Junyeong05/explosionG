/**
 * 개선 early (12-06, 유저: "합성 없이 무기만 여러 개 골라도 초반부터 밸류가 다 높다" → "둘 다 같이 고쳐 봐").
 * 봇 48판: 무기 2 → 5 (웨이브 1 → 5) 에 적 잡는 시간 4.1 → 1.25초, 웨이브 12 까지 적이 판 절반을 못 넘음.
 * 무기 수 제한은 세기를 안 줄여서 (레벨이 몰림, docs/design/arm-count.md) 대신:
 *   1. 새 무기는 약하게 시작해 키워야 제 몫: 레벨별 피해 배율 RAMP (Lv3 부터 그대로)
 *   2. 적 체력 EARLY_HP (웨이브별: 초반 올리고 합성 뒤 중후반은 조금 낮춤, 표 끝 뒤로는 EARLY_TAIL)
 * 고치기 전 꼬리표 'early'.
 */
export const RAMP: readonly number[] = [1, 0.6, 0.8, 1, 1, 1];
export const EARLY_HP: readonly number[] = [1, 1, 1.1, 1.25, 1.35, 1.4, 1.4, 1.3, 1.15, 1, 0.88, 0.76, 0.66, 0.58, 0.52, 0.48];
/** 표 끝 뒤 웨이브 (합성이 덜 뛰는 만큼 중후반 체력도 조금 낮춤, 개선 fusej 와 같이) */
export const EARLY_TAIL = 0.45;
export const earlyHp = (wave: number): number => EARLY_HP[wave] ?? EARLY_TAIL;
