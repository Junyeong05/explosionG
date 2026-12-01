import { ARMS } from '../../../src/data/chaos';
import { CAT4 } from '../../../src/data/combineV4';
import { fuseName } from '../../../src/data/combineV4';
import { WALL, WALL_UP } from '../../../src/data/wall';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 벽 · 방벽 (12-01 유저: "선에 닿는 애들이 5마리면 끝나는데 상대 유닛이 엄청 많다. 벽 쪽에 자체 방어 — 몇 % 되돌려줌, 주기적으로 폭발,
 * 번개가 튐 — 추가 합성 갈래로" → "상대들 공격으로 만들고, 벽 기능으로 바꾸고, 스탯 추가, 방벽 추가하면 새 규칙들 쫙. 진행해 봐").
 * 장면은 모두 RunConfig.wall (벽 켬). 적이 벽까지 오게 약한 권총 Lv1 을 같이 둔다.
 */
const N = (id: string) => ARMS[id]?.name ?? id;
const E = (id: string) => `${ARMS[id]?.emoji ?? ''} ${N(id)}`;
const WEAK = 'arm_pistol';
const base = (weapons: string[], extra: Partial<Scene> = {}): Omit<Scene, 'title' | 'desc'> => ({
  weapons: [WEAK, ...weapons],
  levels: { [WEAK]: 1, ...Object.fromEntries(weapons.map((w) => [w, 3])) },
  keep: 16,
  seconds: 20,
  wall: true,
  colors: true,
  ...extra,
});
const W6 = ['arm_wa_thorn', 'arm_wa_wire', 'arm_wa_mines', 'arm_wa_frost', 'arm_wa_shield', 'arm_wa_moat'];
const HOW: Record<string, string> = {
  arm_wa_thorn: '벽에 붙은 적을 1초마다 찌르고, 벽을 친 적은 그 자리에서 되찔려 멈칫한다.',
  arm_wa_wire: '벽 앞 적 셋에게 번개를 꽂고, 맞은 적에서 한 번 더 옮겨 간다.',
  arm_wa_mines: '벽 앞에 몰린 곳 셋이 터진다.',
  arm_wa_frost: '벽 앞 적을 모두 얼린다. 언 적은 벽을 못 친다.',
  arm_wa_shield: '벽 앞 적을 위로 튕겨 낸다. 벽에서 떨어진 적은 다시 걸어와야 한다.',
  arm_wa_moat: '벽 앞에 불길 넷을 깐다. 다가오는 적이 지나가며 탄다.',
};

const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      `목숨 5 대신 벽 체력 ${WALL.hp}. 방어선에 닿은 적은 사라지지 않고 벽에 붙어 친다: 일반 ${WALL.perLeak} · 보스 ${WALL.perLeak * 3} · 최종 보스 ${WALL.finalBossHit} (${WALL.every}초마다, 빠른 적 ${WALL.fastEvery}초)`,
      '치울 때까지 계속 친다. 대신 한 마리가 새도 바로 −1 이 아니라 그 사이 잡으면 된다. 위로 세게 밀리면 벽에서 떨어진다',
      '벽은 깎일수록 금이 늘고, 25% 아래면 붉게 깜박인다. 왼쪽 위 목숨 자리에 벽 체력 막대',
      `봇 엔드리스 40판: 목숨 23.8 웨이브 · 벽 22.6 (같은 씨앗, 흔들림 안). 판 밖 강화 '내구' 1 = 벽 +${WALL.perLife}`,
      '벽 강화 넷과 방벽 여섯은 벽이 켜졌을 때만 카드에 뜬다',
    ],
    scenes: [],
  },
  {
    id: 'compare',
    title: '목숨 vs 벽',
    lead: '같은 장면. 약한 권총 하나라 적이 방어선까지 온다.',
    scenes: [
      { weapons: [WEAK], levels: { [WEAK]: 1 }, keep: 16, seconds: 20, colors: true, title: '목숨 5 · 전', tag: '닿으면 사라짐', desc: '닿는 순간 목숨 −1, 적은 사라진다. 다섯이면 끝.' },
      { ...base([]), title: '벽 체력 · 지금', tag: '붙어서 친다', desc: '닿은 적이 벽에 붙어 친다. 맞을 때마다 그 자리가 번쩍, 금이 늘어난다.' },
    ],
  },
  {
    id: 'weapons',
    title: '방벽 여섯',
    lead: `새 갈래 '방벽'. 벽에 서서 벽 앞 적을 친다 (벽에 붙은 적 먼저). 레벨마다 피해 · 대상 · 피해 · 쿨다운.`,
    scenes: W6.map((id) => ({ ...base([id]), title: E(id), tag: '방벽', desc: HOW[id] })),
  },
  {
    id: 'stats',
    title: '벽 강화 넷',
    lead: '강화 카드. 벽이 켜졌을 때만 뜬다.',
    list: [
      `🧱 벽 보강: 최대 체력 +${WALL_UP.hpPer * 100}% (늘어난 만큼 채움)`,
      `🔨 벽 수리: 초당 +${WALL_UP.mendPer} 회복`,
      `🪡 가시 박기: 벽을 친 적이 되찔린다 (레벨당 무기 피해 ×${WALL_UP.thornPer})`,
      `🪨 두꺼운 벽: 받는 피해 −${WALL_UP.bracePer * 100}% (곱)`,
    ],
    scenes: [
      { ...base([], { levels: { [WEAK]: 1, arm_wl_thorn: 3, arm_wl_brace: 3 } }), weapons: [WEAK, 'arm_wl_thorn', 'arm_wl_brace'], title: '가시 박기 3 · 두꺼운 벽 3', tag: '벽 강화', desc: '벽을 친 적이 초록 고리로 되찔리고, 벽은 덜 깎인다.' },
      { ...base([], { levels: { [WEAK]: 1, arm_wl_mend: 3, arm_wl_hp: 3 } }), weapons: [WEAK, 'arm_wl_mend', 'arm_wl_hp'], title: '벽 수리 3 · 벽 보강 3', tag: '벽 강화', desc: '체력 175 에 초당 1.5 씩 차오른다.' },
    ],
  },
  {
    id: 'fuse',
    title: '방벽 합성',
    lead: `공통 규칙 그대로 (합성 v5). 방벽이 몸이면 벽 앞 적을 칠 때마다 안에 든 무기가 그 자리에서, 놓는 재료(함정 · 장판 · 떼 · 회전체)는 벽 줄을 따라 놓인다. 방벽이 재료면 몸이 맞힌 자리에서 ${CAT4.wall.need.split(' · ')[1]}. 극적 반응 '${CAT4.wall.drama}': ${CAT4.wall.dramaText}.`,
    scenes: [
      { ...base(['arm_wa_wire', 'arm_sw_mosquito']), fuse: [['arm_wa_wire', 'arm_sw_mosquito']], fuse4: true, v5: true, title: `방벽 몸: ${fuseName('arm_wa_wire', 'arm_sw_mosquito')}`, tag: '철조망 + 모기 떼', desc: '철조망이 번개를 꽂는 자리마다 모기 떼가 붙는다 (번개 맞아 멈칫한 적을 떼가 덮음).' },
      { ...base(['arm_wa_mines', 'arm_tr_mines']), fuse: [['arm_wa_mines', 'arm_tr_mines']], fuse4: true, v5: true, title: `방벽 몸: ${fuseName('arm_wa_mines', 'arm_tr_mines')}`, tag: '지뢰 띠 + 지뢰밭', desc: '지뢰 띠가 터질 때마다 지뢰밭의 지뢰가 벽 줄을 따라 깔린다.' },
      { ...base(['arm_smg', 'arm_wa_shield']), fuse: [['arm_smg', 'arm_wa_shield']], fuse4: true, v5: true, title: `방벽 재료: ${fuseName('arm_smg', 'arm_wa_shield')}`, tag: '기관단총 + 충격 방패', desc: '총탄이 표식을 남기고, 표식된 적을 방패가 그 자리에서 위로 튕겨 낸다 (반응).' },
      { ...base(['arm_laser', 'arm_wa_frost']), fuse: [['arm_laser', 'arm_wa_frost']], fuse4: true, v5: true, title: `방벽 재료: ${fuseName('arm_laser', 'arm_wa_frost')}`, tag: '레이저 소총 + 냉각벽', desc: '광선이 표식을 남긴 적을 냉각벽이 그 자리에서 얼린다.' },
      { ...base(['arm_wa_wire', 'arm_sw_mosquito', 'arm_tr_mines']), fuse: [['arm_wa_wire', 'arm_sw_mosquito'], ['arm_wa_wire', 'arm_tr_mines']], fuse4: true, v5: true, title: '2+1: 철조망 + 모기 떼 + 지뢰밭', tag: '방벽 몸에 둘', desc: '번개 자리에 떼가 붙고, 지뢰가 벽 줄을 따라 깔린다.' },
    ],
  },
  {
    id: 'mix',
    title: '섞어서',
    lead: '보통 무기 넷 + 방벽 둘 + 벽 강화 둘.',
    scenes: [
      {
        ...base(['arm_smg', 'arm_mortar', 'arm_sw_mosquito', 'arm_sp_disc', 'arm_wa_wire', 'arm_wa_shield', 'arm_wl_thorn', 'arm_wl_mend']),
        keep: 26, seconds: 26, wide: true,
        title: '무기 여섯 + 벽 강화 둘', tag: '실전처럼', desc: '앞에서 못 잡은 적이 벽에 붙으면 방벽이 받아친다.',
      },
    ],
  },
];

const page: Page = {
  name: '벽 · 방벽',
  title: '벽 · 방벽: 닿은 적이 벽을 친다',
  lead: '목숨 5 대신 벽 체력. 새 갈래 방벽 여섯 · 벽 강화 넷 · 방벽 합성. 미리보기만 (게임에는 아직).',
  notes: ['괜찮으면 플레이 빌드에 켠다 (RunConfig.wall, 수치 src/data/wall.ts). 벽 체력 · 한 방 피해 · 방벽 세기는 숫자 하나씩.'],
  sections,
};

mount(page);
