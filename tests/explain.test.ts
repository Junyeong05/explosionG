import { describe, expect, it } from 'vitest';
import { ARMS, ATTACK_CATEGORIES } from '../src/data/chaos';
import { fuseId } from '../src/data/combineV4';
import { MOMENT, VERB, fuseCardText, howLine, kidLine, kidPairs, kidText } from '../src/data/fix-explain';
import type { AttackCat } from '../src/data/links';
import { NO_META } from '../src/sim/stats';
import { World } from '../src/sim/World';

/** 개선 explain: 무기를 누르면 설명 한 줄 (src/data/fix-explain.ts) */
const CATS = ATTACK_CATEGORIES as readonly AttackCat[];
const byCat = (c: string) => Object.values(ARMS).filter((w) => w.cat === c && !w.fusion).map((w) => w.id);

describe('개선 explain: 무기 설명 한 줄', () => {
  it('갈래 16개마다 몸의 순간 · 안에 들 때 동사가 있다', () => {
    expect(CATS.length).toBe(16);
    for (const c of CATS) {
      expect(MOMENT[c].length).toBeGreaterThan(1);
      expect(VERB[c].length).toBeGreaterThan(1);
    }
  });

  it('16 × 15 짝 모두 문장이 비어 있지 않고, 같은 갈래 짝은 (이름만 빼면) 같은 문장', () => {
    let pairs = 0;
    for (const a of CATS) {
      for (const b of CATS) {
        if (a === b) continue;
        const as = byCat(a);
        const bs = byCat(b);
        expect(as.length).toBeGreaterThan(0);
        expect(bs.length).toBeGreaterThan(0);
        const shapes = new Set<string>();
        // 갈래마다 무기 셋까지 (처음 · 가운데 · 끝): 무기가 달라도 틀은 하나
        const pick = (xs: string[]) => [...new Set([xs[0], xs[Math.floor(xs.length / 2)], xs[xs.length - 1]])];
        for (const x of pick(as)) {
          for (const y of pick(bs)) {
            const k = kidLine(x, y)!;
            expect(k).toBeTruthy();
            const t = kidText(k);
            expect(t).toBe(kidText(kidLine(x, y)!));
            expect(t).toContain(MOMENT[a]);
            expect(t).toContain(VERB[b]);
            expect(t).toContain(ARMS[y].name);
            expect(k.react.length).toBeGreaterThan(1);
            shapes.add(t.replace(ARMS[x].emoji, 'A').replace(ARMS[y].emoji, 'B').replace(k.name, 'NAME'));
          }
        }
        expect(shapes.size).toBe(1);
        pairs++;
      }
    }
    expect(pairs).toBe(16 * 15);
  });

  it('공격 무기 모두 혼자 한 줄이 있고 한 줄 안에 든다 (숫자 정보 · 괄호 · 레벨 꼬리 없이)', () => {
    for (const w of Object.values(ARMS)) {
      if (w.cat === 'passive') continue;
      const s = howLine(w.id);
      expect(s.length, w.id).toBeGreaterThan(1);
      expect(s.length, `${w.id} ${s}`).toBeLessThanOrEqual(34);
      expect(s, w.id).not.toMatch(/[()]|레벨:/);
    }
  });

  it('겹친 합성: 깊이 먼저 (몸 안 → 그 안), 레벨 업 합성 카드 첫 줄도 같은 틀', () => {
    const kids = new Map<string, string[]>([
      ['arm_mortar', ['arm_crossbow', 'arm_su_wolf']],
      ['arm_su_wolf', ['arm_sw_beetles']],
    ]);
    expect(kidPairs('arm_mortar', (k) => kids.get(k))).toEqual([
      ['arm_mortar', 'arm_crossbow'],
      ['arm_mortar', 'arm_su_wolf'],
      ['arm_su_wolf', 'arm_sw_beetles'],
    ]);
    const f = fuseCardText(fuseId('arm_tr_mines', 'arm_smg'))!;
    expect(f.how).toBe(kidText(kidLine('arm_tr_mines', 'arm_smg')!, false));
    expect(f.desc.length).toBeGreaterThan(10);
  });

  it('다른 곳을 누르면 카드가 닫힌다 (전: 같은 무기를 다시 눌러야 닫힘)', () => {
    for (const old of [false, true]) {
      const w = new World({ seed: 4, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, olds: old ? ['explain'] : [] });
      w.augments.acquire('arm_pistol', w);
      // 시작 무기 고르기 창은 건너뛴다 (미리보기 runtime 의 skipOffers 와 같게)
      const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
      a.offerQueue.length = 0;
      a.offer = null;
      a.phase = 'playing';
      w.step(1 / 60, []);
      const c = w.chaos!;
      const m = c.mountOf('arm_pistol')!;
      expect(c.trySelect(m.x, m.y)).toBe(true);
      expect(c.selected?.id).toBe('arm_pistol');
      expect(c.trySelect(m.x, 100)).toBe(false);
      expect(c.selected === null).toBe(!old);
    }
  });
});
