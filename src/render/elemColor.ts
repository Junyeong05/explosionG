import { ARMS } from '../data/chaos';

/**
 * 원소 색 지키기 (12-06 유저: "불고리 공격이 무기 생긴 거랑 전혀 연관이 없어 보인다" → 점검 docs/design/art-attack-mismatch.md).
 * 무기 고유 색 (weaponColors.ts, 얻은 순서대로 받은 팔레트 색) 이 불 · 얼음 · 독 같은 원래 색을 90% 덮어 불 장판이 청록 · 연두로 나왔다.
 * 원소가 분명한 무기는 원소 색을 바탕으로, 고유 색은 조금만 (ELEM_TINT). 판정은 이름으로 (NOT 은 뺌).
 * 그리기만 바꾼다. ChaosDraw.elemKeep = false 면 예전.
 */
export type Elem = 'fire' | 'ice' | 'poison' | 'elec' | 'water' | 'holy';
export const ELEM_COL: Record<Elem, string> = {
  fire: '#ff7a2a',
  ice: '#9fe8ff',
  poison: '#a6e23a',
  elec: '#ffe14a',
  water: '#4db8ff',
  holy: '#fff0a8',
};
/** 원소 색에 고유 색을 섞는 몫 (0 = 원소 색 그대로) */
export const ELEM_TINT = 0.15;

const WORDS: [Elem, string[]][] = [
  ['fire', ['불', '화염', '용암', '화산', '지옥', '네이팜', '소이', '인페르노', '작열', '화약']],
  ['ice', ['얼음', '냉동', '냉기', '냉각', '빙판', '빙벽', '빙결', '눈밭', '눈보라', '서리', '동결', '영도', '한파', '우박', '빙하']],
  ['poison', ['독', '산성', '포자', '역병', '맹독']],
  ['elec', ['번개', '전기', '테슬라', '천둥', '아크', '방전', '뇌전', '전격']],
  ['water', ['수압', '홍수', '해일', '파도', '수포', '물대포', '물총', '분수']],
  ['holy', ['성역', '신성', '천사', '성스러운', '심판']],
];

/** 이름에 글자가 들어 있어도 원소가 아닌 것 (수치 ignite · freeze 는 기절 · 화상 덤이라 판정에 안 씀) */
const NOT = ['불도저', '독수리', '초신성'];

const cache = new Map<string, Elem | null>();
export function elemOf(id: string | null | undefined): Elem | null {
  if (!id) return null;
  if (cache.has(id)) return cache.get(id)!;
  const w = ARMS[id];
  let e: Elem | null = null;
  if (w && !NOT.some((s) => w.name.includes(s))) {
    const name = w.name ?? '';
    for (const [k, ws] of WORDS) if (ws.some((s) => name.includes(s))) {
      e = k;
      break;
    }
  }
  cache.set(id, e);
  return e;
}
