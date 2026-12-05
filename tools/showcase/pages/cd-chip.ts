import { ARMS } from '../../../src/data/chaos';
import type { CdLook } from '../../../src/render/chaosDraw';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 쿨타임 보이는 법 시안 (12-06 유저: "우측 상단 쿨타임 도는 거 좋기는 한데 조금 가리는 느낌", "쿨타임 칩 어떻게 표시할지 여러 개 시안 뽑아 봐").
 * 같은 판 (무기 아홉 · 손공격 하나 · 수동 둘) 을 Renderer.cdLook 만 바꿔 나란히. 게임 그림 그대로 (art: c11 · 돌 받침).
 */
const LOAD = ['arm_mortar', 'arm_tesla', 'arm_revolver', 'arm_sheep', 'arm_th_melon', 'arm_railgun', 'arm_sl_pumpkin', 'arm_bell', 'arm_meteor', 'arm_zap', 'arm_power', 'arm_haste'];
const names = LOAD.filter((id) => ARMS[id].cat !== 'passive').map((id) => ARMS[id].name).join(' · ');

const base: Omit<Scene, 'title' | 'desc'> = { weapons: LOAD, level: 3, keep: 22, hpMul: 6, seconds: 20, art: true, taps: true, wide: true };

const V: [CdLook, string, string, string][] = [
  ['top', '지금: 오른쪽 위 칩', '지금', '무기마다 오른쪽 위 작은 원 (그림 · 레벨 숫자 · 둘레가 차오르는 쿨). 한눈에 다 보이지만 무기가 늘면 줄이 길어지고, 적이 그 자리로 내려오면 겹친다.'],
  ['dim', 'A. 칩 작게 · 흐리게', '가림 줄임', '칩을 0.7배로 줄이고 늘 반쯤 투명. 그 자리에 적이 들어오면 더 흐려져 적이 먼저 보인다. 자리는 그대로라 익숙함은 남는다.'],
  ['rim', 'B. 받침 테두리 띠', '추천', '위 칩을 빼고, 아래 돌 받침 둘레에 쿨 띠가 차오른다. 다 차면 띠가 사라지고, 쏘는 순간 받침이 한 번 번쩍. 무기 그림 바로 옆이라 "어느 무기" 를 따로 찾을 필요가 없다.'],
  ['pie', 'C. 받침 위 그늘이 걷힘', '게임 아이콘식', '남은 쿨만큼 받침 위에 어두운 부채꼴이 덮였다가 시계 방향으로 걷힌다 (스킬 아이콘 쿨다운처럼). 차는 게 크게 보이는 대신 무기 그림이 잠깐 어두워진다.'],
  ['bar', 'D. 받침 아래 막대', '조용함', '받침 바로 아래 가는 막대가 찬다. 받침 그림을 덮지 않고 가장 조용하다. 대신 작아서 눈에 덜 띈다.'],
  ['none', 'E. 표시 없음 · 쏠 때 번쩍', '가장 깨끗', '쿨 표시를 없애고 쏘는 순간 받침만 번쩍. 판이 가장 깨끗하다. "곧 쏜다" 는 못 읽는다.'],
];

const sections: Section[] = [
  {
    id: 'what',
    title: '같은 판, 쿨타임만 다르게',
    lead: `무기 아홉 (${names}) Lv3, 수동 둘 (화력 · 속사). 손공격 (번개 손) 은 받침이 없어서 B~E 에서도 위에 작게 남는다. 0.6초보다 짧은 쿨은 차오르는 게 깜빡임만 되니 받침 쪽에선 번쩍만.`,
    list: [
      '지금: 오른쪽 위 칩 줄 (무기 수만큼, 9개 넘으면 두 줄)',
      'A: 위 칩 그대로 작게 · 흐리게 (적이 오면 더 흐리게)',
      'B · C · D: 위 칩을 빼고 아래 받침에서 보여 준다 (테두리 띠 · 그늘 · 막대)',
      'E: 쿨 표시 없이 쏠 때만 받침이 번쩍',
    ],
    scenes: [],
  },
  {
    id: 'cards',
    title: '시안 여섯',
    lead: '각 카드는 실제 게임 화면이 20초씩 반복. 위쪽 오른편과 아래 받침 줄을 비교해 보세요.',
    scenes: V.map(([cd, title, tag, desc]) => ({ ...base, cd, title, tag, desc })),
  },
];

const page: Page = {
  name: '쿨타임 시안',
  title: '쿨타임 보이는 법 · 시안 여섯',
  lead: '오른쪽 위 쿨타임 칩이 판을 가리는 문제. 같은 판에서 표시만 바꿔 나란히 봅니다.',
  sections,
};
mount(page);
