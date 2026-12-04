import { mount, type Page, type Scene } from '../runtime';
import { DATA } from './hero-data';

/**
 * 판의 주인공 (12-04 유저: "엄청 많은 무기 · 다양한 합성인데 결국 dominant 한 합성 하나가 다 잡아먹고 나머지는 묵살되는 구조로 늘 잡히지 않을까").
 * 봇 엔드리스 도파민 판 48판씩 (tools/meeting/protagonist.ts) 로 지금 / 주인공형 (자리 8 · 한 몸 둘 · 재료 카드 고침 · 새 몸 따라잡기) 비교,
 * 같은 씨앗 판을 6분 · 9분 그대로 옮겨 나란히 (Scene.run + shares). 정리 docs/design/protagonist.md
 */
type Snap = { min: number; wave: number; level: number; levels: Record<string, number>; fuse: [string, string][] };
const V = DATA.variants;
const NOW = 'hero-0-0-b0-n';
const HERO = 'hero-8-0-b2-n-p5-catch';
const pct = (x: number) => Math.round(x * 100) + '%';

const scene = (snap: Snap, seed: number, hero: boolean, title: string, desc: string): Scene => ({
  title,
  tag: hero ? '주인공형' : '지금',
  desc,
  weapons: Object.keys(snap.levels),
  levels: snap.levels,
  run: { wave: snap.wave, seed, level: snap.level, fuse: snap.fuse, cfg: hero ? { weaponSlots: 8, heroBody: 2 } : {} },
  shares: true,
  colors: true,
  seconds: 30,
});
const S = DATA.snaps as Record<string, Record<string, Snap>>;
const bodies = (s: Snap) => Object.keys(s.levels).length - s.fuse.length;

/** 분마다 1·2·3등 몫 막대 (가운데값) */
function curve(host: HTMLElement): void {
  const css = `
  .hc{display:grid;gap:14px;margin:8px 0 4px}
  .hc h4{margin:0 0 6px;font-size:.9rem}
  .hc .row{display:grid;grid-template-columns:44px 1fr 46px;align-items:center;gap:8px;font-size:.78rem;margin:3px 0}
  .hc .bar{display:flex;height:16px;border-radius:4px;overflow:hidden;background:rgba(127,127,127,.18)}
  .hc .bar i{display:block;height:100%}
  .hc .k1{background:#e4572e}.hc .k2{background:#f3a712}.hc .k3{background:#29a3a3}
  .hc .leg{display:flex;gap:12px;flex-wrap:wrap;font-size:.78rem;opacity:.85}
  .hc .leg b{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px;vertical-align:-1px}`;
  const st = document.createElement('style');
  st.textContent = css;
  host.append(st);
  const wrap = document.createElement('div');
  wrap.className = 'hc';
  wrap.innerHTML = `<div class="leg"><span><b class="k1"></b>1등 몸</span><span><b class="k2"></b>2등</span><span><b class="k3"></b>3등</span><span>오른쪽 = 화면 무기 몸 수</span></div>`;
  for (const [key, name] of [
    [NOW, '지금'],
    [HERO, '주인공형'],
  ] as const) {
    const box = document.createElement('div');
    box.innerHTML = `<h4>${name}</h4>`;
    for (const c of DATA.curve[key] as { min: number; s: number[]; bodies: number }[]) {
      const r = document.createElement('div');
      r.className = 'row';
      r.innerHTML = `<span>${c.min}분</span><span class="bar">${c.s.map((x, i) => `<i class="k${i + 1}" style="width:${x * 100}%" title="${pct(x)}"></i>`).join('')}</span><span>몸 ${c.bodies}</span>`;
      box.append(r);
    }
    wrap.append(box);
  }
  host.append(wrap);
}

const row = (name: string, k: string) => {
  const o = V[k];
  return [name, `${pct(o.s1)} · ${pct(o.s2)} · ${pct(o.s3)}`, pct(o.two15), String(o.fused), String(o.bodies), `${o.wave} (${o.min}분)`, pct(o.lv5)];
};

const a6 = S.a6['6'], b6 = S.b6['6'], aE = S.aE['17'], bE = S.bE['17'];

const page: Page = {
  name: '판의 주인공',
  title: '합성 하나가 다 먹나',
  lead: '봇 엔드리스 도파민 판 48판씩. 지금 판은 합친 몸 하나가 혼자 크고, 시간이 갈수록 2등이 사라진다. 합성을 판당 4번으로 늘리고 한 몸을 둘로 묶으면 주인공이 둘 · 셋이 된다.',
  sections: [
    {
      id: 'sum',
      title: '한눈에',
      list: [
        `지금: 4분 뒤 1·2·3등 몫 ${pct(V[NOW].s1)} · ${pct(V[NOW].s2)} · ${pct(V[NOW].s3)}. 3분엔 2등이 24% 인데 7분엔 11% 로 줄고, 몸은 8 → 11 로 는다 (늘어난 무기는 거의 못 낸다). 합성은 판당 ${V[NOW].fused}번`,
        `원인은 레벨 업이 아니라 합성 수: 1등 몸은 거의 늘 합친 무기, 판에 합친 몸이 하나뿐이면 그게 다 먹는다. 작은 몸에 카드를 더 주면 오히려 1등 51% · 웨이브 −3 (안 됨)`,
        `주인공형: 받침 자리 8 (꽉 차면 새 무기 대신 합성 카드) · 합친 몸은 무기 둘까지 (합성 = 새 주인공) · 합성 재료 레벨 업 카드를 안 거름 (회의 3판 P5) · 새 합친 몸은 다른 합친 몸 레벨까지 따라잡음`,
        `→ 합성 판당 ${V[HERO].fused}번, 1·2·3등 ${pct(V[HERO].s1)} · ${pct(V[HERO].s2)} · ${pct(V[HERO].s3)}, 2등 15% 넘는 때 ${pct(V[NOW].two15)} → ${pct(V[HERO].two15)}, 화면 몸 ${V[NOW].bodies} → ${V[HERO].bodies}, 웨이브 그대로 ${V[HERO].wave}`,
        `셋 중 하나만 하면 안 된다: 자리 · 한 몸 둘만은 합성 1번 그대로, 재료 카드만 고치면 웨이브 −4, 둘을 같이 하면 2등 23% 지만 웨이브 −2 → 따라잡기가 메움`,
        `값: 따라잡기를 끝까지 하면 6분에 무기 ${pct(V[HERO].lv5)} 가 5레벨 (지금 ${pct(V[NOW].lv5)}) → 뒤 레벨 업 카드가 빈다. 한 단계 낮게 따라잡으면 ${pct(V['hero-8-0-b2-n-p5-catch1'].lv5)} · 웨이브 ${V['hero-8-0-b2-n-p5-catch1'].wave}. 1등 몫은 어느 안이든 45~50% (이 장르에선 보통)`,
      ],
      scenes: [],
    },
    {
      id: 'curve',
      title: '시간에 따라 (분마다 가운데값)',
      lead: '지금은 시간이 갈수록 2등이 줄고 무기만 는다. 주인공형은 2등이 23% 안팎을 지키고 3등이 자란다 (대신 2~4분엔 몸이 적어 1등 몫이 더 크다).',
      render: curve,
      scenes: [],
    },
    {
      id: 'nums',
      title: '안마다 (봇 48판, 4분 뒤 30초 창)',
      table: [
        ['안', '1·2·3등 몫', '2등 15%+', '합성', '몸', '웨이브', '6분 5레벨'],
        row('지금', NOW),
        row('자리 8 · 한 몸 둘', 'hero-8-0-b2-n'),
        row('재료 카드 고침만', 'hero-0-0-b0-n-p5'),
        row('자리 8 · 둘 + 재료 카드', 'hero-8-0-b2-n-p5'),
        row('+ 따라잡기 (주인공형)', HERO),
        row('+ 따라잡기 한 단계 낮게', 'hero-8-0-b2-n-p5-catch1'),
        row('자리 6 · 둘 + 재료 + 따라잡기', 'hero-6-0-b2-n-p5-catch'),
      ],
      scenes: [],
    },
    {
      id: 'six',
      title: '같은 판 6분 (씨앗 6)',
      lead: '봇 판을 6분 무렵 그대로 옮겨 30초 돈다. 상태 줄 = 몸 수 · 이 30초 피해 몫 1·2·3등. 장면 안 카드는 봇이 고른다 (재료 카드 · 따라잡기는 미리보기에 없음).',
      scenes: [
        scene(a6, 6, false, `지금 · 무기 ${Object.keys(a6.levels).length} · 몸 ${bodies(a6)}`, `합친 몸 ${a6.fuse.length}. 나머지는 1~2레벨 따로 무기가 흩어져 쏜다.`),
        scene(b6, 6, true, `주인공형 · 무기 ${Object.keys(b6.levels).length} · 몸 ${bodies(b6)}`, `합친 몸 ${b6.fuse.length}. 무기가 둘씩 묶여 몸이 적고, 몸마다 레벨이 높다.`),
      ],
    },
    {
      id: 'late',
      title: '같은 판 9분 넘어 (씨앗 17, 오래 버틴 판)',
      lead: '지금 판은 무기가 계속 늘어 몸 16, 주인공형은 자리 8 에서 멈추고 무기는 합쳐진다.',
      scenes: [
        scene(aE, 17, false, `지금 · 무기 ${Object.keys(aE.levels).length} · 몸 ${bodies(aE)}`, `합친 몸 ${aE.fuse.length}. 끝 30초 1등 53% · 나머지 몸 열다섯이 9% 아래.`),
        scene(bE, 17, true, `주인공형 · 무기 ${Object.keys(bE.levels).length} · 몸 ${bodies(bE)}`, `합친 몸 ${bE.fuse.length}. 이 판은 끝 30초 1등 69% — 판마다 한 몸이 튈 수는 있다.`),
      ],
    },
  ],
};
mount(page);
