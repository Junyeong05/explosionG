import { ARMS } from '../../../src/data/chaos';
import { RULEFIX } from '../../../src/data/fix-rulefix';
import { mount, type Page, type Scene, type Section } from '../runtime';
import { NUMS } from './r1-rulefix-nums';

/**
 * 개선 1라운드 rulefix (12-01): 합성 규칙 넷 + 잠금 의심 (docs/design/balance-sweep.md 찾은 것 2~5 · 7).
 * 같은 짝을 전 (olds: ['rulefix']) · 지금으로 나란히. 숫자는 봇 (짝마다 씨앗 여섯, 18초, 적 14 유지, Lv3): 따로 둔 판 대비 합친 판 피해 배수 · 놓침.
 */
const N = (id: string) => ARMS[id]?.name ?? id;
const TAG = 'rulefix';

const pair = (a: string, b: string, descOld: string, descNow: string, more: Partial<Scene> = {}): Scene[] => {
  const base = { weapons: [a, b], fuse: [[a, b]] as [string, string][], fuse4: true, v5: true, level: 3, colors: true, code: `${a.slice(4)}>${b.slice(4)}`, ...more };
  return [
    { ...base, title: `${N(a)} + ${N(b)} · 전`, tag: '전', desc: descOld, olds: [TAG] },
    { ...base, title: `${N(a)} + ${N(b)} · 지금`, tag: '지금', desc: descNow },
  ];
};

export const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      `음파 재료: 반응이 음파 제 파동만큼 크다 (반경 = 제 사거리 × ${RULEFIX.waveR}), 제 얼림도 실린다. 합성이 미는 건 선 쪽으로 안 민다`,
      '장판 재료: 제 장판 크기 · 지속 · 피해 그대로 (얼리는 장판도 피해를 낸다)',
      '버프 주문 (분신 · 대분신 · 가속): 늘 재료. 짝의 무기가 몸, 카드 이름 · 글도 그 순서',
      `주문 재료: 제 쿨다운 × ${RULEFIX.spellGap} 에 한 번 (몸마다), 한 번의 세기는 그대로 + 제 주문도 한 번`,
      '잠금 의심 셋: 측정 탓 (아래 5)',
    ],
    scenes: [],
  },
  {
    id: 'sound',
    title: '1. 음파 재료',
    lead: '전: 음파가 재료가 되면 제 큰 파동(사거리 전체)을 잃고 작은 충격(반경 50~90)만, 그 자리에서 사방으로 밀어 아래 적이 선 쪽으로 갔다.',
    scenes: [
      ...pair('arm_f_lava', 'arm_s_megaphone', '확성기가 작은 충격만, 얼림이 없어 용암 피해도 줄었다. 따로의 ×0.48, 놓침 9 → 24.', '확성기 제 파동 크기로 울리고 얼린다. 따로의 ×1.09, 놓침 10.'),
      ...pair('arm_cannon', 'arm_s_trumpet', '나팔이 무리를 사방으로 날려 아래 적이 선 쪽으로. 따로의 ×0.77, 놓침 4 → 22.', '날려 보내도 선 쪽으로는 안 간다. 따로의 ×1.46, 놓침 5.'),
    ],
  },
  {
    id: 'field',
    title: '2. 장판 재료',
    lead: '전: 재료 장판은 반경 34 · 지속 1.2초 고정, 얼리는 장판(빙벽탑 · 눈밭 · 빙판 · 냉각탑 · 타르)은 얼리기만 하고 피해 0.',
    scenes: [
      ...pair('arm_smg', 'arm_t_icewall', '빙벽탑이 얼리기만 (피해 몫 0). 따로의 ×0.85.', '빙벽탑 제 크기로 얼리고 제 피해. 따로의 ×1.84.'),
      ...pair('arm_r_freeze', 'arm_f_snow', '눈밭이 얼리기만 (피해 몫 0). 따로의 ×0.36.', '눈밭이 제 크기 · 피해로 깔린다. 따로의 ×3.52.'),
    ],
  },
  {
    id: 'buff',
    title: '3. 버프 주문은 늘 재료',
    lead: '전: 분신 · 가속이 몸이면 몸이 쏘는 게 없어 재료가 아예 안 나갔다 (따로의 ×0). 지금은 같은 카드를 골라도 짝의 무기가 몸.',
    scenes: [
      ...pair('arm_m_clone', 'arm_t_icewall', '분신이 몸: 빙벽탑이 한 번도 안 나간다. 따로의 ×0.00.', '빙벽탑이 몸, 분신이 재료 (빙벽탑이 두 배로 자주). 따로의 ×4.26.'),
      ...pair('arm_m_clone', 'arm_volcano', '분신이 몸: 화산이 반응으로만. 따로의 ×0.54.', '화산이 몸, 재료 분신이 화산을 바로 한 번 더. 따로의 ×1.48, 놓침 24 → 12.'),
    ],
  },
  {
    id: 'spell',
    title: '4. 주문 재료는 제 쿨다운 절반에 한 번',
    lead: '전: 몸이 맞힐 때마다 주문 (처치마다 에너지가 차고 공명 땐 0.3초마다) + 주문 피해. 되돌리기 재료 점수 ×17.4.',
    scenes: [
      ...pair('arm_sp_donut', 'arm_m_recall', '되돌리기가 쉬지 않고 터진다. 따로의 ×15.4.', '되돌리기 7초에 한 번, 제 주문으로 앞줄 다섯을 위로. 따로의 ×3.9, 놓침 10 → 2.'),
      ...pair('arm_r_cutter', 'arm_m_poly', '변이가 쉬지 않고 터진다. 따로의 ×27.9.', '변이 6초에 한 번 + 앞줄 넷 변이. 따로의 ×11.6.'),
    ],
  },
  {
    id: 'lock',
    title: '5. 잠금 의심은 측정 탓',
    lead: '봇 짝마다 씨앗 넷 (Lv3 18초, 적 14 유지). 제어 저항(1.5초 멈추면 2초 안 멈춤) 이 있으면 멈춤은 오래 보면 43% 를 못 넘는다.',
    table: [
      ['몸 > 재료', '멈춤 그냥 → 고침 · 적 수명'],
      ['토네이도 > 화염 손', '77% → 32% · 2.8초'],
      ['냉동 광선 > 강철 구', '65% → (없음) · 0.4초'],
      ['토네이도 > 모기 떼', '53% → 21% · 2.4초'],
      ['토네이도 > 빛 정령', '65% → 24% · 4.7초'],
    ],
    list: [
      '그냥 잰 멈춤 = 판 끝에 멈춤이 켜진 적-초. 제어 저항 중인 적도 무기가 다시 켜 두면 멈춤으로 잡히는데 실제로는 걷는다 (토네이도는 매 순간 붙잡음을 켠다)',
      '합성 판엔 적이 금방 죽어 (수명 2~5초) 저항이 차기 전 첫 1.5초가 몫 대부분. 고침 = 3.5초 넘게 산 적이 저항 아닐 때 멈춘 몫 (봇 측정도 이걸로 바꿈)',
      '적이 내려오는 빠르기 (px/초, 따로 → 합침): 15.8 → 21.1 · 18.1 → 45.1 · 14.2 → 16.8 · 16.9 → 18.8. 놓침 0~3: 막아서 못 오는 게 아니라 금방 잡힌다. 게임 코드는 그대로',
    ],
    scenes: [
      { title: `${N('arm_tornado')} + ${N('arm_flame')}`, tag: '지금 그대로', weapons: ['arm_tornado', 'arm_flame'], fuse: [['arm_tornado', 'arm_flame']], fuse4: true, v5: true, level: 3, colors: true, taps: true, desc: '적이 토네이도에 붙잡혀 불바다에서 금방 죽는다 (멈춘 채 죽은 시간이 멈춤으로 잡혔다). 놓침 0, 적은 따로 둔 판보다 빨리 내려온다.' },
    ],
  },
  {
    id: 'nums',
    title: '숫자 (봇 전 → 지금)',
    lead: NUMS.lead,
    table: NUMS.table,
    list: NUMS.list,
    scenes: [],
  },
];

const page: Page = {
  name: '합성 규칙 넷',
  title: '합성 규칙 넷: 음파 · 장판 · 버프 주문 · 주문 재료',
  lead: '왼쪽 전, 오른쪽 지금. 같은 짝 · 같은 난수. 공통 규칙만 바꿨다 (무기 id 로 갈리는 예외 없음).',
  notes: ['수치 src/data/fix-rulefix.ts · 코드 src/sim/fusion.ts "개선 rulefix" · 측정 tools/meeting/balance-sweep.ts (OLDS=rulefix 가 전).'],
  sections,
};

// 묶음 페이지(r1.ts)에서 불러올 땐 따로 띄우지 않는다
if (!(globalThis as { __combo?: boolean }).__combo) mount(page);
