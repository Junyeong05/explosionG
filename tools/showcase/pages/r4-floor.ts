import { ARMS } from '../../../src/data/chaos';
import { FLOOR } from '../../../src/data/fix-floor';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 개선 floor (12-02 4라운드): 기본 무기 · 합성의 바닥 올리기. 같은 장면을 전 (olds: ['floor']) / 지금 나란히.
 * 숫자는 tools/meeting/weapon-audit.ts (혼자 Lv1 · 3 · 5, 씨앗 여섯) · floor-start.ts (시작 무기 템포 판) · balance-sweep.ts (합성, 씨앗 여섯).
 */
const N = (id: string) => ARMS[id]?.name ?? id;

const pair = (base: Omit<Scene, 'title' | 'desc'>, title: string, descOld: string, descNow: string): Scene[] => [
  { ...base, title: `${title} · 전`, tag: '전', desc: descOld, olds: ['floor'], colors: true },
  { ...base, title: `${title} · 지금`, tag: '바닥', desc: descNow, colors: true },
];
const fusePair = (a: string, b: string, descOld: string, descNow: string, more: Partial<Scene> = {}): Scene[] =>
  pair({ weapons: [a, b], fuse: [[a, b]], fuse4: true, v5: true, level: 3, keep: 16, code: `${a.slice(4)}>${b.slice(4)}`, ...more }, `${N(a)} > ${N(b)}`, descOld, descNow);

const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      '고점은 그대로: 센 무기 · 센 짝은 손대지 않고, 약한 쪽만 원인을 찾아 고쳤다',
      `조준이 헛돌던 것: 충전 광선 넷 (레일건 · 죽음의 광선 · 하이퍼 빔 · 분광 광선) 은 가장 단단한 적 쪽 → 줄에 적이 가장 많이 선 쪽. 기둥 셋 (위성 레이저 · 태양 · 달빛) 은 둥글게 모인 곳 → 세로줄에 적이 가장 많은 곳`,
      `줄기 광선 (레이저 소총 · 펄스 · 프리즘 …): 한 적에 오래 붙을수록 세지는데 (최대 ×4) 죽이면 0 부터 다시 달궈, 레벨 업으로 빨리 죽일수록 덜 셌다 → 달군 시간 ${Math.round(FLOOR.rampKeep * 100)}% 를 다음 적에 넘긴다`,
      `분열 폭탄: 조각이 늘 같은 80px 고리에 떨어져 빈 데서 터졌다 → 둘레 ${FLOOR.bitR}px 안 적을 하나씩 노리고, 남는 조각은 조각 수만큼 넓은 고리에 (조각 +2 레벨 업이 이제 먹는다)`,
      `블랙홀 건: 구슬이 처음 닿은 적에서 바로 터져 빨아들이지 못했다 → 닿으면 멈춰 ${FLOOR.orbHold}초 빨아들인 뒤 터진다`,
      '독수리 · 야간 맹금: 늘 체력이 가장 많은 적을 쳐서 다친 적은 버려 두고 새 적을 쳤다 (Lv1 처치 0) → 이번 한 방으로 끝낼 수 있는 단단한 적 먼저, 없으면 가장 단단한 적 중 가장 다친 적',
      `수치가 낮은 것 (조준을 고쳐도 갈래 가운데의 절반 근처, 제어가 본업 아님): ${Object.entries(FLOOR.dmg).map(([id, k]) => `${N(id)} ×${k}`).join(' · ')}`,
      `시작 무기: 첫 웨이브에 사거리 안 적이 없으면 무리가 가장 짧은 사거리 끝 안까지 들어온다 (앰프 · 산탄총 · 하울링 첫 처치 9~10초 → 2.5초). 쿨이 ${FLOOR.startCd}초 넘는 시작 무기 (운석우 12 · 폭격기 · 네이팜 10 · 분쇄 트랙터 9) 는 쿨 ${FLOOR.startCd}초 (한 번의 세기 그대로)`,
      `합성: 블랙홀 건이 몸이면 구슬이 터질 때 반응 (전: 한 번도 안 남) · 쿨 긴 재료는 몸이 제 쿨다운 넘게 못 실어 나르면 제 무기 그대로 한 번 (에너지 안 씀) · 장판 재료 반경 ×${FLOOR.zoneR} 지속 ×${FLOOR.zoneT} (얼림 · 끌기 · 거품은 피해 ×${FLOOR.zoneDmg}) · 화면 쓸기 재료는 반응도 제 쓸기 · 줄 모양 몸 (광선) 이 놓는 재료는 줄 위 적 자리를 따라`,
      '얼림 · 밀어내기가 본업인 무기 (냉각탑 · 타르 · 고압 수포 …) 는 의도라 그대로 (2라운드 점검 표)',
    ],
    scenes: [],
  },
  {
    id: 'nums',
    title: '숫자',
    lead: '전 = 꼬리표 floor. 혼자: 무기 319 (융합 · 피해 없는 주문 뺌) Lv1 · 3 · 5, 씨앗 여섯, 18초 · 적 14 · 체력 ×12. 시작 무기: 엔드리스 템포 판 첫 60초 (카드 없이), 봇 판 첫 120초 (씨앗 열둘).',
    table: [
      ['', '전', '지금'],
      ['혼자: 아래 10% 경계 (갈래 가운데 대비, 전 가운데 기준) · 제어 무기 뺀 것', '0.68 · 0.72', '0.69 · 0.73'],
      ['혼자: 갈래 가운데의 절반 아래 (제어 무기 뺀 것)', '14 (4)', '11 (1)'],
      ['혼자: 전 아래 10% (제어 뺀 31) 평균', '0.63', '0.68'],
      ['광선 갈래 가운데 Lv1 / 3 / 5', '3,652 / 4,682 / 6,410', '4,219 / 6,160 / 8,578'],
      ['충전 광선 넷 · 기둥 셋 · 줄기 광선 열하나', '—', '×1.33~1.62 · ×1.06~1.23 · ×1.1~1.5'],
      ['분열 폭탄 · 블랙홀 건 Lv1 / 5', '3,277 / 4,702 · 2,301 / 3,682', '5,709 / 7,771 · 3,460 / 5,603'],
      ['시작 무기: 첫 처치 가운데 · 5초 넘는 무기', '3.7초 · 7', '2.4초 · 0'],
      ['└ 앰프 · 산탄총 · 하울링 첫 처치', '9.9 · 9.3 · 8.7초', '2.6 · 2.8 · 2.5초'],
      ['시작 무기 봇 판 2분 안에 끝 (29 × 12판) · 운석우', '15 · 5/12', '10 · 0/12'],
      ['합성 1+1 아래 10% · 따로보다 약한 짝', '×1.47 · 23', '×1.62 · 14'],
      ['장판 재료 점수 · 화면 쓸기 재료 점수', '1.56 · 1.84', '2.02 · 2.97'],
      ['블랙홀 건 > 소용돌이 · 지진 > 홍수 (놓침)', '×0.87 (29) · ×0.57 (25)', '×1.73 (9) · ×0.90 (14)'],
      ['합성 위 10% 짝: 합친 피해 (고점)', '—', '×1.00 (10% 넘게 준 짝 0)'],
      ['엔드리스 봇 32판 웨이브 · 판 길이', '24.22 · 7.09분', '24.22 · 7.12분'],
    ],
    scenes: [],
  },
  {
    id: 'aim',
    title: '줄로 치는 무기: 조준 · 달굼',
    lead: '화면 끝까지 꿰뚫는 한 방과 위에서 내리꽂는 기둥. 한 번에 몇 마리가 줄에 서 있나가 세기다.',
    scenes: [
      ...pair({ weapons: ['arm_railgun', 'arm_r_hyper'], level: 3, keep: 16, seconds: 20 }, `${N('arm_railgun')} · ${N('arm_r_hyper')}`, '가장 단단한 적 쪽으로 쏴서 줄에 두셋.', '적이 가장 많이 늘어선 줄로 쏜다. 같으면 단단한 적 쪽.'),
      ...pair({ weapons: ['arm_laser', 'arm_r_prism'], level: 5, keep: 16, hpMul: 6 }, `${N('arm_laser')} · ${N('arm_r_prism')} Lv5`, '적을 죽이면 줄기가 처음 세기로 돌아가 다시 달군다.', '달군 세기 일부를 지닌 채 다음 적으로 옮겨 간다.'),
      ...pair({ weapons: ['arm_satellite', 'arm_r_sunbeam'], level: 3, keep: 16, seconds: 20 }, `${N('arm_satellite')} · ${N('arm_r_sunbeam')}`, '둥글게 모인 곳에 내리꽂아 기둥 폭에 한둘.', '세로로 늘어선 줄에 내리꽂는다.'),
    ],
  },
  {
    id: 'hit',
    title: '맞는 폭 · 끝내기',
    lead: '터지는 조각 · 빨아들이는 구슬 · 단단한 적 내리꽂기.',
    scenes: [
      ...pair({ weapons: ['arm_banana'], level: 5, keep: 16, seconds: 20 }, `${N('arm_banana')} Lv5`, '조각 아홉이 같은 80px 고리에 떨어진다. 적이 없는 데서 터지는 조각이 많다.', '조각이 둘레 적을 하나씩 노리고, 남는 조각은 넓은 고리에.'),
      ...pair({ weapons: ['arm_orbgun'], level: 3, keep: 16 }, N('arm_orbgun'), '구슬이 처음 닿은 적에서 바로 터진다.', '닿으면 멈춰 빨아들이고, 모인 데서 터진다.'),
      ...pair({ weapons: ['arm_eagle', 'arm_su_owl'], level: 1, keep: 14, hpMul: 6 }, `${N('arm_eagle')} · ${N('arm_su_owl')} Lv1`, '늘 체력이 가장 많은 적: 다친 적을 두고 새 적을 쳐서 잘 안 죽는다.', '끝낼 수 있는 단단한 적 먼저, 없으면 가장 다친 단단한 적 (한 놈을 끝까지).'),
      ...pair({ weapons: ['arm_hole', 'arm_dart', 'arm_g_flare'], level: 3, keep: 16, taps: true }, `${N('arm_hole')} · ${N('arm_dart')} · ${N('arm_g_flare')}`, '수치가 낮다 (갈래 가운데의 절반 근처).', `피해 ×${FLOOR.dmg.arm_hole} · ×${FLOOR.dmg.arm_dart} · ×${FLOOR.dmg.arm_g_flare}.`),
    ],
  },
  {
    id: 'start',
    title: '시작 무기 (판 처음)',
    lead: '실제 엔드리스 판 (봇이 탭 · 카드). 전: 사거리 짧은 시작 무기는 적이 y 110 에서 걸어와 첫 처치 9~10초. 쿨 긴 시작 무기는 웨이브 2 몰아침에 무너지기도.',
    scenes: [
      ...pair({ weapons: ['arm_s_guitar'], level: 1, run: { wave: 1, seed: 3 }, seconds: 30 }, `${N('arm_s_guitar')} 시작`, '첫 무리가 사거리 밖에서 10초 가까이 걸어온다.', '첫 웨이브 무리가 사거리 끝 안까지 들어와 2~3초에 첫 처치.'),
      ...pair({ weapons: ['arm_shotgun'], level: 1, run: { wave: 1, seed: 5 }, seconds: 30 }, `${N('arm_shotgun')} 시작`, '사거리 190: 첫 처치 9초.', '첫 처치 2~3초.'),
      ...pair({ weapons: ['arm_meteor'], level: 1, run: { wave: 1, seed: 8 }, seconds: 45 }, `${N('arm_meteor')} 시작`, '쿨 12초: 웨이브 2 큰 파도에 줄줄이 놓친다 (목숨을 채우지 않으면 이 씨앗은 26초에 끝).', `쿨 ${FLOOR.startCd}초 (운석 수 · 세기 그대로).`),
    ],
  },
  {
    id: 'fuse',
    title: '합성',
    lead: '몸 > 재료, 무기 Lv3. 18초 판 (씨앗 여섯) 배수 = 합친 판 ÷ 따로 둔 판.',
    scenes: [
      ...fusePair('arm_orbgun', 'arm_f_whirlpool', '구슬이 터져도 반응이 없어 소용돌이가 거의 안 나간다 (따로의 ×0.87, 놓침 18 → 29).', '구슬이 터진 둘레 적에서 소용돌이가 인다.'),
      ...fusePair('arm_quake', 'arm_m_flood', '지진 (쿨 20초) 이 칠 때만 홍수가 짧은 돌진으로: 화면 쓸기를 잃어 놓침 7 → 25.', '반응도 물결 (닿은 적 아래에서 화면 폭으로), 지진이 오래 쉬면 홍수가 제 모습으로 한 번.', { seconds: 20 }),
      ...fusePair('arm_pistol', 'arm_flametower', '권총이 맞힌 자리에 제 크기 불바다.', `반경 ×${FLOOR.zoneR} · 지속 ×${FLOOR.zoneT}.`),
      ...fusePair('arm_laser', 'arm_f_lava', '레이저가 맞힌 적 자리에만 용암.', '레이저 줄 위에 선 적 자리를 따라 용암이 깔린다.'),
    ],
  },
];

const page: Page = {
  name: '바닥 올리기',
  title: '바닥 올리기: 약한 기본 무기 · 약한 합성',
  lead: '유저 상시 지시 "기본 무기 쪽이랑 합성 쪽 퀄리티 계속 개선". 혼자 쐈을 때 갈래 가운데보다 크게 약한 무기 · 따로보다 약해지는 합성 짝을 원인별로 (헛도는 조준 · 맞는 폭 · 늦은 첫 발 · 레벨 업이 안 먹음 · 수치). 센 무기 · 센 짝은 그대로. 왼쪽 전, 오른쪽 지금.',
  notes: ['카드를 누르면 처음부터. 시작 무기 카드는 실제 판 (봇이 카드를 고름, 목숨은 늘 가득으로 되돌림).'],
  sections,
};

mount(page);
