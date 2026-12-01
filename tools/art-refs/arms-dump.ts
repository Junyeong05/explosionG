// 무기 목록 (그림체 배정 재료): npx tsx tools/art-refs/arms-dump.ts > tools/art-refs/arms.json
import { ARMS, CATEGORY_LABEL } from '../../src/data/chaos';

const out = Object.values(ARMS)
  .filter((w) => !w.fusion && w.cat !== 'passive')
  .map((w) => ({ id: w.id, cat: w.cat, catName: CATEGORY_LABEL[w.cat], name: w.name, emoji: w.emoji, desc: (w as unknown as { desc?: string }).desc ?? '' }));
console.log(JSON.stringify(out));
