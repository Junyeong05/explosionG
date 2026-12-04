import { ARMS, ATTACK_CATEGORIES, CATEGORY_LABEL } from '../../../src/data/chaos';
import { CAT4, fuseCard, fuseId, fuseName } from '../../../src/data/combineV4';
import { MOMENT, VERB, fuseCardText, howLine, kidLine, kidPairs, kidText } from '../../../src/data/fix-explain';
import type { AttackCat } from '../../../src/data/links';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 개선 explain (12-01 유저: "무기들 클릭하면 설명이 떴으면 좋겠다. 당장 합성 하나 한 것만 봐도 뭔 메커니즘으로 공격하는지
 * 도무지 이해가 안 된다" → "피해 몫 띠 같은 건 굳이? 복잡해서 그냥 말 것 같다"). 무기를 누른 채로 (Scene.select) 전 · 지금.
 */
const N = (id: string) => ARMS[id]?.name ?? id;

/** 합친 순서 → 몸 (뿌리) 과 안에 든 무기 */
function tree(fuse: [string, string][]): { root: string; kids: Map<string, string[]> } {
  const kids = new Map<string, string[]>();
  const parent = new Map<string, string>();
  for (const [a, b] of fuse) {
    kids.set(a, [...(kids.get(a) ?? []), b]);
    parent.set(b, a);
  }
  let root = fuse[0]?.[0] ?? '';
  while (parent.has(root)) root = parent.get(root)!;
  return { root, kids };
}

/** 카드에 뜨는 글 그대로 (장면 설명에 같이 적는다) */
function cardText(weapons: string[], fuse: [string, string][]): { title: string; lines: string[] } {
  if (!fuse.length) return { title: `${ARMS[weapons[0]].emoji} ${N(weapons[0])}`, lines: [howLine(weapons[0])] };
  const { root, kids } = tree(fuse);
  const pairs = kidPairs(root, (k) => kids.get(k));
  return {
    title: `${ARMS[root].emoji} ${fuseName(root, kids.get(root)![0])}`,
    lines: [howLine(root), ...pairs.slice(0, 3).map(([a, b]) => kidText(kidLine(a, b)!))],
  };
}

const pair = (weapons: string[], fuse: [string, string][], tag: string, why: string): Scene[] => {
  const { root } = fuse.length ? tree(fuse) : { root: weapons[0] };
  const t = cardText(weapons, fuse);
  const base: Omit<Scene, 'title' | 'desc'> = { weapons, fuse, fuse4: true, v5: true, colors: true, select: root, level: 3, seconds: 14 };
  return [
    { ...base, title: `${t.title} · 전`, tag: '숫자 정보창', olds: ['explain'], desc: `예전: 사거리 · 쿨다운 · 다음 레벨${fuse.length ? ' · 안에 든 무기 · 반응 이름' : ''}. ${why}` },
    { ...base, title: `${t.title} · 지금`, tag, desc: why, extra: t.lines },
  ];
};

const CATS = ATTACK_CATEGORIES as readonly AttackCat[];
const ex = (a: string, b: string) => kidText(kidLine(a, b)!);

/** 레벨 업 합성 카드: 전 글 · 지금 글 */
const fuseCompare = (a: string, b: string): string[] => {
  const old = fuseCard(fuseId(a, b))!;
  const now = fuseCardText(fuseId(a, b))!;
  return [`${old.name} — 전: ${old.desc}`, `${old.name} — 지금: ${now.how} / ${now.desc}`];
};

export const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      '판에서 무기 자리를 누르면 그 자리 위에 작은 카드: 이모지 · 이름 · Lv, 그리고 어떻게 싸우나 한 줄. 숫자 · 표 · 막대는 없다',
      '합친 무기면 안에 든 무기마다 한 줄 (최대 셋, 넘으면 +N): "몸의 순간 → 안에 든 무기가 하는 일". 몸 갈래 16개마다 순간 하나, 재료 갈래 16개마다 동사 하나라 모든 짝 · 겹친 합성에 같은 틀 (무기마다 짠 글 없음)',
      `줄 끝에 그 무기의 극적 반응 이름 (노리던 상태의 적을 만나면 터지는 것, 게임 안 반응 글자와 같은 말 · 같은 색). 줄이 넘치면 반응 이름부터 뺀다. 예: ${ex('arm_su_wolf', 'arm_tr_ice')}`,
      '혼자 무기의 한 줄 = 행동 틀(kind) 한 마디 + 무기 설명 (설명이 이미 그 말을 하면 설명만, 길면 설명만)',
      '고른 동안 3초, 같은 무기를 또 누르거나 다른 곳을 누르면 닫힌다 (다른 곳 탭은 그대로 공격). 판은 안 멈춘다. 그 무기가 낸 것만 밝게 · 사거리 원은 그대로',
      '단단한 어두운 바탕 + 무기 고유 색 테두리 + 무기 자리 쪽 꼭지. 글씨 10~11 (폰 390px 에서 11~12px), 넘치면 9 로 줄인다',
      '레벨 업 합성 카드도 같은 첫 줄 (아래 "레벨 업 합성 카드")',
    ],
    scenes: [],
  },
  {
    id: 'solo',
    title: '혼자',
    lead: '총 · 소환수 · 장판. 왼쪽 전 (숫자 정보창), 오른쪽 지금.',
    scenes: [
      ...pair(['arm_pistol'], [], '총', '사거리 원 안의 적을 쏜다.'),
      ...pair(['arm_dog'], [], '소환수', '화면 어디든 달려간다 (사거리 없음, 화면 테두리).'),
      ...pair(['arm_f_electric'], [], '장판', '설명이 "지지직" 뿐이라 틀 한 마디가 앞에 붙는다.'),
    ],
  },
  {
    id: 'one',
    title: '1+1',
    lead: '몸 하나 + 안에 든 무기 하나.',
    scenes: [
      ...pair(['arm_tr_mines', 'arm_smg'], [['arm_tr_mines', 'arm_smg']], '함정 + 총', '덫이 밟힐 때마다 기관단총이 그 적을 쏜다.'),
      ...pair(['arm_mlrs', 'arm_su_tiger'], [['arm_mlrs', 'arm_su_tiger']], '총 + 돌격', '11-28 "다연장 로켓 + 호랑이 합쳤는데 뭐가 달라졌는지 모르겠다" 그 짝.'),
      ...pair(['arm_su_wolf', 'arm_tr_ice'], [['arm_su_wolf', 'arm_tr_ice']], '소환수 + 함정 · 반응', '늑대가 묶은 적 발밑에 얼음 함정 (노리는 상태가 맞물림).'),
    ],
  },
  {
    id: 'deep',
    title: '2+1 · 2+2',
    lead: '안에 든 무기마다 한 줄. 겹친 합성은 그 무기를 품은 무기의 이모지 · 순간으로 시작한다.',
    scenes: [
      ...pair(['arm_saw', 'arm_teslagun', 'arm_sw_ants'], [['arm_saw', 'arm_teslagun'], ['arm_saw', 'arm_sw_ants']], '2+1 몸에 더함', '회전톱 몸에 번개총 · 개미 떼.'),
      ...pair(['arm_mortar', 'arm_crossbow', 'arm_su_wolf', 'arm_sw_beetles'], [['arm_mortar', 'arm_crossbow'], ['arm_su_wolf', 'arm_sw_beetles'], ['arm_mortar', 'arm_su_wolf']], '2+2', '박격포 [석궁] 에 늑대 무리 [불딱정벌레] 를 통째로.'),
      // 글이 가장 긴 갈래 · 이름 + 화면 끝 자리 (무기 아홉째 자리 = 오른쪽 끝) + 안에 든 무기 넷 (+1)
      ...pair(
        ['arm_pistol', 'arm_dog', 'arm_cannon', 'arm_bell', 'arm_saw', 'arm_sw_ants', 'arm_drone', 'arm_th_curling', 'arm_f_lava', 'arm_jackpot', 'arm_elephant', 'arm_r_cutter', 'arm_s_howl'],
        [['arm_f_lava', 'arm_jackpot'], ['arm_f_lava', 'arm_elephant'], ['arm_elephant', 'arm_r_cutter'], ['arm_f_lava', 'arm_s_howl']],
        '긴 글 · 화면 끝',
        '긴 이름 · 긴 순간 · 오른쪽 끝 자리 · 안에 든 무기 넷. 줄이 넘치면 반응 이름부터 빼고, 글씨를 줄인다. 넷째부터는 +N.',
      ),
    ],
  },
  {
    id: 'table',
    title: '문장 틀 (갈래 16)',
    lead: '안에 든 무기 한 줄 = "몸 이모지 · 몸 갈래의 순간 → 안에 든 무기 · 그 갈래의 동사". 16 × 15 짝 모두 이 표 하나에서 나온다 (시험 tests/explain.test.ts).',
    table: [
      ['갈래', '몸일 때 (순간)', '안에 들면 (하는 일)', '반응 이름'],
      ...CATS.map((c) => [CATEGORY_LABEL[c], MOMENT[c], VERB[c], CAT4[c].drama]),
    ],
    scenes: [],
  },
  {
    id: 'fusecard',
    title: '레벨 업 합성 카드',
    lead: '카드 글 첫 줄을 같은 틀로 (판에서 누를 때와 같은 말). 나머지는 반응 · 성질 · 공명 한 줄씩 줄였다.',
    list: [...fuseCompare('arm_tr_mines', 'arm_smg'), ...fuseCompare('arm_mlrs', 'arm_su_tiger')],
    scenes: [],
  },
];

const page: Page = {
  name: '무기 설명 한 줄',
  title: '무기를 누르면 설명 한 줄',
  lead: '왼쪽 전, 오른쪽 지금. 장면마다 그 무기를 누른 채로 돈다 (실제 게임에서는 3초). 같은 장면 · 같은 난수.',
  notes: ['카드 밑 작은 줄은 지금 카드에 뜨는 글 그대로.'],
  sections,
};

// 묶음 페이지(r1.ts)에서 불러올 땐 따로 띄우지 않는다
if (!(globalThis as { __combo?: boolean }).__combo) mount(page);
