/**
 * 개선 tossblast (12-07 움직임 점검 5묶음: 투척 18 이 전부 통통 튕겨 다음 적으로 가고 폭발은 다 24px 이하였다).
 * 한 번 터지는 것 (수류탄 · 병 · 통 · 석상 · 덩이) 은 안 튕기고 떨어진 자리에서 p.boom 그대로 한 번 터진다.
 * 튕김 레벨 업은 폭발 범위 perBounce 씩으로 바뀐다. 불 붙는 병 · 통은 불 장판 (반경 × fireR, fireTtl 초, 초당 피해 = 한 방 × fireDps).
 * 튕겨도 되는 것 (쇳덩이 · 철판 · 도끼 · 벽돌 · 쌍 수류탄 · 투척 단검) 은 그대로.
 */
export const TOSS_ONE: ReadonlySet<string> = new Set([
  'arm_cat',
  'arm_monkey',
  'arm_octopus',
  'arm_th_melon',
  'arm_th_molotov',
  'arm_th_snowball',
  'arm_th_tomato',
  'arm_th_garlic',
  'arm_th_pinata',
  'arm_th_barrel',
  'arm_th_cake',
  'arm_th_moai',
]);
export const TOSS_FIRE: ReadonlySet<string> = new Set(['arm_th_molotov', 'arm_th_barrel']);
export const TOSS_FX = { perBounce: 10, boomK: 1.3, fireR: 0.6, fireTtl: 2, fireDps: 0.25 } as const;
