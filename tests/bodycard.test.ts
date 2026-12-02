import { describe, expect, it } from 'vitest';
import { FIXED_DT } from '../src/data/balance';
import { NO_META } from '../src/sim/stats';
import { World } from '../src/sim/World';

/** 합성 시험판에서 첫 합성 카드를 골라 몸 하나를 만든다: [판, 몸 a, 안 무기 b] */
function fused(olds: string[] = []): [World, string, string] {
  const w = new World({ seed: 5, mode: 'endless', chapterId: 'endless', meta: NO_META, rules: { chaos: true }, recordEvents: false, fusionLab: true, olds });
  for (let i = 0; i < 600 && w.phase !== 'choosing'; i++) w.step(FIXED_DT, []);
  const i = w.offer!.choices.findIndex((id) => id.startsWith('fuse:'));
  const [a, b] = w.offer!.choices[i].slice(5).split('>');
  w.step(FIXED_DT, [{ t: 'choose', index: i }]);
  expect(w.chaos!.parent.get(b)).toBe(a);
  // 시험판은 합성 카드 둘로 두 칸을 채우니, 합친 뒤엔 보통 판처럼
  (w.config as { fusionLab?: boolean }).fusionLab = false;
  return [w, a, b];
}
/** 안 무기 레벨을 직접 하나 올린다 (시험용) */
const bump = (w: World, id: string) => (w.augments as unknown as { owned: Map<string, { stacks: number }> }).owned.get(id)!.stacks++;

describe('개선 bodycard: 합친 무기는 레벨 업 카드 한 장', () => {
  it('몸과 안 무기가 한 선택지에 같이 나오지 않고, 카드는 레벨이 낮은 쪽을 올린다', () => {
    const [w, a, b] = fused();
    const c = w.chaos!;
    bump(w, a); // a 가 b 보다 높다 → 카드는 b
    let seen = 0;
    for (let k = 0; k < 300; k++) {
      const out = c.roll('level');
      expect(out.includes(a) && out.includes(b)).toBe(false);
      expect(out).not.toContain(a);
      if (out.includes(b)) seen++;
    }
    expect(seen).toBeGreaterThan(0);
    const card = c.bodyCard(b)!;
    expect(card.line).toContain(`Lv ${c.lv(b)} → ${c.lv(b) + 1}`);
    expect(card.icons.length).toBeGreaterThan(1);
    expect(c.bodyCard(a)).not.toBeNull();
  });

  it('합친 무기가 아닌 무기는 그대로, 꼬리표 bodycard 면 예전처럼 둘이 따로', () => {
    const [w, a, b] = fused(['bodycard']);
    const c = w.chaos!;
    expect(c.bodyCard(a)).toBeNull();
    let both = 0;
    for (let k = 0; k < 300; k++) {
      const out = c.roll('level');
      if (out.includes(a) && out.includes(b)) both++;
    }
    expect(both).toBeGreaterThan(0);
    const other = c.owned().find((id) => !c.inBody(id) && c.lv(id) > 0)!;
    expect(c.bodyCard(other)).toBeNull();
  });
});
