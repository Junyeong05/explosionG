import { mount, type Page, type Scene } from '../runtime';

/**
 * 무기별 연출 (12-06, 점검 docs/design/art-attack-mismatch.md 의 "무기마다 연출" 몫). 그림만, 꼬리표 artfx.
 * 수치 src/data/fx-artfx.ts, 그리기 src/render/fx/weaponFx.ts (장판 · 바닥 자국) · chaosDraw wheel (수레바퀴).
 */
const look: Omit<Scene, 'title' | 'desc' | 'weapons'> = { keep: 16, hpMul: 6, seconds: 20, colors: true, art: true };
const old = ['artfx'];
const pair = (ids: string[], name: string, now: string, lv = 3): Scene[] => {
  const b = { ...look, weapons: ids, levels: Object.fromEntries(ids.map((i) => [i, lv])) };
  return [
    { ...b, olds: old, title: `${name} · 전`, tag: '기준', desc: '고치기 전.' },
    { ...b, title: `${name} · 지금`, tag: '맞춤', desc: now },
  ];
};
const page: Page = {
  name: '무기별 연출',
  title: '공격이 무기 그림처럼: 불고리 · 전기장 · 성역 · 포자 · 타르 · 빙판 · 눈밭 · 수레바퀴',
  lead: '그림과 전혀 다르게 생긴 공격 여덟을 무기마다 그렸다. 피해 · 범위 · 시간은 그대로, 그림만.',
  sections: [
    { id: 'ring', title: '불고리', scenes: pair(['arm_f_firering'], '불고리', '속 찬 장판 → 테두리에 불꽃이 도는 빈 고리.') },
    { id: 'zone', title: '전기장 · 성역 · 독 포자밭', scenes: [...pair(['arm_f_electric'], '전기장', '평범한 장판 → 안에서 번개가 지지직.'), ...pair(['arm_f_holy'], '성역', '평범한 장판 → 도는 빛 문양 + 솟는 빛기둥.', 4), ...pair(['arm_f_flowers'], '독 포자밭', '평범한 장판 → 꽃잎 · 포자가 떠오른다.')] },
    { id: 'patch', title: '타르 · 빙판 · 눈밭', scenes: [...pair(['arm_f_tar'], '타르', '0.5초 하늘색 고리만 → 검은 웅덩이가 붙잡는 동안 남는다.'), ...pair(['arm_f_ice'], '빙판', '고리만 → 금 간 얼음판.'), ...pair(['arm_f_snow'], '눈밭', '고리만 → 쌓인 눈 + 눈송이.')] },
    { id: 'wheel', title: '운명의 수레바퀴', scenes: pair(['arm_jackpot'], '운명의 수레바퀴', '777 슬롯 상자 → 무기 그림 (수레바퀴) 이 돌다 멈추고 나온 그림이 아래에.', 4) },
  ],
};
mount(page);
