import { ARMS } from '../../../src/data/chaos';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 배선 규칙 시안: 표시 → 거둠 → 터짐 (12-09 유저: "맞히면 저거 나가는 구조가 맘에 안 든다" → "지금 세워진 규칙을 쓸 수 없나" → "시안 만들어 줘").
 * 합성 v4 상태 반응 (A 가 남기고 B 가 노림) + 연쇄 폭발 (거둔 적이 터짐) 을 이음에 씀. RunConfig.wireRule = 'mark', 수치 data/wire.ts WIRE_MARK.
 * 같은 판 · 같은 이음을 지금 (relay) 과 나란히.
 */
const n = (id: string) => `${ARMS[id].emoji} ${ARMS[id].name}`;

const A1 = ['arm_g_carbine', 'arm_cannon', 'arm_s_guitar', 'arm_sp_disc', 'arm_sw_mosquito'];
const W1: [string, string][] = [
  ['arm_g_carbine', 'arm_cannon'],
  ['arm_cannon', 'arm_s_guitar'],
  ['arm_s_guitar', 'arm_sp_disc'],
  ['arm_g_carbine', 'arm_sw_mosquito'],
];
const A2 = ['arm_mortar', 'arm_tesla', 'arm_revolver', 'arm_sheep', 'arm_th_melon', 'arm_railgun', 'arm_sl_pumpkin', 'arm_bell', 'arm_meteor'];
const W2: [string, string][] = [
  ['arm_revolver', 'arm_th_melon'],
  ['arm_th_melon', 'arm_bell'],
  ['arm_tesla', 'arm_sheep'],
  ['arm_mortar', 'arm_sl_pumpkin'],
  ['arm_railgun', 'arm_meteor'],
];
// 짝 하나씩: 갈래가 다른 네 짝
const PAIRS: [string, string][] = [
  ['arm_g_carbine', 'arm_cannon'],
  ['arm_s_guitar', 'arm_mortar'],
  ['arm_revolver', 'arm_th_melon'],
  ['arm_sw_mosquito', 'arm_bell'],
];

const RELAY = '지금: A 가 내보내는 순간 그 자리에서 B 가 하나 더 열린다 (B 는 따로도 쏨).';
const MARK = '새: 따로 열리는 건 없다. A 가 맞힌 적에 A 색 표시 (3초), B 는 제 쿨다운대로 쏘되 표시된 적을 노리고, 맞히면 ×2 + 그 적이 터진다. 터짐은 B 몫이라 옆 표시 적도 터지고, B 가 남긴 표시는 C 가 거둔다.';

const sc = (base: Omit<Scene, 'title' | 'desc'>, mark: boolean, title: string, desc: string, extra: Partial<Scene> = {}): Scene => ({
  ...base,
  ...extra,
  wireRule: mark ? 'mark' : 'relay',
  wireLook: 'arc',
  title,
  tag: mark ? '새: 표시 → 거둠' : '지금: 열림',
  desc,
});
const base1: Omit<Scene, 'title' | 'desc'> = { weapons: A1, wires: W1, level: 3, keep: 18, hpMul: 6, seconds: 20, art: true, wide: true };
const base2: Omit<Scene, 'title' | 'desc'> = { weapons: A2, wires: W2, level: 3, keep: 24, hpMul: 8, seconds: 20, art: true, wide: true };

const sections: Section[] = [
  {
    id: 'rule',
    title: '규칙: 표시 → 거둠 → 터짐',
    lead: '"A 를 맞히면 B 가 나간다" 대신, 이미 있는 두 규칙을 이음에 썼다: 합성 v4 상태 반응 (A 가 남기고 B 가 노림) + 연쇄 폭발 (거둔 적이 터짐).',
    table: [
      ['', '지금 (열림)', '새 (표시 → 거둠)'],
      ['A 가 하는 일', '몇 번 맞힐 때마다 B 를 그 자리에 연다', '맞힌 적에 제 색 표시를 남긴다 (3초, 고리가 줄어듦 · 머리 위 마름모)'],
      ['B 가 하는 일', '따로 쏘고 + A 가 열어 줄 때 한 번 더', '제 쿨다운대로만 쏜다. 대신 A 가 표시한 적을 노림'],
      ['이음의 이득', '공격 하나가 더 나옴 (판이 붐빔)', '표시된 적을 맞히면 ×2 + 그 적이 터짐 (반응!)'],
      ['사슬 (A → B → C)', 'B 가 열린 자리에서 C 가 또 열림', 'B 가 거두며 남긴 표시를 C 가 거둠 → 연쇄 ×3 · ×4'],
      ['판 위 물체', '이음마다 늘어남', '그대로 (터짐 고리만)'],
    ],
    list: [
      '거둔 적이 터지는 폭발은 B 몫이라, 그 둘레의 A 표시 적도 함께 터진다 (몰려 있으면 연달아)',
      'A 가 자주 · 넓게 맞히는 무기면 표시가 많이 깔리고, B 가 세고 드문 무기면 한 방이 크게 반응한다 → 짝 고르는 이유가 생김',
      `수치: 표시 3초 · 반응 ×2 · 터짐 = 그 한 방 × 0.7, 반지름 38 + 깊이마다 8 (data/wire.ts WIRE_MARK). 아직 밸런스는 안 맞춤`,
    ],
    scenes: [],
  },
  {
    id: 'chain',
    title: '사슬 판: 지금 vs 새',
    lead: `${W1.map(([a, b]) => `${n(a)} → ${n(b)}`).join(' · ')}. 카드 아래 숫자: 지금은 "열림", 새 규칙은 "거둠".`,
    scenes: [sc(base1, false, '지금: 열림', RELAY), sc(base1, true, '새: 표시 → 거둠 → 터짐', MARK)],
  },
  {
    id: 'pairs',
    title: '짝 하나씩: 지금 vs 새',
    lead: '무기 둘, 이음 하나만. 새 규칙에서 A 표시 (색 고리) 가 깔리고 B 가 그 적을 골라 터뜨리는 게 보이는지.',
    scenes: PAIRS.flatMap(([a, b]) => {
      const base: Omit<Scene, 'title' | 'desc'> = { weapons: [a, b], wires: [[a, b]], level: 3, keep: 14, hpMul: 5, seconds: 16, art: true };
      return [
        sc(base, false, `지금: ${n(a)} → ${n(b)}`, `${n(a)} 이 내보낼 때마다 그 자리에 ${n(b)} 가 하나 더.`),
        sc(base, true, `새: ${n(a)} → ${n(b)}`, `${n(a)} 이 맞힌 적에 표시, ${n(b)} 가 표시된 적을 노려 맞히면 ×2 + 터짐.`),
      ];
    }),
  },
  {
    id: 'brawl',
    title: '난전 판: 지금 vs 새 (무기 아홉 · 이음 다섯)',
    lead: `실제 판처럼 붐빌 때. ${W2.map(([a, b]) => `${n(a)} → ${n(b)}`).join(' · ')}`,
    scenes: [sc(base2, false, '지금: 열림', RELAY), sc(base2, true, '새: 표시 → 거둠 → 터짐', MARK)],
  },
];

const page: Page = {
  name: '배선 규칙',
  title: '배선 규칙 시안 · 표시 → 거둠 → 터짐',
  lead: '"A 를 맞히면 B 가 나간다" 대신 있는 규칙 (상태 반응 + 연쇄 폭발) 으로 잇기. 같은 판 · 같은 이음을 지금과 나란히.',
  sections,
};
mount(page);
