import { mount, type Page, type Scene } from '../runtime';

/**
 * 판이 합친 무기에 덮이나 (11-28 유저: "합성이 3·4단까지 쉽게 되고 걔네가 dominant 해져서 다른 이펙트가 묻힌다. 무기를 추가했는데 안 보인다. 네온 번쩍번쩍 때문인지").
 * 봇 판 6분(웨이브 21, 지금 규칙) 그대로: 무기 10 · 합친 몸 둘(셋씩). 전(다듬기 전 · 갈래 색) / 지금 / 지금 + 따로 가진 무기 하나만 집중.
 */
const weapons = ['arm_pistol', 'arm_tr_cheese', 'arm_th_axe', 'arm_bear', 'arm_f_quicksand', 'arm_sw_butterfly', 'arm_sl_queen', 'arm_sp_compass', 'arm_s_guitar', 'arm_a_bomber'];
const levels = { arm_pistol: 2, arm_tr_cheese: 3, arm_th_axe: 4, arm_bear: 4, arm_f_quicksand: 4, arm_sw_butterfly: 5, arm_sl_queen: 1, arm_sp_compass: 2, arm_s_guitar: 1, arm_a_bomber: 1 };
const fuse: [string, string][] = [['arm_th_axe', 'arm_tr_cheese'], ['arm_th_axe', 'arm_bear'], ['arm_f_quicksand', 'arm_sw_butterfly'], ['arm_f_quicksand', 'arm_sp_compass']];
const base: Omit<Scene, 'title' | 'desc'> = { weapons, levels, fuse, fuse4: true, v5: true, keep: 24, hpMul: 9, seconds: 30, wide: true };
const page: Page = {
  name: '판 덮임 점검',
  title: '합친 무기가 판을 덮나',
  lead: '봇 판 6분 그대로 (무기 10, 합친 몸 둘). 네온 · 네온 뺌 · 네온 뺌 + 집중 보기.',
  sections: [
    {
      id: 'scene',
      title: '같은 판',
      scenes: [
        { ...base, title: '네온 (오늘 아침까지)', colors: true, neon: true, desc: '빛 번짐 · 더해 밝히기 · 흰 심 · 테두리만 있는 적.' },
        { ...base, title: '네온 뺌 (지금)', colors: true, desc: '단단한 색 + 어두운 테두리, 속이 찬 적, 무기 색이 그대로.' },
        { ...base, title: '네온 뺌 · 권총(따로 가진 무기)만 집중', colors: true, select: 'arm_pistol', desc: '' },
      ],
    },
  ],
};
mount(page);
