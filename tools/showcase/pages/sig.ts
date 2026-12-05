import { ARMS, CATEGORY_LABEL, WEAPONS, type ArmCategory } from '../../../src/data/chaos';
import { SIG_BY, VERB, type SigVerb } from '../../../src/data/fix-sig';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 개선 sig (12-05 유저: "무기가 거의 다 비슷한 느낌, 특히 정령. 색깔이랑 그림만 다르고 공격 자체가 비슷하다. 하나씩만 맛을 살려서").
 * 무기 333 전부 맛 하나 (data/fix-sig.ts). 전 = olds: ['sig'].
 */
const N = (id: string) => ARMS[id]?.name ?? id;
const E = (id: string) => ARMS[id]?.emoji ?? '';
const V = (id: string): SigVerb => SIG_BY[id.slice(4)];

const card = (id: string, extra: Partial<Scene> = {}): Scene => {
  const spec = ARMS[id];
  const v = V(id);
  return {
    title: `${E(id)} ${N(id)}`,
    tag: VERB[v].name,
    desc: VERB[v].line,
    weapons: [id],
    level: 3,
    keep: 12,
    hpMul: 4,
    seconds: 12,
    colors: true,
    taps: spec.cat === 'hand',
    wall: spec.cat === 'wall',
    ...extra,
  };
};

const pair = (id: string): Scene[] => [
  { ...card(id), title: `${E(id)} ${N(id)} · 전`, tag: '전', desc: '맛 없이: 같은 틀 무기와 색 · 그림만 다르다.', olds: ['sig'] },
  { ...card(id), title: `${E(id)} ${N(id)} · 지금` },
];

/** 비슷하던 무리: 같은 틀 · 같은 수치 무리에서 셋씩 */
const SAME: [string, string[]][] = [
  ['정령 (같은 구슬 · 화살)', ['arm_sl_ghost', 'arm_sl_crystal', 'arm_sl_imp']],
  ['총 · 그냥 쏘는 것 13', ['arm_pistol', 'arm_minigun', 'arm_musket']],
  ['돌격 · 밟고 지나가는 것 22', ['arm_knight', 'arm_rhino', 'arm_su_tiger']],
  ['떼 · 쫓아가 무는 것 6', ['arm_sw_mosquito', 'arm_sw_sparrows', 'arm_sw_bats']],
  ['공중 · 비 16', ['arm_a_bomber', 'arm_a_para', 'arm_m_cards']],
  ['음파 · 고리 16', ['arm_bell', 'arm_s_drum', 'arm_s_violin']],
];

const CAT_ORDER: ArmCategory[] = ['hand', 'gun', 'turret', 'summon', 'magic', 'trap', 'air', 'charge', 'sound', 'spinner', 'field', 'ray', 'throw', 'swarm', 'spirit', 'wall'];
const attack = WEAPONS.filter((w) => w.cat !== 'passive');
const count = new Map<SigVerb, number>();
for (const w of attack) count.set(V(w.id), (count.get(V(w.id)) ?? 0) + 1);
const GROUP = { hit: '맞힐 때', kill: '잡을 때', path: '나는 길' } as const;

const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      `공격 무기 ${attack.length}개 전부 맛 하나씩. 한 무기에 여러 개를 박지 않고, 그 무기 이름 · 모양에서 바로 떠오르는 것 하나`,
      `맛 ${Object.keys(VERB).length}가지, 세 무리: 맞힐 때 (그 적에게 남는 것: 표적 · 금 · 피 · 독 · 별 · 폭탄 …) · 잡을 때 (쓰러진 적에서 나오는 것: 시체 폭발 · 해골 · 혼 · 파편 …) · 나는 길 (탄 모양: 물결 · 휘어짐 · 가속 · 갈라짐 · 되돌아옴 …)`,
      '같은 행동 틀 안에서는 맛이 안 겹친다 (총은 44개라 꿰뚫는 것 · 터지는 것 같은 수치 무리 안에서). 예: 밟고 지나가는 돌격 22 = 처형 · 공포 · 흩어 놓기 · 띄우기 · 납작 · 출혈 …',
      '맛마다 적 위에 바로 보이는 표시가 있다: 표적 십자 · 갈라진 금 · 떨어지는 핏방울 · 도는 독 방울 · 머리 위 별 · 붙은 폭탄 · 돌 껍질 · 묶은 줄 · 소용돌이 · 늪 웅덩이 · 납작 눌림 · 통 튐',
      '세기는 그대로: 맛이 더하는 몫만큼 그 무기 피해를 깎았다. 무기 혼자 Lv3 피해 = 맛 끈 판의 가운데 ×1.00 (0.73 ~ 1.38, 334 무기, 씨앗 셋)',
      '정령: 오늘 넣은 "정령마다 제 공격" 위에 맛 하나씩 더 (유령 = 해골 · 수정 = 석화 · 소악마 = 공포 · 천사 = 처형 …)',
    ],
    scenes: [],
  },
  {
    id: 'verbs',
    title: `맛 ${Object.keys(VERB).length}가지`,
    table: [['맛', '무리', '하는 일', '무기 수'], ...(Object.keys(VERB) as SigVerb[]).map((v) => [VERB[v].name, GROUP[VERB[v].on], VERB[v].line, String(count.get(v) ?? 0)])],
    scenes: [],
  },
  ...SAME.map(([title, ids], i): Section => ({
    id: `same${i}`,
    title: `비슷하던 무리 · ${title}: 전 / 지금`,
    lead: i === 0 ? '같은 장면 (Lv3, 적 12 · 체력 ×4) 을 맛 없이 / 맛 하나 넣고.' : undefined,
    compact: true,
    scenes: ids.flatMap(pair),
  })),
  {
    id: 'mix',
    title: '여섯을 같이',
    lead: '무기 여섯이 한 판에서: 누가 친 적인지 적 위 표시로 갈린다.',
    scenes: [
      { ...card('arm_sniper'), title: '저격총 · 독침총 · 유탄 · 테슬라 · 철퇴구 · 늑대 · 전', tag: '전', desc: '같은 판, 맛 없이.', weapons: ['arm_sniper', 'arm_dart', 'arm_glauncher', 'arm_tesla', 'arm_sp_soccer', 'arm_su_wolf'], keep: 18, hpMul: 5, seconds: 16, wide: true, olds: ['sig'] },
      { ...card('arm_sniper'), title: '저격총 · 독침총 · 유탄 · 테슬라 · 철퇴구 · 늑대 · 지금', tag: '맛', desc: '처형 사선 · 독 방울 · 붙은 폭탄 · 별 · 별(철퇴) · 핏방울.', weapons: ['arm_sniper', 'arm_dart', 'arm_glauncher', 'arm_tesla', 'arm_sp_soccer', 'arm_su_wolf'], keep: 18, hpMul: 5, seconds: 16, wide: true },
    ],
  },
  ...CAT_ORDER.map((cat): Section => {
    const ids = attack.filter((w) => w.cat === cat).map((w) => w.id);
    return {
      id: `cat-${cat}`,
      title: `${CATEGORY_LABEL[cat]} ${ids.length}`,
      compact: true,
      scenes: ids.map((id) => card(id)),
    };
  }),
];

const page: Page = {
  name: '무기 맛',
  title: `무기마다 맛 하나 (${attack.length})`,
  lead: '색 · 그림만 다르던 무기에 저만의 공격 맛을 하나씩. 같은 틀끼리 겹치지 않게.',
  sections,
};
mount(page);
