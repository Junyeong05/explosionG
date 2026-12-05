import { mount, type Page, type Scene } from '../runtime';

/**
 * 읽힘 비교 (12-06 유저: "여전히 뭐가 뭔지 눈에 안 들어온다. 합성해서 어떤 공격이 되는지 전혀 안 보인다. 이펙트 크기를 확 줄여야 하나, 전체 속도를 낮춰야 하나").
 * 2판 (같은 날 유저: "범위 원 선 두께 확 줄여 볼까 · 0.7 은 많이 느리다, 0.85 쯤 · 어둡게 덮는 건 별로"): 선 ×0.5 · 속도 ×0.85 · 막 없이.
 * 봇 판 6분쯤 그대로 (무기 10, 합친 몸 둘), 게임 그림 (c11). 그림만 바꾼다 (판정 · 피해 그대로):
 * Renderer.setReadab (ChaosDraw.fxScale · focusFused · 선 두께 lineK) · Scene.timeScale
 */
const weapons = ['arm_pistol', 'arm_tr_cheese', 'arm_th_axe', 'arm_bear', 'arm_f_quicksand', 'arm_sw_butterfly', 'arm_sl_queen', 'arm_sp_compass', 'arm_s_guitar', 'arm_a_bomber'];
const levels = { arm_pistol: 2, arm_tr_cheese: 3, arm_th_axe: 4, arm_bear: 4, arm_f_quicksand: 4, arm_sw_butterfly: 5, arm_sl_queen: 1, arm_sp_compass: 2, arm_s_guitar: 1, arm_a_bomber: 1 };
const fuse: [string, string][] = [['arm_th_axe', 'arm_tr_cheese'], ['arm_f_quicksand', 'arm_sw_butterfly']];
const base: Omit<Scene, 'title' | 'desc'> = { weapons, levels, fuse, fuse4: true, v5: true, keep: 24, hpMul: 9, seconds: 30, wide: true, colors: true, art: true };
const thin = { lineK: 0.5, timeScale: 0.85 };
const page: Page = {
  name: '읽힘 비교',
  title: '뭐가 뭔지 보이게: 선 두께 · 속도 · 크기',
  lead: '봇 판 6분쯤 그대로 (무기 10, 합친 몸 둘: 도끼+압착 덫 · 모래늪+독나방 떼). 그림만 바꾼다 (피해 · 판정은 같음). 2판: 선 ×0.5 · 속도 ×0.85 · 어둡게 덮는 막 뺌.',
  sections: [
    {
      id: 'board',
      title: '같은 판, 여섯 가지',
      list: [
        '선 ×0.5: 범위 원 · 터짐 고리 · 장판 테 · 공격 선 두께 절반 (외곽선 포함). 적 · 숫자 · 위 칸은 그대로',
        '속도 ×0.85: 판 전체가 조금 느리게 (적 · 무기 · 터짐 모두)',
        '크기 ×0.6: 탄 · 던진 것 · 터짐 크기 (유닛 · 빔은 그대로)',
        '합친 무기만: 합친 몸이 낸 것은 제 크기, 나머지 여덟은 0.6 크기 (막 없이)',
      ],
      scenes: [
        { ...base, title: '지금', tag: '기준', desc: '게임 그대로.' },
        { ...base, title: '선 ×0.5', tag: '선', lineK: 0.5, desc: '범위 원 · 고리 · 장판 테 · 공격 선을 절반 두께로.' },
        { ...base, title: '속도 ×0.85', tag: '속도', timeScale: 0.85, desc: '판 전체를 0.85 빠르기로.' },
        { ...base, title: '선 ×0.5 + 속도 ×0.85', tag: '둘', ...thin, desc: '선 절반 + 조금 느리게.' },
        { ...base, title: '선 + 속도 + 크기 ×0.6', tag: '셋', ...thin, fxScale: 0.6, desc: '위에 탄 · 터짐 크기까지 0.6.' },
        { ...base, title: '선 + 속도 + 합친 무기만', tag: '셋', ...thin, focusFused: true, desc: '위에 합친 몸 밖 무기만 0.6 크기 (어둡게 덮지 않음).' },
      ],
    },
  ],
};
mount(page);
