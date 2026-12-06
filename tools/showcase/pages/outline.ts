import { mount, type Page, type Scene } from '../runtime';

/**
 * 읽힘 3 (12-06 유저: "무기 간 구분이 잘 안 돼서 그런가. 나가 있는 무기들 테두리 두껍지 않게 한번 그려 봐").
 * 판 위 무기 물체 (탄 · 던진 것 · 덫 · 떼 · 소환수 …) 둘레에 그 무기 고유 색 테두리 (ChaosDraw.outline, ReadabMore.outline). 12-06 1px 로 게임에 넣었다가 유저가 "무기 느낌이 너무 바뀐다" 해서 다시 뺌 (chaosDraw.ts OUTLINE_PX 0).
 * 같은 봇 판 (무기 10, 합친 몸 둘). 지금 · 1px · 1.5px · 1px + 읽힘 개선 2 전부.
 */
const weapons = ['arm_pistol', 'arm_tr_cheese', 'arm_th_axe', 'arm_bear', 'arm_f_quicksand', 'arm_sw_butterfly', 'arm_sl_queen', 'arm_sp_compass', 'arm_s_guitar', 'arm_a_bomber'];
const levels = { arm_pistol: 2, arm_tr_cheese: 3, arm_th_axe: 4, arm_bear: 4, arm_f_quicksand: 4, arm_sw_butterfly: 5, arm_sl_queen: 1, arm_sp_compass: 2, arm_s_guitar: 1, arm_a_bomber: 1 };
const fuse: [string, string][] = [['arm_th_axe', 'arm_tr_cheese'], ['arm_f_quicksand', 'arm_sw_butterfly']];
const base: Omit<Scene, 'title' | 'desc'> = { weapons, levels, fuse, fuse4: true, v5: true, keep: 24, hpMul: 9, seconds: 30, wide: true, colors: true, art: true };
const page: Page = {
  name: '무기 테두리',
  title: '나가 있는 무기에 무기 색 테두리',
  lead: '같은 봇 판 (무기 10, 합친 몸 둘: 도끼+압착 덫 · 모래늪+독나방 떼). 탄 · 던진 것 · 덫 · 떼 · 소환수 둘레에 그 무기 고유 색으로 얇은 테두리. 빔 · 줄 · 장판은 그대로.',
  sections: [
    {
      id: 'board',
      title: '같은 판, 넷',
      list: ['테두리 색 = 무기 고유 색 (받침 · 카드와 같은 색). 합친 몸은 몸 하나 색', '마지막 카드는 읽힘 개선 2 전부 (물체 상한 4 · 메인만 크게 · 얇게 · 숫자는 메인만) 와 함께: 보조 무기 테두리는 바랜 색'],
      scenes: [
        { ...base, title: '지금', tag: '기준', desc: '테두리 없음 (게임).' },
        { ...base, readab: { outline: 1 }, title: '테두리 1px', tag: '얇게', desc: '무기 색 1px 테두리.' },
        { ...base, readab: { outline: 1.5 }, title: '테두리 1.5px', tag: '조금 더', desc: '무기 색 1.5px 테두리.' },
        { ...base, actorCap: 4, focusFused: true, lineK: 0.5, readab: { outline: 1, tierDim: true, ringLife: 0.6, noAdd: true, mainNums: true }, title: '테두리 1px + 읽힘 개선 2 전부', tag: '함께', desc: '물체 넷까지 · 메인만 크게 · 얇고 안 진해지게 · 숫자는 메인만 + 테두리.' },
      ],
    },
  ],
};
mount(page);
