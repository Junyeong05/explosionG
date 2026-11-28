import { BALANCE, FIXED_DT } from '../../../src/data/balance';
import { ARMS } from '../../../src/data/chaos';
import { fuseName } from '../../../src/data/combineV4';
import { FEEL_G, GRADE_MUL_OLD } from '../../../src/data/feel-g';
import { GRADE_MUL } from '../../../src/data/fuseRules';
import { NO_META } from '../../../src/sim/stats';
import { World } from '../../../src/sim/World';
import { mount, type Page, type Scene, type Section } from '../runtime';
import { CARDS } from './feel-g-cards';
import { NUMS } from './feel-g-nums';

/**
 * 체감 (G · 성장) — 11-28 회의 "세진 게 숫자 · 눈으로 확확" 종합 G (docs/design/feel-meeting.md).
 * 몫 상한 50% + 넘침 나눔 (넘침 선) · 새 무기 따라잡기 · 등급 평평 · 죽은 카드 거르기 · 카드 "화력 +N%" 칩 · 적 체력 다시 맞춤.
 * 왼쪽 전 (RunConfig.fxOld: 이 페이지에서는 체감 G 도 끈다 · 등급 표도 전), 오른쪽 지금. 둘 다 무기 고유 색.
 * 카드 칩 예시 · 숫자는 봇 판에서 뽑아 둔 것 (tools/meeting/feel-g-cards.ts → feel-g-cards.ts, growth-g.ts → feel-g-nums.ts).
 */

// 이 페이지만: 전(fxOld) 판은 체감 G 를 끄고 등급 표도 전으로 (G 의 수치는 원래 fxOld 와 상관없다, 비교하려고)
const NEW_GRADE = { ...GRADE_MUL };
const step0 = World.prototype.step;
World.prototype.step = function (this: World, dt: number, cmds: Parameters<World['step']>[1]) {
  if (!this.config.fxOld) return step0.call(this, dt, cmds);
  const on = FEEL_G.on;
  (FEEL_G as { on: boolean }).on = false;
  Object.assign(GRADE_MUL, GRADE_MUL_OLD);
  try {
    return step0.call(this, dt, cmds);
  } finally {
    (FEEL_G as { on: boolean }).on = on;
    Object.assign(GRADE_MUL, NEW_GRADE);
  }
};

const N = (id: string) => ARMS[id]?.name ?? id;
function pair(base: Omit<Scene, 'title' | 'desc' | 'old'>, title: string, before: string, after: string): Scene[] {
  return [
    { ...base, colors: true, old: true, title: `${title} · 전`, tag: '전', desc: before },
    { ...base, colors: true, title: `${title} · 지금`, tag: '지금', desc: after },
  ];
}

function el<K extends keyof HTMLElementTagNameMap>(tag: K, style?: string, text?: string): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  if (style) e.setAttribute('style', style);
  if (text) e.textContent = text;
  return e;
}

/** 머리 없이 몇 초 돌려 몸(뿌리)마다 피해 몫 (미리보기 카드와 같은 적 · 같은 씨앗) */
function shares(weapons: Record<string, number>, fuse: [string, string][], old: boolean, seconds = 24): { name: string; share: number; boosted: boolean; capped: boolean }[] {
  const w = new World({ seed: 12, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, fxOld: old });
  const skip = () => {
    const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
    a.offerQueue.length = 0;
    if (a.phase === 'choosing') ((a.offer = null), (a.phase = 'playing'));
  };
  skip();
  for (const [id, L] of Object.entries(weapons)) for (let i = 0; i < L; i++) w.augments.acquire(id, w);
  const c = w.chaos!;
  for (const [a, b] of fuse) c.fuse4(a, b);
  c.fusion.drama = true;
  c.fusion.v5 = true;
  let spawnT = 0;
  const capSeen = new Set<string>();
  const boostSeen = new Set<string>();
  for (let i = 0; i < Math.round(seconds / FIXED_DT); i++) {
    spawnT -= FIXED_DT;
    if (spawnT <= 0) {
      let alive = 0;
      for (const e of w.enemies) if (!e.dead) alive++;
      if (alive < 14) {
        spawnT = 1 / 8;
        const roll = w.rng.next();
        w.spawnEnemy(roll < 0.7 ? 'normal' : roll < 0.85 ? 'armored' : 'rusher', w.rng.range(30, BALANCE.field.width - 30), w.rng.range(90, BALANCE.field.height * 0.52), 3);
      }
    }
    skip();
    w.step(FIXED_DT, []);
    (w as unknown as { life: number }).life = w.stats.maxLife;
    if (!old && c.feelG.capped) capSeen.add(c.feelG.capped);
    if (!old) for (const b of c.feelG.boosted) boostSeen.add(b);
  }
  const by = new Map<string, number>();
  let tot = 0;
  for (const [k, v] of c.dmgBy) {
    if (!ARMS[k]) continue;
    const r = c.rootOf(k);
    by.set(r, (by.get(r) ?? 0) + v);
    tot += v;
  }
  return [...by]
    .sort((a, b) => b[1] - a[1])
    .map(([r, v]) => {
      const kid = c.fusion.kids.get(r)?.[0];
      return { name: kid ? fuseName(r, kid) : N(r), share: v / Math.max(1, tot), boosted: boostSeen.has(r), capped: capSeen.has(r) };
    });
}

/** 전 · 지금 피해 몫 막대 */
function shareBars(host: HTMLElement, weapons: Record<string, number>, fuse: [string, string][], note: string): void {
  const wrap = el('div', 'display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:12px;margin-top:10px');
  for (const old of [true, false]) {
    const box = el('div', 'background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;min-width:0');
    box.append(el('div', 'font-weight:700;font-size:14px;margin-bottom:6px', old ? '전 · 24초 피해 몫' : '지금 · 24초 피해 몫'));
    for (const r of shares(weapons, fuse, old)) {
      const row = el('div', 'display:grid;grid-template-columns:minmax(0,1fr) 90px 40px;gap:8px;align-items:center;font-size:13px;margin:2px 0');
      const nm = el('span', 'overflow:hidden;text-overflow:ellipsis;white-space:nowrap', r.name + (r.capped ? ' · 깎임' : r.boosted ? ' · 받음' : ''));
      const bar = el('span', 'height:8px;border-radius:4px;background:var(--line);overflow:hidden;display:block');
      bar.append(el('i', `display:block;height:100%;width:${(r.share * 100).toFixed(1)}%;background:${r.share > 0.5 ? 'var(--accent)' : '#3d9970'}`));
      row.append(nm, bar, el('span', 'text-align:right;font-variant-numeric:tabular-nums;color:var(--mute)', `${Math.round(r.share * 100)}%`));
      box.append(row);
    }
    wrap.append(box);
  }
  host.append(wrap, el('p', 'color:var(--mute);font-size:13px;margin:6px 0 0', note));
}

/** 봇 판에서 뜬 레벨 업 카드 셋 (거르기 전 → 뜬 카드, 칩) */
function cardSnaps(host: HTMLElement): void {
  const TIER = ['#aab4c8', '#aab4c8', '#7dff9a', '#ffd36b'];
  const grid = el('div', 'display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:12px;margin-top:10px');
  for (const s of CARDS) {
    const box = el('div', 'background:#0b0d16;color:#e9ecf5;border-radius:12px;padding:10px;min-width:0');
    box.append(el('div', 'font-size:12px;color:#8a90a8;font-weight:700;margin-bottom:6px', `웨이브 ${s.wave} · ${s.min}분 · 레벨 업!`));
    for (const cd of s.cards) {
      const card = el('div', 'border:1px solid #39405a;border-radius:8px;padding:8px 10px;margin:6px 0;background:linear-gradient(135deg,#1a1e2e,#0b0d16 72%)');
      const meta = el('div', 'display:flex;justify-content:space-between;font-size:11px;font-weight:700;color:#c9d1d9;letter-spacing:.04em', '');
      meta.append(el('span', '', cd.note), el('span', '', cd.lv));
      card.append(meta, el('div', 'font-size:16px;font-weight:800;margin-top:2px', cd.name));
      card.append(el('div', `display:inline-block;margin:5px 0 1px;padding:1px 7px;border-radius:4px;border:1px solid #05060a;font-size:12px;font-weight:900;color:#0b0d16;background:${TIER[cd.tier]}`, cd.chip));
      box.append(card);
    }
    if (s.dropped.length) box.append(el('div', 'font-size:12px;color:#8a90a8;margin-top:4px', `거른 카드: ${s.dropped.map((d) => `${d.name} (+${(Math.floor(d.est * 1000) / 10).toFixed(1)}%)`).join(' · ')}`));
    grid.append(box);
  }
  host.append(grid);
}

const BODY = { arm_mlrs: 4, arm_su_tiger: 4, arm_pistol: 2, arm_cannon: 2, arm_soldier: 2 };
const BODY_F: [string, string][] = [['arm_mlrs', 'arm_su_tiger']];

export const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      '몫 상한 50% + 넘침 나눔: 한 몸이 최근 6초 피해의 47% 를 넘으면(판에서 재면 50% 안팎) 그 몸 피해를 넘친 만큼 깎고(최대 55% 까지), 깎은 양을 따로 무기 피해에 더한다 (배율 ×10 까지). 몸 3개 이상일 때만',
      '넘침 선: 넘침을 나누는 동안 그 몸 자리에서 받는 무기 자리로 몸 색 가는 점선 (몸 → 받는 쪽으로 흐름)',
      '새 무기 따라잡기: 새로 얻은 공격 무기는 가진 몸 레벨 가운데 − 1 에서 시작 (최소 1)',
      '등급 평평: 합친 몸 B 반응 세기 0.28 · 0.38 · 0.52 · 0.72 → 0.4 · 0.45 · 0.5 · 0.55 (2~5레벨, 1레벨 = 2레벨). 합친 직후 몸 ×1.6 → ×1.8, 재료를 다 키우면 ×2.4 → ×2.1',
      '죽은 카드 거르기: 판 화력을 +3% 도 못 올릴 카드(최근 피해 몫 × 레벨 걸음)는 다른 후보로 바꾼다. 다 아래면 그중 가장 나은 것 (빈 카드 없음). 합성 카드는 그대로',
      '카드 칩: 카드마다 "화력 +N%" (+6% 넘으면 초록, +15% 넘으면 금). 합성 카드는 "이 몸 ×a~b · 판 +N%" (a 지금 등급, b 재료를 다 키우면)',
      '적 체력 복리 ×1.03 → ×1.10: 위 것들로 봇 판이 21 → 36웨이브로 길어져 다시 맞춤 (×1.06 부터는 판 길이가 거의 안 줄어 ×1.10 에서 23.5웨이브)',
    ],
    scenes: [],
  },
  {
    id: 'cap',
    title: '몫 상한 + 넘침 선',
    lead: `합친 몸 (${fuseName('arm_mlrs', 'arm_su_tiger')}, 4레벨) 하나가 피해를 거의 다 가져가는 판. 지금: 그 몸이 상한을 넘는 동안 몸 자리에서 따로 무기 자리로 가는 점선이 보이고, 따로 무기가 넘친 만큼 세게 친다.`,
    render: (host) => shareBars(host, BODY, BODY_F, '같은 씨앗 · 같은 적 (미리보기 카드와 같은 판). "깎임" = 몫 상한에 걸린 몸, "받음" = 넘침을 받은 무기.'),
    scenes: [
      ...pair(
        { weapons: Object.keys(BODY), levels: BODY, fuse: BODY_F, fuse4: true, v5: true, seconds: 24, wide: false },
        '몸 하나 + 따로 셋',
        '합친 몸이 앞에서 거의 다 잡는다. 권총 · 대포 · 병사는 쏠 적이 적다.',
        '몸이 상한을 넘는 동안 몸 자리 → 권총 · 대포 · 병사 자리로 몸 색 점선 (몸 → 받는 쪽으로 흐름). 깎인 만큼 셋이 세게 쳐서 숫자가 커진다.',
      ),
    ],
  },
  {
    id: 'catch',
    title: '새 무기 따라잡기',
    lead: '4레벨 무기 넷인 판에 새 무기 (대공포) 를 얻은 순간. 전: 1레벨로 들어와 거의 못 친다. 지금: 가진 몸 레벨 가운데(4) − 1 = 3레벨로 들어온다.',
    scenes: [
      { weapons: ['arm_rifle', 'arm_mortar', 'arm_bees', 'arm_meteor', 'arm_t_flak'], levels: { arm_rifle: 4, arm_mortar: 4, arm_bees: 4, arm_meteor: 4, arm_t_flak: 1 }, colors: true, old: true, title: '새 무기 · 전', tag: '전', desc: '대공포 1레벨. 다른 넷이 먼저 잡아 거의 안 보인다.' },
      { weapons: ['arm_rifle', 'arm_mortar', 'arm_bees', 'arm_meteor', 'arm_t_flak'], levels: { arm_rifle: 4, arm_mortar: 4, arm_bees: 4, arm_meteor: 4, arm_t_flak: 3 }, colors: true, title: '새 무기 · 지금', tag: '지금', desc: '대공포 3레벨로 시작 (따라잡기). 들어오자마자 제 몫을 친다.' },
    ],
    render: (host) => {
      const a = shares({ arm_rifle: 4, arm_mortar: 4, arm_bees: 4, arm_meteor: 4, arm_t_flak: 1 }, [], true).find((r) => r.name === N('arm_t_flak'))?.share ?? 0;
      const b = shares({ arm_rifle: 4, arm_mortar: 4, arm_bees: 4, arm_meteor: 4, arm_t_flak: 3 }, [], false).find((r) => r.name === N('arm_t_flak'))?.share ?? 0;
      host.append(el('p', 'font-size:14px;margin:8px 0 0', `대공포 피해 몫 (24초): 전 ${(a * 100).toFixed(1)}% → 지금 ${(b * 100).toFixed(1)}%`));
    },
  },
  {
    id: 'cards',
    title: '카드 칩 · 죽은 카드 거르기',
    lead: '봇 판(씨앗 1)에서 실제로 뜬 레벨 업 카드. 칩 = 그 카드가 지금 판 화력을 얼마나 올리나 (최근 피해 몫 × 레벨 걸음, 봇 측정에 맞춤). +3% 도 못 올릴 카드는 다른 후보로 바뀌었다.',
    render: cardSnaps,
    scenes: [],
  },
  {
    id: 'nums',
    title: '숫자 (봇 64판 · 같은 씨앗)',
    lead: '회의 목표와 전 → 지금. 카드 값 = 그 순간의 빌드를 그 웨이브 적 체력으로 12초 두 판 돌려 전 대비 피해 합 (tools/meeting/growth-g.ts).',
    table: NUMS,
    scenes: [],
  },
];

const page: Page = {
  name: '체감 성장',
  title: '체감 (G · 성장): 몫 상한 · 따라잡기 · 등급 평평 · 카드 칩',
  lead: '왼쪽 전, 오른쪽 지금. 몸 하나가 판을 덮지 않게 넘친 피해를 따로 무기에 나누고(점선), 새 무기는 따라잡아 들어오고, 카드에는 얼마나 세지는지 숫자가 붙는다.',
  notes: ['레벨 묶음 · 레벨 상한 10 은 유저 결정 대기라 안 했다 (회의: 고른 카드 +10% 는 그 묶음이 있어야 닿는다).'],
  sections,
};

// 묶음 페이지(feel.ts)에서 불러올 땐 따로 띄우지 않는다
if (!(globalThis as { __combo?: boolean }).__combo) mount(page);
