import { ARMS } from '../../../src/data/chaos';
import { SPIRIT } from '../../../src/data/fix-spirit';
import { MHAND } from '../../../src/data/fix-mhand';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 개선 spirit · mhand (12-05 6라운드, 유저: "정령이 너무 센 느낌 · 엄청 많이 쏘고 · 색만 다르다", "미사일 손이 누른 위치로 안 날아간다").
 * 같은 장면을 전 (olds: ['spirit'] · ['mhand']) / 지금 나란히. 숫자는 tools/meeting/cat-share.ts (봇 96판) · weapon-audit.ts ONLY=spirit.
 */
const N = (id: string) => ARMS[id]?.name ?? id;
const E = (id: string) => ARMS[id]?.emoji ?? '';

const pair = (tag: string, base: Omit<Scene, 'title' | 'desc'>, title: string, descOld: string, descNow: string): Scene[] => [
  { ...base, title: `${title} · 전`, tag: '전', desc: descOld, olds: [tag], colors: true },
  { ...base, title: `${title} · 지금`, tag: '고침', desc: descNow, colors: true },
];

const IDS = Object.keys(SPIRIT.by).filter((id) => id !== 'arm_drone');

const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      '정령: 피해는 전과 비슷하게 두고 (혼자 Lv3 · 5 ±15%), 쏘는 수와 모양만 바꿨다. 봇 판에서 정령은 피해 몫이 평균 무기의 0.31배로 약한 편인데, 탄은 무기 하나가 초당 20발 (총 6발) 이라 세 보였다',
      `정령은 둘까지 (전: 레벨 업 '+1 마리' 로 셋, 다중 강화면 더). 넘는 몫은 세기로`,
      '정령마다 제 공격 하나: 쿨을 길게, 한 번을 세게. 아래 카드에 하나씩',
      `혼 열 개를 모으면: 전 = 사방 열여섯 발 (모든 정령 같음) → 제 공격을 크게 한 번 (피해 ×${SPIRIT.burstMul}, 크기 ×${SPIRIT.burstSize})`,
      `미사일 손: 전 = 부채꼴로 뻗다가 누른 자리 80px 안 적, 없으면 미사일에서 가까운 적을 쫓아 가는 길에 아무 적에나 부딪혀 터짐 → 누른 자리로 꺾여 들어가 그 자리에서 터진다 (가는 길의 적은 지나침, 발마다 누른 자리 ${MHAND.spread}px 안)`,
      '드론 편대 (🚁) 는 둘까지만, 공격은 그대로. 실린 정령 (다른 몸 안 재료) 은 그대로',
    ],
    scenes: [],
  },
  {
    id: 'nums',
    title: '숫자',
    lead: '혼자: 18초 · 적 14 · 체력 ×12, 씨앗 여섯. 맞힌 수 = 공격이 적에 닿은 수 (탄 수와 비슷).',
    table: [
      ['', '전', '지금'],
      ['정령 하나가 화면에 띄우는 수 (Lv5)', '3', '2'],
      ['혼 폭발', '사방 16발', '제 공격 ×3 크게 한 번'],
      ...IDS.map((id) => [`${E(id)} ${N(id)}`, '같은 구슬 · 화살', SPIRIT.by[id].line]),
    ],
    scenes: [],
  },
  {
    id: 'spirits',
    title: '정령 열둘: 전 / 지금',
    lead: 'Lv5, 적 14 · 체력 ×4. 전은 정령 셋이 같은 구슬을 쏟아붓고, 지금은 둘이 저마다 다르게 친다.',
    compact: true,
    scenes: IDS.flatMap((id) => pair('spirit', { weapons: [id], level: 5, keep: 14, hpMul: 4, seconds: 16 }, `${E(id)} ${N(id)}`, '정령 셋이 구슬을 자주 쏜다. 혼이 차면 사방 열여섯 발.', `${SPIRIT.by[id].line}. 혼이 차면 크게 한 번.`)),
  },
  {
    id: 'mix',
    title: '정령 넷을 같이',
    lead: '전에는 화면이 같은 구슬로 덮였다. 지금은 무기마다 모양이 달라 누가 치는지 보인다.',
    scenes: pair('spirit', { weapons: ['arm_sl_ghost', 'arm_sl_spark', 'arm_sl_genie', 'arm_sl_angel'], level: 4, keep: 18, hpMul: 5, seconds: 18, wide: true }, '유령 · 번개 · 마인 · 천사', '정령 열둘이 같은 구슬을 쏟는다.', '혼 꿰뚫기 · 번개 사슬 · 소용돌이 · 빛 기둥.'),
  },
  {
    id: 'fuse',
    title: '합친 정령',
    lead: '정령이 몸인 합성도 제 공격에 재료 반응이 붙는다.',
    scenes: pair('spirit', { weapons: ['arm_sl_spark', 'arm_shotgun'], fuse: [['arm_sl_spark', 'arm_shotgun']], fuse4: true, v5: true, level: 3, keep: 16 }, `${N('arm_sl_spark')} > ${N('arm_shotgun')}`, '번개 구슬마다 반응.', '번개 사슬마다 반응.'),
  },
  {
    id: 'missile',
    title: '미사일 손: 누른 자리로',
    lead: '같은 자리 넷을 차례로 누른다 (빈 곳 포함). 전은 누른 자리를 거의 무시하고 적을 쫓는다.',
    scenes: pair(
      'mhand',
      { weapons: ['arm_missile'], level: 3, keep: 12, hpMul: 3, seconds: 16, tapSpots: { at: [[0.25, 0.32], [0.72, 0.45], [0.5, 0.25], [0.3, 0.55]], every: 1.6 } },
      `${E('arm_missile')} ${N('arm_missile')}`,
      '뻗었다가 누른 자리 둘레 적, 없으면 가까운 적. 가는 길에 부딪히면 거기서 터진다.',
      '뻗었다가 누른 자리로 꺾여 들어가 그 자리에서 터진다.',
    ),
  },
];

const page: Page = {
  name: '정령 · 미사일 손',
  title: '정령 열둘 · 미사일 손 고침',
  lead: '정령은 탄을 줄이고 저마다 다른 공격으로, 미사일 손은 누른 자리로 날아가 터지게.',
  sections,
};
mount(page);
