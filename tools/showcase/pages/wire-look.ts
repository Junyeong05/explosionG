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

// 2차 (12-09 유저: "순수하게 만들 필요 없이 다른 게임들 리서치해서 따와 봐, 이 게임만의 것은 살리고")
const R: [WireLook, string, string, string][] = [
  ['arc', '지금: 받침 사이 활 선', '지금', '받침 줄 위로 A → B 활 모양 점선. 누가 누구에게는 보이지만, 언제 · 어디서 열렸는지는 안 보인다.'],
  ['jolt', 'G. 받침 들썩 + 빛 배달', '더 바자', 'A 가 보내는 순간 A 받침이 툭 내려갔다 튀어 오르고, A 고유 색 빛 한 알이 B 받침으로 날아가 B 가 들썩. 그 순간 판 위 열린 자리에 A 색 고리. 늘 깔린 선은 없다.'],
  ['charge', 'H. 충전 눈금', '더 바자', '보내는 무기 받침 아래에 "몇 번마다" 칸 (기관단총 5칸 · 대포 1칸 …). 맞힐 때마다 한 칸씩 차고, 다 차면 하얗게 번쩍하며 B 가 열린다. "곧 터진다" 가 읽힌다.'],
  ['count', 'I. 연쇄 ×N', '발라트로 + 이 게임', '사슬이 돌면 받침이 A → B → C 차례로 통통 튀고, 열린 자리마다 "연쇄 ×2 · ×3 · ×4" 가 깊을수록 크고 뜨겁게 뜬다. 연쇄 폭발 게임의 연쇄 숫자를 이음에 그대로.'],
  ['peek', 'J. 누를 때만 선', '백팩 배틀 · PoE', '평소 판에는 선이 없다. 받침을 누르고 있으면 그 무기 이음만 선 + "보냄 · 받음" 글, 열린 자리도 그 무기 것만. (미리보기는 2.6초마다 받침을 돌아가며 누른다)'],
  ['best', 'K. 섞음: 들썩 + 배달 + 눈금 + 연쇄 숫자', '추천', 'G (들썩 · 빛 배달 · 열린 자리 고리) + H (충전 눈금) + 흐린 활 선 (열릴 때만 밝게) + 2단부터 "연쇄 ×N". 받침 줄에서 원인, 판에서 결과, 깊어지면 숫자.'],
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
const chainLead = `${n('arm_g_carbine')} 이 5발 맞힐 때마다 → 그 자리에서 ${n('arm_cannon')} 포탄 → 터진 자리에서 ${n('arm_s_guitar')} 고리 → 고리가 닿은 적에서 ${n('arm_sp_disc')} 원반. ${n('arm_g_carbine')} 은 ${n('arm_sw_mosquito')} 구름으로도 갈라진다.`;

const sections: Section[] = [
  {
    id: 'research',
    title: '다른 게임들은 어떻게 보여 주나',
    lead: '트리거 · 연결을 화면에 보여 주는 게임들. 실시간 판에서 쓸 만한 것과 정지 화면용을 나눴다 (자세한 출처 docs/design/wire.md).',
    table: [
      ['게임', '보여 주는 법', '따올 것'],
      ['더 바자 (The Bazaar)', '아이템이 발동할 때 툭 내려갔다 튀어 오름 · 다음 발동까지 차는 줄 · 가속은 빛 한 알이 대상 아이템으로 날아감', '받침 들썩 · 빛 배달 · 충전 눈금'],
      ['발라트로 (Balatro)', '조커가 왼쪽부터 하나씩 통통 튀며 발동, 점수가 그때마다 오름', '차례로 통통 · 숫자가 오름'],
      ['노이타 (Noita)', '트리거 주문은 맞은 자리에서 다음 주문이 나옴. UI 없이 "어디서 나왔나" 가 곧 원인', '열린 자리 표시 (이미 그렇게 돎)'],
      ['백팩 배틀', '고칠 때만 아이템 사이 색 선 (파랑 · 금 · 초록), 판 중엔 기록 · 다시 보기', '누를 때만 선 · 판 뒤 기록'],
      ['패스 오브 엑자일', '소켓 사이 작은 선이 이음 (인벤토리에서만)', '이음은 받침 사이 선으로'],
      ['오토 펫 · 하데스 2', '발동 순서 · 출처가 안 보인다는 불만이 많음', '피할 것: 순서가 안 읽힘'],
    ],
    list: [
      '이 게임만의 것: 연쇄 폭발 (터지면 또 터짐 · "연쇄 ×N" 숫자) · 무기마다 다른 그림체 · 고유 색 · 아래 받침 줄',
      '그래서: 원인은 받침 줄 (들썩 · 빛 · 눈금, 그 무기 고유 색), 결과는 판 위 열린 자리 (Noita 식), 사슬이 깊어지면 연쇄 숫자',
      '판이 실시간이라 발라트로처럼 하나씩 멈춰 보여 주기 · 글 띄우기는 뺐다 (붐빔)',
    ],
    scenes: [],
  },
  {
    id: 'r-one',
    title: '2차 시안 (리서치): 사슬 판',
    lead: chainLead,
    scenes: R.map(([wireLook, title, tag, desc]) => ({ ...base1, wireLook, title, tag, desc })),
  },
  {
    id: 'r-two',
    title: '2차 시안: 난전 판 (무기 아홉 · 이음 다섯)',
    lead: `실제 판처럼 붐빌 때도 읽히는지. ${W2.map(([a, b]) => `${n(a)} → ${n(b)}`).join(' · ')}`,
    scenes: R.filter(([k]) => ['arc', 'jolt', 'count', 'best'].includes(k)).map(([wireLook, title, tag, desc]) => ({ ...base2, wireLook, title, tag, desc })),
  },
  {
    id: 'one',
    title: '1차 시안 (보관): 사슬 판',
    lead: '처음 뽑은 여섯. 보여 줄 것 ① 누가 누구에게 ② 어디서 열렸나 ③ 사슬이 어떻게 퍼지나.',
    table: [
      ['시안', '① 누가 → 누구', '② 어디서', '③ 퍼짐'],
      ['A 자리', '색으로만', '고리 + B 그림', '—'],
      ['B 날아감', 'B 받침 → 자리', '고리', '—'],
      ['C 사슬 번개', '번개 색', '점', '번개'],
      ['D 꼬리표', 'A ▸ B 그림', '꼬리표', '—'],
      ['E 회로', '아래 회로 + 신호 점', '—', '—'],
      ['F 섞음', '아래 회로', '고리 + B 그림', '2단부터 번개'],
    ],
    scenes: V.filter(([k]) => k !== 'arc').map(([wireLook, title, tag, desc]) => ({ ...base1, wireLook, title, tag, desc })),
  },
];

const page: Page = {
  name: '이음 시안',
  title: '배선 이음 보이는 법 · 리서치 2차',
  lead: '잇기는 괜찮은데 "어떻게 이어지는지" 가 잘 안 보인다. 다른 게임들이 트리거를 보여 주는 법을 따와, 연쇄 폭발 게임에 맞게 다시 뽑았습니다.',
  sections,
};
mount(page);
