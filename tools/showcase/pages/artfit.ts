import { mount, type Page, type Scene } from '../runtime';

/**
 * 그림 맞추기 (12-06 유저: "불고리 같은 거 봤는데 공격 나오는 게 실제 무기 생긴 거랑 전혀 연관이 없어 보인다" → 점검
 * docs/design/art-attack-mismatch.md, 어긋남 46). 공통 원인 둘을 고침 (그림만, 꼬리표 artfit):
 *  ① 모양: 이모지 모양 표에서 따로 정한 모양 (🪨 바위 · 🔥 불덩이 · ✈️ 비행기 · ⛈️ 구름 · 🐉 용 · 💣 폭탄) 이 먼저 (glyphs.ts glyphFor),
 *     이벤트 몸 (비행기 · 용) 은 낸 무기 그림, 회전체는 제 무기 그림, 총이 제 그림을 탄으로 쏘던 것 (파쇄 기관총) 은 예광탄
 *  ② 색: 불 · 얼음 · 독 · 번개 · 물 무기는 원소 색 바탕, 무기 고유 색은 조금만 (render/elemColor.ts)
 */
const look: Omit<Scene, 'title' | 'desc' | 'weapons'> = { keep: 16, hpMul: 6, seconds: 24, colors: true, art: true };
const old = ['artfit'];
const pair = (ids: string[], name: string, now: string, lv = 3): Scene[] => {
  const b = { ...look, weapons: ids, levels: Object.fromEntries(ids.map((i) => [i, lv])) };
  return [
    { ...b, olds: old, title: `${name} · 전`, tag: '기준', desc: '고치기 전.' },
    { ...b, title: `${name} · 지금`, tag: '맞춤', desc: now },
  ];
};
const page: Page = {
  name: '그림 맞추기',
  title: '공격이 무기 그림과 맞게: 모양 · 원소 색',
  lead: '무기 307 점검에서 어긋난 46 가운데 공통 원인 둘을 고쳤다. 날아가는 것이 다른 무기 갈래 모양 (4각 별 · 폭탄 · 마름모) 을 빌려 쓰던 것, 팔레트 색이 불 · 얼음 · 독 색을 덮던 것.',
  sections: [
    { id: 'color', title: '원소 색: 장판', scenes: [...pair(['arm_f_firering', 'arm_flametower', 'arm_f_ice', 'arm_f_flowers'], '불고리 · 화염탑 · 빙판 · 독 포자밭', '불은 불색, 얼음은 얼음색, 독은 독색 (전엔 얻은 순서 팔레트 색).')] },
    { id: 'rock', title: '바위 · 불덩이', scenes: [...pair(['arm_m_rockfall', 'arm_a_boulders', 'arm_t_catapult'], '낙석 · 바위 비 · 투석기', '🪨 가 4각 별 → 바위 덩어리.'), ...pair(['arm_volcano', 'arm_cat'], '화산 · 화염 술사', '🔥 가 4각 별 → 불덩이.')] },
    { id: 'event', title: '비행기 · 용 · 구름', scenes: [...pair(['arm_santa', 'arm_dragonling'], '야간 폭격 · 와이번', '폭탄 모양 · 쐐기 → 폭격기 · 와이번 그림.', 4), ...pair(['arm_m_zeus'], '천둥 신', '떠 있는 ⛈️ 가 폭탄 모양 → 구름.', 4)] },
    { id: 'self', title: '회전톱 · 파쇄 기관총', scenes: [...pair(['arm_saw'], '회전톱', '도는 마름모 → 톱 그림이 돈다.'), ...pair(['arm_popcorn'], '파쇄 기관총', '총 그림이 통째로 날아감 → 예광탄 (맞으면 파편).')] },
  ],
};
mount(page);
