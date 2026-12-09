import { ARMS } from '../../../src/data/chaos';
import type { WireLook } from '../../../src/render/chaosDraw';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 배선 이음 보이는 법 시안 (12-09 유저: "잇기 괜찮은 것 같은데 어떤 식으로 이어지는지 잘 안 보인다. 어떻게 보여 줄지 시안 쫙 뽑아 봐").
 * 같은 판 · 같은 이음을 Renderer.wireLook 만 바꿔 나란히 (chaosDraw.ts WireLook). 게임 그림 그대로 (art: c11 · 돌 받침).
 */
const n = (id: string) => `${ARMS[id].emoji} ${ARMS[id].name}`;

// 판 하나: 사슬 넷 + 갈라지기 하나
const A1 = ['arm_g_carbine', 'arm_cannon', 'arm_s_guitar', 'arm_sp_disc', 'arm_sw_mosquito'];
const W1: [string, string][] = [
  ['arm_g_carbine', 'arm_cannon'],
  ['arm_cannon', 'arm_s_guitar'],
  ['arm_s_guitar', 'arm_sp_disc'],
  ['arm_g_carbine', 'arm_sw_mosquito'],
];
// 판 둘: 무기 아홉 · 이음 다섯 (난전)
const A2 = ['arm_mortar', 'arm_tesla', 'arm_revolver', 'arm_sheep', 'arm_th_melon', 'arm_railgun', 'arm_sl_pumpkin', 'arm_bell', 'arm_meteor'];
const W2: [string, string][] = [
  ['arm_revolver', 'arm_th_melon'],
  ['arm_th_melon', 'arm_bell'],
  ['arm_tesla', 'arm_sheep'],
  ['arm_mortar', 'arm_sl_pumpkin'],
  ['arm_railgun', 'arm_meteor'],
];

const V: [WireLook, string, string, string][] = [
  ['arc', '지금: 받침 사이 활 선', '지금', '받침 줄 위로 A → B 활 모양 점선, 흐르는 점, B 쪽 화살촉. 열리면 선이 잠깐 굵어진다. 누가 누구에게 이어졌는지는 보이지만, 판 위 어디서 열렸는지는 안 보인다.'],
  ['pop', 'A. 열린 자리 표시', '자리', '열린 자리에 A 색 고리가 퍼지고 그 가운데 B 그림이 톡 튀어나왔다 사라진다. "여기서 B 가 나왔다" 가 바로 보인다. A 가 누군지는 고리 색으로만.'],
  ['beam', 'B. B 받침에서 날아감', '출발', 'B 받침에서 열린 자리로 빛줄이 그어지고 닿은 곳에 고리. B 가 제 자리에서 A 가 맞힌 곳으로 "불려 가는" 모습. 여럿이면 받침 줄에서 판으로 줄이 많이 선다.'],
  ['chain', 'C. 사슬 번개', '넓어짐', '신호가 온 곳 → 열린 자리를 꺾인 번개로 잇는다 (1단은 A 받침에서, 그 아래는 앞 단이 열린 자리에서). 깊을수록 굵다. 사슬이 판에 퍼져 나가는 게 보인다.'],
  ['tag', 'D. 꼬리표 "A ▸ B"', '글 없이 그림', '열린 자리 위에 작은 꼬리표 (A 그림 ▸ B 그림) 가 떠올랐다 사라진다. 가장 또렷하지만 자주 열리면 꼬리표가 많아진다.'],
  ['circuit', 'E. 받침 아래 회로', '판 깨끗', '받침 아래로 회로 줄 (A 에서 내려가 B 까지). 열릴 때마다 흰 신호 점이 A → B 로 달려가고 B 받침이 A 색으로 번쩍. 판 위는 그대로 깨끗하고, 이음은 아래 줄에서 읽는다.'],
  ['mix', 'F. 섞음: 회로 + 자리 + 2단부터 번개', '추천 후보', '받침 아래 회로 (누가 누구에게) + 열린 자리 표시 (어디서) + 2단 이상만 사슬 번개 (넓어짐). 셋을 다 보이되 1단 번개는 빼서 덜 붐빈다.'],
];

const base1: Omit<Scene, 'title' | 'desc'> = { weapons: A1, wires: W1, level: 3, keep: 18, hpMul: 6, seconds: 20, art: true, wide: true };
const base2: Omit<Scene, 'title' | 'desc'> = { weapons: A2, wires: W2, level: 3, keep: 24, hpMul: 8, seconds: 20, art: true, wide: true };

const sections: Section[] = [
  {
    id: 'what',
    title: '같은 판, 이음 보이는 법만 다르게',
    lead: '배선 테스트 판 그대로 (이은 B 는 원래대로도 쏘고, A 가 내보낼 때 그 자리에서 더 열린다). 그림만 바뀐다.',
    list: [
      `판 하나 (사슬): ${W1.map(([a, b]) => `${n(a)} → ${n(b)}`).join(' · ')}`,
      `판 둘 (난전, 무기 아홉): ${W2.map(([a, b]) => `${n(a)} → ${n(b)}`).join(' · ')}`,
      '보여 줄 것 셋: ① 누가 누구에게 이어졌나 ② 판 위 어디서 열렸나 ③ 사슬이 어떻게 퍼지나',
    ],
    table: [
      ['시안', '① 누가 → 누구', '② 어디서', '③ 퍼짐', '판 덮음'],
      ['지금 (활 선)', '받침 위 활', '—', '—', '적음'],
      ['A 자리', '색으로만', '고리 + B 그림', '—', '보통'],
      ['B 날아감', 'B 받침 → 자리', '고리', '—', '많음'],
      ['C 사슬 번개', '번개 색', '점', '번개', '보통'],
      ['D 꼬리표', 'A ▸ B 그림', '꼬리표', '—', '많음'],
      ['E 회로', '아래 회로 + 신호 점', '—', '—', '없음'],
      ['F 섞음', '아래 회로', '고리 + B 그림', '2단부터 번개', '보통'],
    ],
    scenes: [],
  },
  {
    id: 'one',
    title: '판 하나: 사슬 넷 + 갈라지기',
    lead: `${n('arm_g_carbine')} 이 5발 맞힐 때마다 → 그 자리에서 ${n('arm_cannon')} 포탄 → 터진 자리에서 ${n('arm_s_guitar')} 고리 → 고리가 닿은 적에서 ${n('arm_sp_disc')} 원반. ${n('arm_g_carbine')} 은 ${n('arm_sw_mosquito')} 구름으로도 갈라진다.`,
    scenes: V.map(([wireLook, title, tag, desc]) => ({ ...base1, wireLook, title, tag, desc })),
  },
  {
    id: 'two',
    title: '판 둘: 무기 아홉 · 이음 다섯 (난전)',
    lead: '실제 판처럼 붐빌 때도 읽히는지. 다섯만 (지금 · A · C · E · F).',
    scenes: V.filter(([k]) => ['arc', 'pop', 'chain', 'circuit', 'mix'].includes(k)).map(([wireLook, title, tag, desc]) => ({ ...base2, wireLook, title, tag, desc })),
  },
];

const page: Page = {
  name: '이음 시안',
  title: '배선 이음 보이는 법 · 시안 일곱',
  lead: '잇기는 괜찮은데 "어떻게 이어지는지" 가 잘 안 보인다. 같은 판에서 보이는 법만 바꿔 나란히 봅니다.',
  sections,
};
mount(page);
