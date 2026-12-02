import { ARMS, type ArmCategory, type WeaponKind, type WeaponSpec } from './chaos';
import { CAT4, ST_COLOR, josa, parseFuse, traitOf, TRAIT_WORD, TRAIT_TEXT } from './combineV4';
import type { AttackCat } from './links';

/**
 * 개선 explain (12-01 유저: "무기들 클릭하면 설명이 떴으면 좋겠다. 당장 합성 하나 한 것만 봐도 뭔 메커니즘으로 공격하는지
 * 도무지 이해가 안 된다, 그냥 보는 것만으로는." → "피해 몫 띠 같은 건 굳이? 복잡해서 그냥 말 것 같다").
 * 무기 자리를 누르면 그 자리 위에 작은 카드: 이름 · Lv · 어떻게 싸우나 한 줄, 합친 무기면 안에 든 무기마다 한 줄.
 * 숫자 · 표 · 막대는 넣지 않는다 (한눈에 끝나게). 문장은 무기 id 로 짜지 않고 틀에서 나온다:
 *   - 혼자: 행동 틀(kind) 마다 한 마디 + 무기 설명 (설명이 이미 그 말을 하면 설명만)
 *   - 안에 든 무기: 몸 갈래의 순간 (16) → 재료 갈래의 동사 (16). 모든 짝 · 겹친 합성에 같은 틀
 * 그리기는 render/chaosDraw.ts 끝 "개선 explain" 블록, 고치기 전 모습은 RunConfig.olds 'explain' (예전 정보창).
 * 무기 16 × 15 갈래 짝 · 무기 짝 10만여 줄 모두 글씨 10 에서 한 줄에 든다 (Chromium 측정 최대 331 / 338px). 넘치면 반응 이름부터 뺀다.
 * 손공격은 무기 자리가 없어 누를 수 없다 (손이 몸인 합성도)
 */

/** 카드 모양 (논리 px: 판 너비 360) */
export const EXPLAIN = {
  /** 글씨: 이름 줄 · 나머지 줄 (어떻게 싸우나 · 안에 든 무기) */
  head: 11,
  font: 10,
  /** 글이 넘칠 때 줄여 볼 가장 작은 글씨 */
  minFont: 9,
  lineH: 14,
  pad: 7,
  /** 카드 아래 끝 ~ 무기 자리 */
  gap: 20,
  /** 화면 가장자리 여백 */
  edge: 4,
  /** 안에 든 무기 줄 최대 (넘치면 "+N") */
  kidsMax: 3,
  /** 테두리 굵기 */
  border: 1.5,
} as const;

/** 몸(A) 갈래의 순간: 안에 든 무기는 몸이 이렇게 작용할 때마다 나간다 (fusion.ts act4 를 부르는 자리) */
export const MOMENT: Record<AttackCat, string> = {
  hand: '탭할 때',
  gun: '맞힐 때',
  turret: '터질 때',
  summon: '달려들 때',
  magic: '주문 걸릴 때',
  trap: '밟힐 때',
  air: '떨어질 때',
  charge: '들이받을 때',
  sound: '울릴 때',
  spinner: '벨 때',
  field: '장판 위 적마다',
  ray: '지질 때',
  throw: '튕겨 맞힐 때',
  swarm: '덮을 때',
  spirit: '맞힐 때',
  wall: '벽 앞을 칠 때',
};

/** 재료(B) 갈래의 동사: 몸의 순간에 안에 든 무기가 하는 일 (fusion.ts fire4 의 갈래별 동작) */
export const VERB: Record<AttackCat, string> = {
  hand: '모아 뒀다 탭에 터진다',
  gun: '그 적을 쏜다',
  turret: '포탄을 떨군다',
  summon: '달려가 문다',
  magic: '주문을 건다',
  trap: '덫을 놓는다',
  air: '위에서 내리꽂힌다',
  charge: '그 줄을 꿰뚫는다',
  sound: '울려 밀친다',
  spinner: '둘레를 돈다',
  field: '장판을 깐다',
  ray: '광선을 잇는다',
  throw: '튕겨 다닌다',
  swarm: '덮어 약하게 한다',
  // 개선 fusevis: 혼불이 떠서 쏘지 않고 닿은 적에서 혼탄이 터진다
  spirit: '혼탄을 쏜다',
  wall: '되받아친다',
};

/**
 * 행동 틀(kind) 마다 한 마디 (어디서 · 무엇으로). skip 의 말이 무기 설명에 이미 있으면 설명만 쓴다.
 * 갈래가 여럿인 틀은 `kind:갈래` 가 먼저. 없으면 (손 · 주문 · 방벽처럼 설명이 이미 다 말하는 것) 설명만
 */
const FRAME: Partial<Record<WeaponKind | `${WeaponKind}:${ArmCategory}`, { text: string; skip: string[] }>> = {
  gun: { text: '사거리 안 적을 쏜다', skip: ['쏜다', '쏟아', '갈긴', '저격', '꿰뚫', '뚫는', '박는'] },
  beam: { text: '광선을 쏜다', skip: ['빛', '광선', '레이저'] },
  zap: { text: '번개를 쏜다', skip: ['번개'] },
  lob: { text: '포탄을 날린다', skip: ['포탄', '날린다'] },
  column: { text: '빛기둥을 내린다', skip: ['기둥'] },
  columns: { text: '빛기둥을 내린다', skip: ['기둥'] },
  strikes: { text: '벼락을 내린다', skip: ['벼락'] },
  storm: { text: '벼락을 내린다', skip: ['벼락'] },
  frostArea: { text: '몰린 곳을 멈춰 세운다', skip: ['얼', '붙잡'] },
  zoneAt: { text: '몰린 곳에 장판을 깐다', skip: ['몰린 곳', '장판', '불바다', '구름'] },
  pullAt: { text: '빨아들였다가 터뜨린다', skip: ['빨아', '빨려', '모았'] },
  bubble: { text: '거품에 가둔다', skip: ['가둬', '가뒀'] },
  pulse: { text: '자리에서 둘레로 울린다', skip: ['울려', '울릴', '울리'] },
  quake: { text: '화면 전체를 흔든다', skip: ['흔들'] },
  saw: { text: '날이 튕겨 다닌다', skip: ['튕', '날아', '굴러', '돌며', '돈다'] },
  walker: { text: '적에게 달려가 친다', skip: ['나가', '몰려가', '가서', '돌진', '흩어져', '뛰쳐'] },
  stamp: { text: '달려 지나가며 들이받는다', skip: ['가로지', '들이받', '돌격', '달린', '밀고', '꿰뚫', '밀어', '짓밟', '깔아'] },
  sweep: { text: '화면을 쓸어 올린다', skip: ['쓸어', '굴러', '밀어', '깔아', '스트라이크'] },
  'event:charge': { text: '화면을 가로지른다', skip: ['밀어', '빨아', '날아', '토네이도'] },
  'event:air': { text: '하늘에서 쏟아진다', skip: ['쏟아', '떨어', '폭탄', '줄줄'] },
  'event:throw': { text: '던지면 갈라진다', skip: ['분열', '갈라'] },
  'event:magic': { text: '가끔 큰 한 방', skip: ['터뜨', '폭파', '잭팟'] },
  rain: { text: '하늘에서 쏟아진다', skip: ['쏟아', '떨어', '뿌린', '솟구', '흩날', '내리꽂', '떠내려', '비가', '폭탄'] },
  drop: { text: '하늘에서 떨어뜨린다', skip: ['내리꽂', '떨어', '하늘'] },
  nuke: { text: '사거리 안을 전부 친다', skip: ['전부'] },
  freezeAll: { text: '사거리 안을 얼린다', skip: ['얼린'] },
  trap: { text: '길목에 깔아 둔다', skip: ['밟', '깔아', '덫'] },
  toss: { text: '적 사이를 튕겨 다닌다', skip: ['튕'] },
  swarm: { text: '떼가 몰려가 덮는다', skip: ['몰려', '쫓', '날아', '덮', '기어', '휘감'] },
  drone: { text: '떠다니며 쏜다', skip: ['떠', '쏜다'] },
};

/** 무기 설명 다듬기: 괄호 · "레벨: …" 꼬리를 떼고, 길면 쌍점 앞까지 */
function trimDesc(d: string): string {
  let s = d.replace(/\s*\([^)]*\)/g, '').replace(/\.?\s*레벨:.*$/, '').trim();
  if (s.length > 20 && s.includes(': ')) s = s.slice(0, s.indexOf(': '));
  return s.replace(/[.\s]+$/, '');
}

/** 틀 한 마디 + 설명이 이 글자 수를 넘으면 설명만 (한 줄에 들어가게) */
const HOW_MAX = 30;

/** 혼자 있을 때 어떻게 싸우나 (한 줄) */
export function howLine(id: string): string {
  const w = ARMS[id];
  if (!w) return '';
  const d = trimDesc(w.desc);
  const f = FRAME[`${w.kind}:${w.cat}` as const] ?? FRAME[w.kind];
  if (!f || f.skip.some((k) => d.includes(k))) return d;
  const s = `${f.text} · ${d}`;
  return s.length > HOW_MAX ? d : s;
}

/** 안에 든 무기 한 줄의 조각 (그리기가 조각마다 색을 다르게 칠한다) */
export interface KidLine {
  /** 몸(그 무기를 품은 무기) 이모지 · 그 순간 */
  from: string;
  moment: string;
  /** 안에 든 무기 이모지 · 이름 (조사 포함) · 하는 일 */
  emoji: string;
  name: string;
  verb: string;
  /** 안에 든 무기가 노리던 상태의 적을 만나면 터지는 극적 반응 이름 (짧게, 게임 안 반응 글자의 앞말). 줄이 넘치면 그리기가 뺀다 */
  react: string;
  /** 반응 이름 색 (게임 안 반응 글자와 같은 색) */
  reactColor: string;
}

/** 몸 a 안에 든 b 한 줄 (같은 갈래 짝이면 늘 같은 틀) */
export function kidLine(a: string, b: string): KidLine | null {
  const A = ARMS[a];
  const B = ARMS[b];
  if (!A || !B || A.cat === 'passive' || B.cat === 'passive') return null;
  const ca = A.cat as AttackCat;
  const cb = B.cat as AttackCat;
  const P = CAT4[cb];
  return {
    from: A.emoji,
    moment: MOMENT[ca],
    emoji: B.emoji,
    name: josa(B.name, '이', '가'),
    verb: VERB[cb],
    react: P.drama,
    reactColor: ST_COLOR[P.seeks],
  };
}

/** 한 줄 글로 (시험 · 레벨 업 카드) */
export function kidText(k: KidLine, withReact = true): string {
  return `${k.from} ${k.moment} → ${k.emoji} ${k.name} ${k.verb}${withReact && k.react ? ` · ${k.react}` : ''}`;
}

/** 합친 무기 나무를 줄로: [몸, 안에 든 무기] 짝을 합친 순서 · 깊이 먼저 (몸 안 → 그 안) */
export function kidPairs(root: string, kids: (id: string) => readonly string[] | undefined): [string, string][] {
  const out: [string, string][] = [];
  const walk = (id: string) => {
    for (const k of kids(id) ?? []) {
      out.push([id, k]);
      walk(k);
    }
  };
  walk(root);
  return out;
}

/** 레벨 업 합성 카드 글 (같은 문장 틀): 첫 줄 = 몸의 순간 → 안에 든 무기, 나머지 = 반응 · 성질 · 공명 */
export function fuseCardText(id: string): { how: string; desc: string } | null {
  const p = parseFuse(id);
  if (!p) return null;
  const k = kidLine(p[0], p[1]);
  const A: WeaponSpec | undefined = ARMS[p[0]];
  const B: WeaponSpec | undefined = ARMS[p[1]];
  if (!k || !A || !B) return null;
  const cb = CAT4[B.cat as AttackCat];
  const t = traitOf(p[1]);
  return {
    how: kidText(k, false),
    desc: `${josa(B.name, '은', '는')} 따로 쏘지 않고 ${A.name} 안에서 나간다. ${cb.drama}: ${cb.dramaText}.${t ? ` ${TRAIT_WORD[t]}: ${TRAIT_TEXT[t]}.` : ''} 반응이 쌓이면 공명: 잠깐 빨라지고 맞히는 족족 반응.`,
  };
}
