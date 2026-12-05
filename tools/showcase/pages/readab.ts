import { mount, type Page, type Scene } from '../runtime';

/**
 * 읽힘 비교 (12-06 유저: "여전히 뭐가 뭔지 눈에 안 들어온다. 합성해서 어떤 공격이 되는지 전혀 안 보인다. 이펙트 크기를 확 줄여야 하나, 전체 속도를 낮춰야 하나").
 * 봇 판 6분쯤 그대로 (무기 10, 합친 몸 둘), 게임 그림 (c11). 같은 판에서 지금 · 이펙트 ×0.6 · 속도 ×0.7 · 합친 무기만 또렷 · 셋 다.
 * 그림만 바꾼다 (판정 · 피해 그대로): Renderer.setReadab (ChaosDraw.fxScale · focusFused) · Scene.timeScale
 */
const weapons = ['arm_pistol', 'arm_tr_cheese', 'arm_th_axe', 'arm_bear', 'arm_f_quicksand', 'arm_sw_butterfly', 'arm_sl_queen', 'arm_sp_compass', 'arm_s_guitar', 'arm_a_bomber'];
const levels = { arm_pistol: 2, arm_tr_cheese: 3, arm_th_axe: 4, arm_bear: 4, arm_f_quicksand: 4, arm_sw_butterfly: 5, arm_sl_queen: 1, arm_sp_compass: 2, arm_s_guitar: 1, arm_a_bomber: 1 };
const fuse: [string, string][] = [['arm_th_axe', 'arm_tr_cheese'], ['arm_f_quicksand', 'arm_sw_butterfly']];
const base: Omit<Scene, 'title' | 'desc'> = { weapons, levels, fuse, fuse4: true, v5: true, keep: 24, hpMul: 9, seconds: 30, wide: true, colors: true, art: true };
const page: Page = {
  name: '읽힘 비교',
  title: '뭐가 뭔지 보이게: 크기 · 속도 · 합친 무기만',
  lead: '봇 판 6분쯤 그대로 (무기 10, 합친 몸 둘: 도끼+압착 덫 · 모래늪+독나방 떼). 그림만 바꾼다 (피해 · 판정은 같음). 어느 쪽이 "합친 무기가 뭘 하는지" 보이나.',
  sections: [
    {
      id: 'board',
      title: '같은 판, 다섯 가지',
      list: [
        '지금: 게임 그대로',
        '이펙트 ×0.6: 탄 · 던진 것 · 터짐 고리 · 불똥 크기만 (유닛 · 빔은 그대로)',
        '속도 ×0.7: 판 전체가 느리게 (적 · 무기 · 터짐 모두)',
        '합친 무기만 또렷: 합친 몸이 낸 것만 제 크기, 나머지 무기는 0.6 크기 + 옅은 막 아래',
        '셋 다: 위 셋을 함께',
      ],
      scenes: [
        { ...base, title: '지금', tag: '기준', desc: '게임 그대로.' },
        { ...base, title: '이펙트 ×0.6', tag: '크기', fxScale: 0.6, desc: '탄 · 던진 것 · 터짐을 0.6 크기로. 유닛과 빔은 그대로.' },
        { ...base, title: '속도 ×0.7', tag: '속도', timeScale: 0.7, desc: '판 전체를 0.7 빠르기로 (적도 같이 느려진다).' },
        { ...base, title: '합친 무기만 또렷', tag: '집중', focusFused: true, desc: '도끼+압착 덫 · 모래늪+독나방 떼가 낸 것만 밝고 제 크기. 나머지 여덟은 작고 어둡게.' },
        { ...base, title: '셋 다', tag: '함께', fxScale: 0.6, timeScale: 0.7, focusFused: true, desc: '크기 ×0.6 · 속도 ×0.7 · 합친 무기만 또렷 (합친 몸은 0.6, 나머지는 0.36).' },
      ],
    },
  ],
};
mount(page);
