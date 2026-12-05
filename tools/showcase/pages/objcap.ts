import { mount, type Page, type Scene } from '../runtime';

/**
 * 물체 상한 비교 (12-06 유저: "무기 하나가 만드는 투사체가 판에 너무 많아서 맵을 뒤엎는 것 같다").
 * 잰 값 (tools/meeting/clutter-count.ts, 이 판 30초 × 4): 판 위 물체 평균 37.5 · 많을 때 67, 셋 (합친 몸 둘 · 군주 정령) 이 80%.
 * RunConfig.actorCap: 무기 (합친 몸은 몸 하나) 마다 판에 동시에 떠 있는 물체 상한, 넘치는 것은 안 만들고 그 몫을 다음 물체 하나에 실어 세게 · 크게 (Actor.capK).
 * 상한 4: 평균 15.5 · 많을 때 35, 초당 피해 240 → 245 (거의 같음). 이건 판이 바뀐다 (그림만이 아님). 게임은 아직 꺼짐
 */
const weapons = ['arm_pistol', 'arm_tr_cheese', 'arm_th_axe', 'arm_bear', 'arm_f_quicksand', 'arm_sw_butterfly', 'arm_sl_queen', 'arm_sp_compass', 'arm_s_guitar', 'arm_a_bomber'];
const levels = { arm_pistol: 2, arm_tr_cheese: 3, arm_th_axe: 4, arm_bear: 4, arm_f_quicksand: 4, arm_sw_butterfly: 5, arm_sl_queen: 1, arm_sp_compass: 2, arm_s_guitar: 1, arm_a_bomber: 1 };
const fuse: [string, string][] = [['arm_th_axe', 'arm_tr_cheese'], ['arm_f_quicksand', 'arm_sw_butterfly']];
const base: Omit<Scene, 'title' | 'desc'> = { weapons, levels, fuse, fuse4: true, v5: true, keep: 24, hpMul: 9, seconds: 30, wide: true, colors: true, art: true };
const page: Page = {
  name: '물체 상한',
  title: '무기마다 판에 떠 있는 수를 줄이면',
  lead: '같은 봇 판 (무기 10, 합친 몸 둘: 도끼+압착 덫 · 모래늪+독나방 떼). 무기마다 동시에 떠 있는 물체를 상한까지만, 넘친 몫은 다음 한 발에 실어 세게 · 크게. 딜은 거의 그대로.',
  sections: [
    {
      id: 'board',
      title: '같은 판, 넷',
      table: [
        ['', '판 위 물체 평균', '많을 때', '초당 피해'],
        ['지금', '37.5', '67', '240'],
        ['상한 5', '17.2', '33', '216'],
        ['상한 4', '15.5', '35', '245'],
        ['상한 3', '12.3', '24', '234'],
      ],
      list: ['봇 판 30초 × 씨앗 넷 (tools/meeting/clutter-count.ts). 셀 때 정령 몸 · 혼 · 합성 표시는 뺌', '몫을 실은 한 발은 √배 크기 (1.7배까지)'],
      scenes: [
        { ...base, title: '지금', tag: '기준', desc: '게임 그대로: 무기 하나가 탄 · 덫 · 떼를 많게는 열여섯씩 띄운다.' },
        { ...base, title: '상한 4', tag: '상한', actorCap: 4, desc: '무기마다 넷까지. 못 나온 몫은 다음 한 발에 실려 더 세고 크다.' },
        { ...base, title: '상한 3', tag: '상한', actorCap: 3, desc: '무기마다 셋까지.' },
        { ...base, title: '상한 4 + 선 ×0.5 + 속도 ×0.85', tag: '함께', actorCap: 4, lineK: 0.5, timeScale: 0.85, desc: '읽힘 비교의 선 · 속도와 함께.' },
      ],
    },
  ],
};
mount(page);
