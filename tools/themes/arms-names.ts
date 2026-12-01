// 무기 이름 → id · 갈래 · 이모지 (tools/themes/gen-data.py 가 읽는다): npx tsx tools/themes/arms-names.ts > .themes/arms.json
import { ARMS } from '../../src/data/chaos';

const out: Record<string, { id: string; cat: string; emoji: string }> = {};
for (const [id, w] of Object.entries(ARMS)) if (!w.fusion) out[w.name] = { id, cat: w.cat, emoji: w.emoji };
console.log(JSON.stringify(out));
