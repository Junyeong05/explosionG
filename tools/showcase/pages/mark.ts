import { mount, type Page, type Scene } from '../runtime';

/**
 * 읽힘 4 (12-06 유저: "이펙트 쪽 원, 공격 위치 표기해 주는 그거 테두리 좀 얇게 하는 거 만들어 봐").
 * 공격 자리 표시 (바닥에 칠한 범위 원 · 조여 드는 갈매기, 그림체 판 포함) 를 그리는 동안만 선 두께에 배율 (ReadabMore.markK, toon.ts MARK).
 * 터짐 고리 · 탄 · 유닛은 그대로. 12-06 유저가 ×0.5 골라 게임에 넣음 (toon.ts MARK_K), 전 = markK 1. 같은 봇 판 (무기 10, 합친 몸 둘).
 */
const weapons = ['arm_pistol', 'arm_tr_cheese', 'arm_th_axe', 'arm_bear', 'arm_f_quicksand', 'arm_sw_butterfly', 'arm_sl_queen', 'arm_sp_compass', 'arm_s_guitar', 'arm_a_bomber'];
const levels = { arm_pistol: 2, arm_tr_cheese: 3, arm_th_axe: 4, arm_bear: 4, arm_f_quicksand: 4, arm_sw_butterfly: 5, arm_sl_queen: 1, arm_sp_compass: 2, arm_s_guitar: 1, arm_a_bomber: 1 };
const fuse: [string, string][] = [['arm_th_axe', 'arm_tr_cheese'], ['arm_f_quicksand', 'arm_sw_butterfly']];
const base: Omit<Scene, 'title' | 'desc'> = { weapons, levels, fuse, fuse4: true, v5: true, keep: 24, hpMul: 9, seconds: 30, wide: true, colors: true, art: true };
const page: Page = {
  name: '표시 원 얇게',
  title: '공격 자리 표시 원 테두리 얇게',
  lead: '같은 봇 판 (무기 10, 합친 몸 둘). 공격이 떨어질 자리 · 범위를 바닥에 칠한 원과 조여 드는 갈매기의 선만 얇게. 터짐 고리 · 탄 · 유닛은 그대로.',
  sections: [
    {
      id: 'board',
      title: '같은 판, 넷',
      list: ['그림체 판 (해칭 · 붓 · 납선 …) 표시도 같이 얇아진다', '남색 바깥 테도 같은 배율'],
      scenes: [
        { ...base, readab: { markK: 1 }, title: '전', tag: '기준', desc: '얇게 하기 전.' },
        { ...base, readab: { markK: 0.7 }, title: '테두리 ×0.7', tag: '조금', desc: '표시 원 선 0.7배.' },
        { ...base, title: '지금 (×0.5)', tag: '게임에 넣음', desc: '표시 원 선 절반. 게임 기본.' },
        { ...base, readab: { markK: 0.35 }, title: '테두리 ×0.35', tag: '아주 얇게', desc: '표시 원 선 0.35배.' },
      ],
    },
  ],
};
mount(page);
