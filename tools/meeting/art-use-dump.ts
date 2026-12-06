/**
 * 무기 그림이 판에서 어떻게 쓰이나 점검 (12-07, 유저: "아이콘을 그대로 무기로 쓰려고 해서 이상한 게 생긴다 — 원반 · 해일").
 * 무기마다 공격 종류 (kind) · 날아가는 것 이모지 (p.emoji) · 개수를 뽑는다. 그림 설명은 디자인 브랜치 style-map 과 맞댄다.
 * npx tsx tools/meeting/art-use-dump.ts <출력 json>
 */
import { writeFileSync } from 'node:fs';
import { WEAPONS } from '../../src/data/chaos';

const out = WEAPONS.map((w) => {
  const p = w.p as Record<string, unknown>;
  return {
    id: w.id,
    name: w.name,
    emoji: w.emoji,
    cat: w.cat,
    kind: w.kind,
    pe: (p.emoji as string | undefined) ?? null,
    self: p.emoji === w.emoji,
    count: p.count ?? null,
    event: p.event ?? null,
    keys: Object.keys(p).filter((k) => !['range', 'dmg', 'emoji'].includes(k)).join(','),
    desc: w.desc,
  };
});
writeFileSync(process.argv[2], JSON.stringify(out, null, 0));
console.log(out.length);
