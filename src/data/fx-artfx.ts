/**
 * 무기별 연출 (12-06, 유저: "불고리 같은 거 봤는데 공격 나오는 게 실제 무기 생긴 거랑 전혀 연관이 없어 보인다").
 * 점검 docs/design/art-attack-mismatch.md 의 "무기마다 연출" 몫. 그림만 바뀐다 (피해 · 범위 · 시간 그대로).
 * 고치기 전 꼬리표 'artfx'. 그리기 src/render/fx/weaponFx.ts.
 */

/** 장판 (zoneAt) 위에 얹는 모양 */
export type ZoneFx = 'firering' | 'electric' | 'holy' | 'spores';
export const ZONE_FX: Readonly<Record<string, ZoneFx>> = {
  arm_f_firering: 'firering',
  arm_f_electric: 'electric',
  arm_f_holy: 'holy',
  arm_f_flowers: 'spores',
};

/** 얼리는 장판 (frostArea): 0.5초 고리만 번쩍이던 자리에 얼린 시간 동안 바닥 자국 */
export type PatchFx = 'tar' | 'ice' | 'snow';
export const PATCH_FX: Readonly<Record<string, PatchFx>> = {
  arm_f_tar: 'tar',
  arm_f_ice: 'ice',
  arm_f_snow: 'snow',
};
/** 퍼지는 고리 색 (전엔 셋 다 하늘색) */
export const PATCH_RING: Readonly<Record<PatchFx, string>> = { tar: '#4a4250', ice: '#bff1ff', snow: '#f4f8ff' };
/** 바닥 자국 최소 · 최대 시간 (초) */
export const PATCH_TTL = { min: 1.2, max: 3 };

/** 운명의 수레바퀴: 바퀴가 도는 시간 = 결과 나오는 시각 (sim slot 1.6초) */
export const WHEEL = { spin: 1.6, turns: 3.25, size: 96 };
