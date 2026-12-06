/**
 * 공격 모양을 무기 그림 (카드 · 받침 그림) 과 나눈다 (12-07, 유저: "해일은 하나만 딱 나가는 게 이상하고, 원반도 동그란 판이
 * 날아다니는 느낌일 텐데 아이콘이 그대로 날아간다. 무기랑 아이콘은 분리해 놔야지 그대로 쓰면 안 된다").
 * 점검 docs/design/atk-look.md. 그림만 바뀐다 (피해 · 범위 · 시간 그대로). 고치기 전 꼬리표 'atklook'.
 * 없는 무기는 예전처럼 판 그림이 그대로 날아가거나 걷는다 (생물 · 탈것 · 폭탄 · 도끼처럼 그림 = 그 물체인 것).
 */

/**
 * 날아가는 · 걷는 몸의 그림.
 * - crop: 그림 한 장에 여럿 (쌍 수류탄 · 칼날 넷 …) 이거나 꼬리 · 받침까지 그려진 것 → 물체 하나만 잘라 쓴다 (그림 크기 비율 x0 y0 x1 y1)
 * - shape: 그림이 공격하는 물체가 아님 (옆에서 본 원반 + 꼬리 · 다트 판 · 뱀 무늬 판 · 화로) → 그 물체를 그린다 (색은 그림 대표 색)
 * - crop 의 rot: 꼬리가 그려진 그림을 가는 쪽 (아래) 으로 돌려 둔다 (도), upright: 돌리며 날리지 않고 세운 채 (던지는 것)
 */
export type AtkLook = { crop: readonly [number, number, number, number]; rot?: number; upright?: boolean } | { shape: AtkShape };
export type AtkShape = 'disc' | 'needle' | 'hellfire' | 'snake';

export const ATK_LOOK: Readonly<Record<string, AtkLook>> = {
  // 날 (위에서 본 채 돈다)
  arm_sp_disc: { shape: 'disc' }, // 옆에서 본 원반 + 날아가는 꼬리 → 위에서 본 둥근 판
  arm_sp_yoyo: { crop: [0.06, 0, 0.62, 0.92] }, // 표창 둘 → 하나 (두 개 나감)
  arm_sp_donut: { crop: [0.34, 0.08, 1, 1] }, // 고리 둘 → 하나 (두 개 나감)
  // 던지는 것
  arm_th_volley: { crop: [0, 0.3, 0.62, 1] }, // 수류탄 둘 → 하나 (두 개 나감)
  arm_th_snowball: { crop: [0.58, 0, 1, 1] }, // 눈덩이 + 꼬리 → 눈덩이 (돌며 날아가 꼬리가 같이 돌았다)
  arm_th_moai: { crop: [0, 0, 1, 1], upright: true }, // 모아이 머리가 빙글빙글 → 세운 채 날아가 떨어짐
  // 하늘
  arm_m_cards: { crop: [0.66, 0.06, 1, 0.66] }, // 칼날 넷 → 하나 (22 개가 쏟아짐)
  arm_stars: { crop: [0, 0.36, 0.62, 1] }, // 별 + 꼬리 → 별 (꼬리가 위로 안 감)
  arm_whale: { crop: [0, 0, 1, 0.76] }, // 구슬 + 받침 고리 → 구슬
  arm_m_comet: { crop: [0, 0, 1, 1], rot: 52 }, // 오른쪽 아래로 가던 혜성 → 머리가 아래, 꼬리가 위 (곧게 떨어짐)
  arm_a_moon: { crop: [0, 0, 1, 1], rot: -42 }, // 왼쪽 아래로 가던 위성 → 불꼬리가 위
  arm_m_frogs: { shape: 'needle' }, // 다트 셋 그린 판 → 독침 하나씩
  arm_m_hellrain: { shape: 'hellfire' }, // 불 붙은 화로 → 떨어지는 지옥불 덩이
  // 떼 · 소환수
  arm_sw_snakes: { shape: 'snake' }, // 뱀 무늬 네모 판 → 뱀
  arm_sw_doves: { crop: [0.5, 0, 0.98, 0.52] }, // 칼새 둘 → 하나 (넷 나감)
  arm_chicken: { crop: [0, 0.08, 0.4, 1] }, // 까마귀 셋 → 하나 (셋 나감)
};

/**
 * 그림체로 구운 공격 조각 (12-07 유저: "그림체 정한 게 전혀 반영 안 됨"): 무기 id → 디자인 브랜치 c11atk 의 atk_* 그림
 * (그 무기 그림체 키트로 구움, tools/art/gen-c11-atk.py). 그림 c11 판에서 있으면 위 shape · 아래 벽 · artfx 벡터 대신 쓴다. 꼬리표 atkart
 */
export const ATK_ART: Readonly<Record<string, string>> = {
  arm_sp_disc: 'atk_disc',
  arm_m_frogs: 'atk_frogs',
  arm_m_hellrain: 'atk_hellrain',
  arm_sw_snakes: 'atk_snakes',
  arm_tsunami: 'atk_tsunami',
  arm_c_surf: 'atk_surf',
  arm_m_flood: 'atk_flood',
  arm_m_avalanche: 'atk_avalanche',
  arm_c_dozer: 'atk_dozer',
};

/** 넓은 쓸기 (화면 폭 전체): 가운데 그림 하나 대신 폭 전체를 덮는 벽 */
export type SweepWall = 'water' | 'snow' | 'dirt';
export const SWEEP_WALL: Readonly<Record<string, SweepWall>> = {
  arm_tsunami: 'water',
  arm_c_surf: 'water',
  arm_m_flood: 'water',
  arm_m_avalanche: 'snow',
  arm_c_dozer: 'dirt', // 불도저 셋이 흙더미를 밀어 올린다
};
/** 벽 높이 (앞머리부터 뒤로) · 마루 사이 */
export const WALL = { depth: 46, crest: 46, dozers: 3 };
