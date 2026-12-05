/**
 * 개선 unit (12-05, 유저: "기본 무기 딜을 초반엔 한 자리 ~ 두 자릿수 초반, 숫자가 크게 튀지 않게").
 * 도파민 모드 피해 단위: 기본 피해 (stats.tapDamage) 와 적 체력에 같은 배율 → 난이도는 그대로, 숫자만 작게.
 * 적 체력이 바뀌는 곳은 생성 (World.spawnEnemy) 뿐, 피해는 모두 tapDamage 또는 적 체력에서 나온다.
 * 혼자 Lv1 초당 딜 가운데 (weapon-audit 판) 42.5 → 10.6. 고치기 전 꼬리표 'unit'.
 */
export const UNIT = { mul: 0.25 };
