import { ARMS } from '../../../src/data/chaos';
import { fuseName, reactName } from '../../../src/data/combineV4';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 무기 다듬기 1차 (11-28 유저):
 * - "다연발 미사일이 일자로 쭉 쏘는 게 짜친다 → -30~30도 랜덤 · 발사 시간 차 · 뻗어 나가다 사거리 안 가장 가까운 적 찾아 날아가 터지게"
 * - "합성되면 확실하게 체감돼야 하는데 약하다. 다연장 로켓 + 호랑이 합쳤는데 뭐가 달라졌는지 모르겠다"
 * 왼쪽 전(RunConfig.fxOld) · 오른쪽 지금. 둘 다 무기 고유 색 켬.
 */
const N = (id: string) => ARMS[id]?.name ?? id;

function pair(base: Omit<Scene, 'title' | 'desc' | 'old'>, title: string, before: string, after: string): Scene[] {
  return [
    { ...base, colors: true, old: true, title: `${title} · 전`, tag: '전', desc: before },
    { ...base, colors: true, title: `${title} · 지금`, tag: '지금', desc: after },
  ];
}
function fusePair(A: string, B: string, extra = ''): Scene[] {
  const name = fuseName(A, B);
  return pair(
    { weapons: [A, B], fuse: [[A, B]], fuse4: true, v5: true, seconds: 24 },
    name,
    `${N(A)} + ${N(B)}. ${N(A)}가 남기는 상태와 ${N(B)}가 노리는 상태가 달라 "${reactName(B)}" 이 거의 안 뜬다. 탄도 합치기 전과 똑같다.${extra}`,
    `합친 몸이 맞힌 적에 ${N(B)}가 노리는 상태를 1.2초마다 잠깐 남겨 "${reactName(B)}" 이 뜬다. 탄과 자리에 ${N(B)} 가 탄다.`,
  );
}

const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      '미사일 (다연장 로켓 · 미사일 포대 · 로켓 런처 · 핵미사일 포대 · 미사일 손 둘): 부채꼴 ±30° 아무 방향으로, 발사 시간도 조금씩 다르게. 느리게 나가 가속하며 0.16~0.3초 뻗고, 그 뒤 가장 가까운 적을 잡아 점점 세게 꺾어 들어가 터진다. 잡은 적이 죽으면 다시 찾는다',
      '총 연사 (돌격소총 · 3점사 …): 한 줄로 겹치지 않게 한 발마다 각도 ±2.5° · 빠르기 ±6%',
      '포격 · 투척 여러 발 (대공포 · 산탄포 · 쌍 수류탄 …): 한꺼번에 말고 0.09초쯤씩 늦게, 포물선 높이도 조금씩 다르게',
      '합성 체감: 합친 몸이 맞힌 적에 안에 든 무기가 노리는 상태(묶임 · 표식 · 약점)를 짝마다 1.2초에 한 번 잠깐 남긴다 → 어떤 짝이든 반응이 뜬다. 모든 무기 327 로 다시 재니 반응이 화면에 뜨는 짝 55% → 100%',
      '합친 몸이 낸 탄 · 소환수에 안에 든 무기가 작게 타고, 무기 자리 위에도 안에 든 무기가 뜬다 (합치면 모습이 바뀐다)',
    ],
    table: [
      ['모든 무기 327 (안에 든 무기로, 따로 대비)', '전', '지금'],
      ['반응이 화면에 뜨는 짝', '55%', '100%'],
      ['세기 (가운데)', '×2.73', '×3.62'],
      ['따로보다 약한 짝', '9%', '6%'],
      ['깊은 구조 (2+1 · 사슬 · 1+2 · 2+2 · 3+1)', '×6.48 · 반응 88%', '×7.02 · 반응 98%'],
    ],
    scenes: [],
  },
  {
    id: 'missile',
    title: '미사일',
    lead: '전: 같은 각도로 한 줄. 지금: 부채꼴로 흩어져 뻗다가 가장 가까운 적에게 꺾어 들어간다.',
    scenes: [
      ...pair({ weapons: ['arm_mlrs'] }, N('arm_mlrs'), '여섯 발이 같은 각도 · 같은 간격으로 한 줄.', '여섯 발이 ±30° 로 흩어져 가속하며 뻗고, 각자 가장 가까운 적을 잡아 들어간다.'),
      ...pair({ weapons: ['fus_nukepod'] }, N('fus_nukepod'), '여덟 발이 한 줄.', '여덟 발이 부채꼴로 퍼졌다 모여든다.'),
      ...pair({ weapons: ['arm_missilepod'] }, N('arm_missilepod'), '네 발이 한 줄.', '네 발이 흩어져 각자 표적으로.'),
      ...pair({ weapons: ['arm_h_fireworks'], taps: true }, N('arm_h_fireworks'), '누르면 다섯 발이 정해진 각도로.', '누르면 다섯 발이 조금씩 늦게 부채꼴로 솟아 누른 자리 가까운 적에게.'),
    ],
  },
  {
    id: 'volley',
    title: '총 연사 · 포격 · 투척 여러 발',
    scenes: [
      ...pair({ weapons: ['arm_rifle'] }, N('arm_rifle'), '세 발이 완전히 겹친 한 줄.', '세 발이 조금씩 벌어지고 빠르기도 달라 연사처럼.'),
      ...pair({ weapons: ['arm_t_cluster'] }, N('arm_t_cluster'), '세 발이 동시에 같은 높이로.', '세 발이 조금씩 늦게 · 높이도 다르게.'),
      ...pair({ weapons: ['arm_th_volley'] }, N('arm_th_volley'), '두 발이 동시에.', '두 발이 시간차로.'),
    ],
  },
  {
    id: 'fuse',
    title: '합성 체감',
    lead: '반응이 잘 안 뜨던 짝들. 전: 숫자만 조금 세지고 모습은 그대로. 지금: 반응 이름이 뜨고, 탄 · 자리에 안에 든 무기가 탄다.',
    scenes: [
      ...fusePair('arm_mlrs', 'arm_su_tiger', ' (유저 예: 다연장 로켓 + 호랑이)'),
      ...fusePair('arm_smg', 'arm_sheep'),
      ...fusePair('arm_cannon', 'arm_laser'),
      ...fusePair('arm_sp_disc', 'arm_eagle'),
      ...fusePair('arm_tr_mines', 'arm_sl_ghost'),
    ],
  },
];

const page: Page = {
  name: '무기 다듬기',
  title: '무기 다듬기 1차: 미사일 · 연사 · 여러 발 · 합성 체감',
  lead: '왼쪽 전, 오른쪽 지금. 같은 씨앗 · 같은 적이고 바뀐 규칙만 다르다. 나머지 발사 모양(돌격 · 소환수 · 장판 …)은 점검 중이라 다음 차례.',
  notes: ['어색한 카드는 제목으로 알려 주면 그 모양 규칙을 고친다 (모든 무기에 같이).'],
  sections,
};

mount(page);
