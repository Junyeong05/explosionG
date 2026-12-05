import { mount, type Page, type Scene } from '../runtime';

/**
 * 읽힘 개선 2 (12-06 유저: "리서치한 것들 반영해서 개선 포인트들로 비교안 만들어 봐"). 정리 docs/design/readability-research.md.
 * 같은 봇 판 (무기 10, 합친 몸 둘). 하나씩 켜 보고, 마지막에 다 같이:
 *  ① 물체 상한 4 (RunConfig.actorCap, 판이 바뀜 · 딜 그대로) — VS · Ball x Pit 처럼 "적게 · 크게"
 *  ② 메인 · 보조 단계: 합친 몸 밖 무기는 0.6 크기 + 채도 · 밝기 낮게 (막 없이) — Riot "중요한 것만 시끄럽게"
 *  ③ 겹쳐도 안 진해지게: 선 ×0.5 · 고리 수명 ×0.6 · 더해 밝히기 끔 — Soulstone "25% 가 겹치면 100%"
 *  ④ 숫자는 메인만: 합친 몸 밖 무기는 치명타 아니면 숫자 없음 — VS · Brotato 숫자 끄기
 * ②~④ 는 그림만 (Renderer.setReadab, ReadabMore). 게임은 그대로
 */
const weapons = ['arm_pistol', 'arm_tr_cheese', 'arm_th_axe', 'arm_bear', 'arm_f_quicksand', 'arm_sw_butterfly', 'arm_sl_queen', 'arm_sp_compass', 'arm_s_guitar', 'arm_a_bomber'];
const levels = { arm_pistol: 2, arm_tr_cheese: 3, arm_th_axe: 4, arm_bear: 4, arm_f_quicksand: 4, arm_sw_butterfly: 5, arm_sl_queen: 1, arm_sp_compass: 2, arm_s_guitar: 1, arm_a_bomber: 1 };
const fuse: [string, string][] = [['arm_th_axe', 'arm_tr_cheese'], ['arm_f_quicksand', 'arm_sw_butterfly']];
const base: Omit<Scene, 'title' | 'desc'> = { weapons, levels, fuse, fuse4: true, v5: true, keep: 24, hpMul: 9, seconds: 30, wide: true, colors: true, art: true };
const cap: Partial<Scene> = { actorCap: 4 };
const tier: Partial<Scene> = { focusFused: true };
const tierR = { tierDim: true };
const flat: Partial<Scene> = { lineK: 0.5 };
const flatR = { ringLife: 0.6, noAdd: true };
const numsR = { mainNums: true };
const page: Page = {
  name: '읽힘 개선 2',
  title: '리서치 반영: 적게 · 메인만 크게 · 안 진해지게 · 숫자 줄이기',
  lead: '같은 봇 판 (무기 10, 합친 몸 둘: 도끼+압착 덫 · 모래늪+독나방 떼). 다른 서바이버류가 쓰는 방법 넷을 하나씩 켜 보고, 마지막에 다 같이. 어둡게 덮는 막은 쓰지 않는다.',
  sections: [
    {
      id: 'one',
      title: '하나씩',
      table: [
        ['', '바꾸는 것', '어디서 왔나'],
        ['① 물체 상한 4', '무기마다 판에 넷까지, 넘친 몫은 다음 한 발에 (세고 크게). 물체 37.5 → 15.5, 딜 그대로', 'Vampire Survivors · Ball x Pit: 합치면 재료가 빠져 그림이 준다'],
        ['② 메인 · 보조 단계', '합친 몸 밖 무기 그림은 0.6 크기 + 채도 · 밝기 낮게', 'Riot "중요한 것만 시끄럽게"'],
        ['③ 안 진해지게', '선 ×0.5 · 터짐 고리 수명 ×0.6 · 겹쳐도 하얗게 더해지지 않게', 'Soulstone: 옅게 해도 겹치면 진해진다'],
        ['④ 숫자는 메인만', '합친 몸 밖 무기는 치명타가 아니면 숫자 없음', 'Vampire Survivors · Brotato 숫자 끄기'],
      ],
      list: ['①은 판이 바뀐다 (RunConfig.actorCap). ②~④는 그림만', '정리: docs/design/readability-research.md'],
      scenes: [
        { ...base, title: '지금', tag: '기준', desc: '게임 그대로.' },
        { ...base, ...cap, title: '① 물체 상한 4', tag: '적게', desc: '무기마다 넷까지. 못 나온 몫은 다음 한 발에 실려 더 크고 세다.' },
        { ...base, ...tier, readab: tierR, title: '② 메인 · 보조 단계', tag: '메인만 크게', desc: '합친 두 몸만 제 크기 · 제 색. 나머지 여덟은 작고 바랜 색 (막 없음).' },
        { ...base, ...flat, readab: flatR, title: '③ 겹쳐도 안 진해지게', tag: '얇게', desc: '선 절반, 터짐 고리는 빨리 사라지고, 겹쳐도 하얗게 쌓이지 않는다.' },
        { ...base, readab: numsR, title: '④ 숫자는 메인만', tag: '숫자', desc: '합친 몸이 낸 숫자 · 치명타만 뜬다.' },
      ],
    },
    {
      id: 'all',
      title: '다 같이',
      scenes: [
        { ...base, ...cap, ...tier, ...flat, readab: { ...tierR, ...flatR, ...numsR }, title: '①+②+③+④', tag: '전부', desc: '물체 넷까지 · 메인만 크게 · 얇고 안 진해지게 · 숫자는 메인만.' },
        { ...base, ...cap, ...tier, ...flat, readab: { ...tierR, ...flatR, ...numsR }, timeScale: 0.85, title: '전부 + 속도 ×0.85', tag: '전부', desc: '위에 판 빠르기 0.85.' },
      ],
    },
  ],
};
mount(page);
