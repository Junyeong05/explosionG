import { ARMS } from '../../../src/data/chaos';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 개선 ident (12-01 유저: "아직도 이거는 어떤 무기 공격이지… 하는 게 살짝 있다. 색깔이랑 디자인 좀 다듬어서 잘 보이기는 하는데 조금 아쉽다").
 * 새 UI 없이 판 위 그림으로. 같은 장면을 전 (olds: ['ident']) · 지금으로 나란히. 진단 · 숫자는 docs/design/ident.md
 */
const N = (id: string) => ARMS[id]?.name ?? id;

const pair = (base: Omit<Scene, 'title' | 'desc'>, title: string, descOld: string, descNow: string): Scene[] => [
  { ...base, title: `${title} · 전`, tag: '전', desc: descOld, olds: ['ident'], colors: true, fuse4: true, v5: true },
  { ...base, title: `${title} · 지금`, tag: '지금', desc: descNow, colors: true, fuse4: true, v5: true },
];

/** 봇 엔드리스 판 (씨앗 8, 6분) 무기 열둘 그대로: 축전탑 안에 폭탄 탭, 불여우 안에 번개비 */
const BRAWL = ['arm_t_battery', 'arm_bomb', 'arm_su_fox', 'arm_a_boltrain', 'arm_g_candy', 'arm_sp_wheel', 'arm_tr_lego', 'arm_r_hyper', 'arm_sl_crystal', 'arm_c_sled', 'arm_sp_firewheel', 'arm_t_frostshell'];
const BRAWL_LV = { arm_t_battery: 2, arm_bomb: 3, arm_su_fox: 5, arm_a_boltrain: 5, arm_sl_crystal: 3 };
/** 씨앗 3, 7분: 무기 열다섯, 화산 안에 권총 */
const BRAWL15 = ['arm_volcano', 'arm_pistol', 'arm_tr_cheese', 'arm_f_flowers', 'arm_sw_butterfly', 'arm_water', 'arm_c_bumper', 'arm_flametower', 'arm_su_zombie', 'arm_th_curling', 'arm_bomb', 'arm_zap', 'arm_mine', 'arm_flame', 'arm_slash'];

export const sections: Section[] = [
  {
    id: 'rule',
    title: '헷갈리던 것 → 지금',
    lead: '아래 장면을 그대로 돌려 0.25초마다 판 위 공격 물체를 모양 · 색으로 나눠 셌다 (무기 열둘 장면 기준, 괄호는 열다섯). 판 규칙 · 피해는 그대로, 그림만.',
    table: [
      ['무엇', '전', '지금'],
      ['같은 모양 · 비슷한 색', '한 화면에 같은 모양이고 색까지 같거나 비슷한 무기 짝 2.4 (열다섯 0.8)', '0.0 (0.2, 남은 건 아래 색 모자람): 아래 셋을 합친 결과'],
      ['터짐 불똥', '고리만 무기 색, 불똥은 모든 무기 같은 주황 (위 짝의 40%, 열다섯 71~81%)', '그 무기 색 (긴 연쇄 8+ 는 연쇄 색 그대로) · 한 터짐에 하나 덜'],
      ['고정 색 그림', '합성 반응 고리 · 표식, 정령 혼, 포탄 · 포격 조준, 마법진, 화염이 주황 · 노랑 · 보라 · 빨강: 공격 물체의 18% (열다섯 17%, 합성 몸 둘 36%)', '0%: 그 몸 색'],
      ['같은 갈래 색', '얻은 순서대로 팔레트: 법륜 다홍 · 화염륜 연어 (ΔE 18.6)', '같은 갈래끼리 ΔE 28 넘는 색을 먼저 (법륜 · 화염륜 43)'],
      ['받침', '쏠 때 가만 (벽에 붙은 총만 반동): 반응하는 몸 1/10 (1/14)', '10/10 (9/14, 나머지 다섯은 받침 없는 손): 짧게 커졌다 돌아오고 무기 색 고리가 번진다'],
      ['먼 곳 공격', '하늘 낙하 · 기둥 · 벼락 · 마법진 (합친 몸 안의 하늘 반응도) 이 받침과 안 이어짐: 0%', '77~100%: 받침에서 그 자리로 0.16초 감기는 가는 선, 한 화면 0.3개'],
      ['색 모자람', '무기 12+ 면 11색이 모자라 같은 색 둘 2~3짝', '그대로 (늘릴 색이 적 색 · 다른 색과 너무 가깝다). 같은 갈래끼리는 안 나누고 손과 먼저 나눈다'],
      ['판 밝기', '밝은 화소 · 빛나는 화소: 열둘 3.75% · 8.45%, 열다섯 2.68% · 10.96%', '3.75% · 8.38%, 2.44% · 10.93% (불똥 하나 덜 · 몸 색 조금 눌러 맞춤)'],
    ],
    scenes: [],
  },
  {
    id: 'brawl',
    title: '무기 열둘 · 열다섯 난전',
    lead: '봇 판 그대로. 왼쪽 전, 오른쪽 지금. 카드를 누르면 처음부터.',
    scenes: [
      ...pair(
        { weapons: BRAWL, levels: BRAWL_LV, level: 1, fuse: [['arm_t_battery', 'arm_bomb'], ['arm_su_fox', 'arm_a_boltrain']], taps: true, keep: 22, hpMul: 8, seconds: 24, wide: true },
        '무기 열둘',
        `${N('arm_sp_wheel')}(다홍) · ${N('arm_sp_firewheel')}(연어) 날이 거의 같은 색. 터짐 불똥은 모두 주황, ${N('arm_t_frostshell')} 포탄 · 조준은 주황 · 노랑, 반응 고리는 보라 · 하늘. 쏠 때 받침은 가만.`,
        `${N('arm_sp_firewheel')}은 올리브 (같은 회전체와 먼 색). 불똥 · 포탄 · 조준 · 반응 고리가 그 무기 색. 쏘면 받침이 튀고, ${N('arm_su_fox')} 안 ${N('arm_a_boltrain')}이 떨어질 자리로 받침에서 짧은 선이 감긴다.`,
      ),
      ...pair(
        { weapons: BRAWL15, levels: { arm_volcano: 5, arm_pistol: 3 }, level: 1, fuse: [['arm_volcano', 'arm_pistol']], taps: true, keep: 22, hpMul: 8, seconds: 24, wide: true },
        '무기 열다섯',
        `${N('arm_volcano')} 몸 (${N('arm_pistol')} 든) 의 반응 총구는 금색 고리, 터짐 불똥은 주황.`,
        `${N('arm_volcano')} 몸이 낸 것은 모두 하늘색. 몸 14 에 11색이라 셋은 손 무기와 색을 나눈다 (손은 누른 자리에서 터져 누가 낸 건지 안다).`,
      ),
    ],
  },
  {
    id: 'same',
    title: '같은 갈래 셋',
    lead: '모양이 같은 무기 셋.',
    scenes: [
      ...pair({ weapons: ['arm_pistol', 'arm_smg', 'arm_g_carbine'], keep: 16 }, `총 셋: ${N('arm_pistol')} · ${N('arm_smg')} · ${N('arm_g_carbine')}`, '총 모양 받침은 전부터 반동 · 총구 불꽃, 탄은 무기 색.', '그대로 (바뀐 것 없음): 총은 이미 갈렸다.'),
      ...pair({ weapons: ['arm_volcano', 'arm_a_hail', 'arm_eagle'], keep: 16 }, `하늘 셋: ${N('arm_volcano')} · ${N('arm_a_hail')} · ${N('arm_eagle')}`, '떨어지는 것이 어느 받침 것인지 색으로만.', '떨어질 자리로 받침에서 짧은 선이 감기고 그 받침이 튄다 (화산은 받침에서 솟아 선 없음).'),
    ],
  },
  {
    id: 'fused',
    title: '합성 몸 둘',
    lead: '합친 몸 둘이 같이 싸울 때 반응이 어느 몸 것인지.',
    scenes: [
      ...pair(
        { weapons: ['arm_mortar', 'arm_tr_mines', 'arm_sw_mosquito', 'arm_smg', 'arm_th_molotov'], fuse: [['arm_mortar', 'arm_tr_mines'], ['arm_mortar', 'arm_sw_mosquito'], ['arm_smg', 'arm_th_molotov']], keep: 18, hpMul: 5, seconds: 20 },
        `${N('arm_mortar')} 몸 · ${N('arm_smg')} 몸`,
        `${N('arm_mortar')} 몸의 포탄 테두리 · 조준 고리는 모든 포격과 같은 주황 · 노랑, ${N('arm_smg')} 몸의 화염 반응 고리는 주황 (몸 색 연두가 아님).`,
        `${N('arm_mortar')} 몸이 낸 것은 하늘색, ${N('arm_smg')} 몸이 낸 것은 연두. 쏠 때 그 받침이 튄다.`,
      ),
    ],
  },
];

const page: Page = {
  name: '어느 무기 공격',
  title: '어느 무기 공격인지: 판 위 그림으로',
  lead: '왼쪽 전, 오른쪽 지금. 같은 장면 · 같은 난수 · 같은 피해 (봇 엔드리스 4판도 한 자리까지 같음). 새 UI 없이 색 · 받침 · 짧은 선만.',
  sections,
};

// 묶음 페이지(r2.ts)에서 불러올 땐 따로 띄우지 않는다
if (!(globalThis as { __combo?: boolean }).__combo) mount(page);
