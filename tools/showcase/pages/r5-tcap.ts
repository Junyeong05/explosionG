import { ARMS } from '../../../src/data/chaos';
import { TCAP, tcapMul } from '../../../src/data/fix-tcap';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 개선 tcap (12-03 5라운드): 한 방에 맞는 적 수 상한. 같은 장면을 전 (olds: ['tcap']) / 지금 나란히.
 * 숫자는 tools/meeting/targets.ts (봇 엔드리스 48판 같은 씨앗 · 무기 334 혼자 Lv5 단단한 적 체력 600 뭉친 30 마리).
 */
const N = (id: string) => ARMS[id]?.name ?? id;
const pct = (k: number) => `${Math.round(tcapMul(k, TCAP.full) * 100)}%`;

const pair = (base: Omit<Scene, 'title' | 'desc'>, title: string, descOld: string, descNow: string): Scene[] => [
  { ...base, title: `${title} · 전`, tag: '전', desc: descOld, olds: ['tcap'], colors: true },
  { ...base, title: `${title} · 지금`, tag: '상한', desc: descNow, colors: true },
];

const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      `한 번의 공격 (폭발 하나 · 장판 한 틱 · 무기가 한 번 쏜 것 · 물체 하나가 친 것 · 탭 한 번) 에서 가까운 ${TCAP.full} 마리까지는 그대로 다 맞는다`,
      `그 너머 k 번째 적은 (${TCAP.full}/k)² 배: 9번째 ${pct(9)} · 12번째 ${pct(12)} · 16번째 ${pct(16)} · 그 뒤로 바닥 ${Math.round(TCAP.floor * 100)}%. 피해가 0 은 아니라 넓게 터지는 그림 · 얼림 · 불 · 밀어내기는 모두에게 그대로`,
      '지나가며 한 마리에 한 번씩 치는 것 (돌격 · 쓸기 · 기관차 · 꿰뚫는 탄 · 퍼지는 고리) 은 지나가는 동안을 공격 한 번으로 센다',
      '총 · 광선 · 정령 · 투척 · 소환수처럼 원래 한 방에 한두 마리 치는 무기는 걸리지 않는다 (범위가 작으면 제한 없음)',
      `드문 큰 한 방 (쿨 ${TCAP.bigCd}초 넘는 핵 · 초신성 · 블랙홀 · 웜홀 · 토네이도 · 드래곤 · 위성 추락 · 기관차 …) 은 ${TCAP.bigFull} 마리까지 그대로: 쓸어 버리는 맛이 그 무기의 값`,
      `음파는 ${TCAP.byCat.sound} 마리까지: 퍼지는 고리가 갈래 자체인데 이미 약한 갈래라`,
    ],
    scenes: [],
  },
  {
    id: 'nums',
    title: '숫자',
    lead: '전 = 꼬리표 tcap. 봇 엔드리스 48판 (같은 씨앗) · 무기 334 혼자 Lv5 (뭉친 적 30 마리 유지, 체력 600 = 후반처럼 단단해서 넘친 피해에 막히지 않게, 씨앗 셋 · 18초).',
    table: [
      ['', '전', '지금'],
      ['봇 판: 피해 중 한 방에 9 마리+ 맞힌 공격의 몫', '52% (웨이브 10까지 30%)', '48% (25%)'],
      ['봇 판: 웨이브 평균 · 같은 씨앗 차', '24.0', '21.9 · −2.1 ± 1.9'],
      ['혼자 Lv5: 무기 피해 p90 / p10', '×4.81', '×4.42'],
      ['갈래 가운데 바뀜: 장판 · 포격 · 회전체', '—', '×0.72 · ×0.73 · ×0.65'],
      ['갈래 가운데 바뀜: 돌격 · 함정 · 음파 · 떼', '—', '×0.88 · ×0.88 · ×0.88 · ×0.91'],
      ['갈래 가운데 바뀜: 총 · 광선 · 정령 · 투척 · 소환수 · 주문', '—', '×1.00 (그대로)'],
      ['가장 많이 준 무기: 타르 · 빙벽탑 · 요새포 · 화염륜 · 박격포', '—', '×0.59 · ×0.59 · ×0.60 · ×0.60 · ×0.62'],
    ],
    scenes: [],
  },
  {
    id: 'pile',
    title: '큰 무리에 광역 한 방',
    lead: '뭉친 적 40 마리, 단단하게 (체력 ×30). 피해 숫자가 가운데는 그대로, 바깥으로 갈수록 작아진다.',
    scenes: [
      ...pair({ weapons: ['arm_mortar', 'arm_t_fortress'], level: 3, keep: 40, hpMul: 30, seconds: 20 }, `${N('arm_mortar')} · ${N('arm_t_fortress')}`, '포탄 하나가 반경 안 모두에게 같은 피해.', `가까운 ${TCAP.full} 마리는 같게, 그 너머는 줄어든다.`),
      ...pair({ weapons: ['arm_f_tar', 'arm_t_icewall'], level: 3, keep: 40, hpMul: 30, seconds: 20 }, `${N('arm_f_tar')} · ${N('arm_t_icewall')}`, '장판 한 틱마다 위에 선 모두에게.', '느려짐 · 얼림은 모두에게 그대로, 피해는 가까운 쪽부터.'),
      ...pair({ weapons: ['arm_sp_firewheel', 'arm_sp_saturn'], level: 3, keep: 40, hpMul: 30, seconds: 20 }, `${N('arm_sp_firewheel')} · ${N('arm_sp_saturn')}`, '도는 날이 지나가며 모두를 같은 세기로.', '한 바퀴에 닿는 적이 많으면 뒤쪽은 덜.'),
    ],
  },
  {
    id: 'keep',
    title: '그대로인 것',
    lead: '한 방에 한두 마리 치는 무기 · 드문 큰 한 방.',
    scenes: [
      ...pair({ weapons: ['arm_pistol', 'arm_railgun'], level: 3, keep: 40, hpMul: 30, seconds: 20 }, `${N('arm_pistol')} · ${N('arm_railgun')}`, '한 발에 한두 마리.', '그대로 (상한에 닿을 일이 없다).'),
      ...pair({ weapons: ['arm_nuke'], level: 3, keep: 40, hpMul: 6, seconds: 30 }, N('arm_nuke'), '화면을 쓸어 버린다.', `${TCAP.bigFull} 마리까지 그대로: 드물게 오는 큰 한 방.`),
    ],
  },
  {
    id: 'run',
    title: '실제 판 (웨이브 18)',
    lead: '엔드리스 판을 봇이 돌린다 (앞 웨이브는 건너뜀). 광역 무기 여럿 + 총.',
    scenes: [
      ...pair(
        { weapons: ['arm_mortar', 'arm_f_tar', 'arm_sp_firewheel', 'arm_sw_locusts', 'arm_pistol', 'arm_railgun'], level: 4, run: { wave: 18, seed: 4 }, seconds: 30, wide: true },
        '웨이브 18 · 광역 넷 + 총 둘',
        '큰 무리가 광역 한 방에 녹는다.',
        '큰 무리는 바깥부터 남는다. 총 · 레일건 몫이 커진다.',
      ),
    ],
  },
];

const page: Page = {
  name: '타겟 상한',
  title: '한 방에 맞는 적 수 상한',
  lead: '12-03 유저 "무기들이 타겟 유닛 수 제한이 없어서 오버밸런스급. 너무 빡빡하게는 말고 시원시원한 맛은 있게. 제한이 없으려면 범위가 작거나 그만큼 밸류가 확 와닿아야". 왼쪽 전, 오른쪽 지금.',
  notes: ['카드를 누르면 처음부터. 실제 판 카드는 봇이 카드를 고르고 목숨은 늘 가득으로 되돌림.'],
  sections,
};

mount(page);
