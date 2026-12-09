import { ARCHETYPE_LABEL, RARITY_LABEL, getAugment } from '../data/augments';
import { fuseCard } from '../data/combineV4';
import { ARMS, CATEGORY_COLOR, CATEGORY_LABEL } from '../data/chaos';
import { WIRE_CARD, WIRE_PORT, WIRE_TRIGS, type WireTrig, wireIn, wireOut } from '../data/wire';
import type { SaveData } from '../meta/save';
import type { Offer, RunSummary } from '../sim/types';
import { h } from './dom';

/**
 * 화면 = 데이터 + 콜백을 받아 DOM 을 돌려주는 함수. 상태는 App 이 가진다.
 * 기획서 "화면 흐름" 탭이 정해지면 여기에 화면을 추가한다 (상점, 기폭 장치, 시즌 패스 ...).
 */

const OFFER_TITLE: Record<Offer['kind'], string> = {
  level: '레벨 업',
  boss: '보스 처치 보상',
  start: '선행 증강',
  starter: '시작 무기 고르기',
};

const RESULT_TITLE = {
  victory: '방어 성공',
  defeat: '방어선 붕괴',
  quit: '작전 중단',
} as const;

function fmtTime(sec: number): string {
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${m}:${String(s).padStart(2, '0')}`;
}

export interface TitleProps {
  save: SaveData;
  /** 도파민 모드 시작 */
  onDopamine(): void;
  /** 배선 테스트 (A1): 합성 대신 무기끼리 선을 이어 짠다 (data/wire.ts) */
  onWire(): void;
  onToggleSound(): void;
  onToggleHaptics(): void;
  onExport(): void;
  /** 그림 설정 (새 그림 ↔ 예전, 적 중간 ↔ 전부) */
  look: LookToggleProps;
}

/** 그림 설정 칩 (타이틀 · 일시정지): 새 그림 ↔ 예전 그림, 적 결 전부 (생물) ↔ 중간 (다듬은 도형) */
export interface LookToggleProps {
  art: boolean;
  /** 새 그림 무기 결: c11 그림체 · c9 셀 */
  brush: 'c11' | 'c9';
  enemies: 'mid' | 'full';
  onToggleArt(): void;
  onToggleEnemies(): void;
}

export function lookToggles(p: LookToggleProps): HTMLElement {
  return h('div', { class: 'toggles' },
    h('button', { class: `chip${p.art ? ' on' : ''}`, ariaLabel: '그림 결 바꾸기', onClick: p.onToggleArt, text: `그림: ${!p.art ? '예전' : p.brush === 'c11' ? '그림체' : '셀'}` }),
    h('button', {
      class: `chip${p.art ? ' on' : ''}`,
      disabled: !p.art,
      ariaLabel: '적 그림 바꾸기',
      onClick: p.onToggleEnemies,
      text: `적: ${p.enemies === 'full' ? '전부 (생물)' : '중간 (도형)'}`,
    }),
  );
}

export function titleScreen(p: TitleProps): HTMLElement {
  const r = p.save.records;
  return h('div', { class: 'overlay clear' },
    h('div', { class: 'panel' },
      h('h1', { class: 'title', text: '연쇄 폭발' }),
      h('div', { class: 'subtitle', text: 'CHAIN  DETONATION' }),
      h('div', { class: 'records' },
        h('span', null, '최고 웨이브 ', h('b', { text: String(r.bestWave) })),
        h('span', null, '최고 연쇄 ', h('b', { text: String(r.bestChain) })),
      ),
      h('button', { class: 'btn primary dopamine', onClick: p.onDopamine }, '🔥 시작', h('small', { text: '무기 하나로 시작해서 끝없이 늘려 간다' })),
      h('button', { class: 'btn dopamine fuse-lab', onClick: p.onWire }, '🔌 배선 테스트', h('small', { text: '합성 대신 잇기: 무기 A 가 🔫 쏠 때 · 🎯 맞힐 때 · ◈ 표시한 적이 맞을 때 B 가 나가게 (트리거 하나에 셋까지)' })),
      h('div', { class: 'toggles' },
        h('button', { class: `chip${p.save.settings.sound ? ' on' : ''}`, onClick: p.onToggleSound, text: `사운드 ${p.save.settings.sound ? 'ON' : 'OFF'}` }),
        h('button', { class: `chip${p.save.settings.haptics ? ' on' : ''}`, onClick: p.onToggleHaptics, text: `진동 ${p.save.settings.haptics ? 'ON' : 'OFF'}` }),
      ),
      lookToggles(p.look),
      h('div', { class: 'foot' },
        h('button', { class: 'link', onClick: p.onExport, text: `플레이 기록 내보내기 (${p.save.history.length}판)` }),
        h('span', { class: 'ver', text: `proto v3 · ${__BUILD_ID__}` }),
      ),
    ),
  );
}

export interface PickerProps {
  offer: Offer;
  stacks: (id: string) => number;
  rerollsLeft: number;
  /** 카드 아래 한 줄 (도파민 모드: 새 합성 무기 / 몸에 더함 / 합친 무기 안) */
  note?: (id: string) => string | null;
  /** 합성 카드가 처음 보는 반응인가 (반응 도감) */
  newReact?: (id: string) => boolean;
  /** 체감 (G): 카드 값 칩 "화력 +N%" · 합성 "이 몸 ×a~b · 판 +N%" (sim/feelG.ts) */
  chip?: (id: string) => { text: string; tier: number } | null;
  /** 개선 explain: 합성 카드 첫 줄을 판에서 무기를 누를 때와 같은 틀로 (몸의 순간 → 안에 든 무기). null 이면 예전 글 */
  fuseHow?: (id: string) => { how: string; desc: string } | null;
  /** 개선 bodycard: 합친 무기 레벨 업 카드 한 장 (이름 = 합친 이름, 한 줄 = 이번에 오르는 안 무기) */
  body?: (id: string) => { name: string; icons: string; line: string } | null;
  /** 무기 그림 (c11 카드 컷): 앞이 큰 그림, 둘째는 귀퉁이에 작게 (합성 = A 안에 B). 없으면 글만 */
  pics?: (id: string) => CardPic[];
  onPick(index: number): void;
  onReroll(): void;
}

/** canvas = 그려 둔 그림 (합성 ④ 섞음, art/fuseArt.ts). 있으면 src 대신 */
export interface CardPic { src: string; pixel: boolean; canvas?: HTMLCanvasElement }

/** 카드 왼쪽 그림 칸 (없으면 null) */
function cardPic(p: PickerProps, id: string): HTMLElement | null {
  const ps = p.pics?.(id) ?? [];
  if (!ps.length) return null;
  return h('div', { class: 'pic' },
    ...ps.slice(0, 2).map((x, i) => {
      if (x.canvas) {
        x.canvas.className = i ? 'sub' : 'main';
        return x.canvas;
      }
      const img = h('img', { class: (i ? 'sub' : 'main') + (x.pixel ? ' px' : '') });
      img.src = x.src;
      img.alt = '';
      img.draggable = false;
      return img;
    }),
  );
}

export function augmentPicker(p: PickerProps): HTMLElement {
  let locked = false;
  const pick = (i: number) => {
    if (locked) return;
    locked = true;
    p.onPick(i);
  };
  return h('div', { class: 'overlay picker' },
    h('div', { class: 'panel' },
      h('h2', { class: 'heading', text: OFFER_TITLE[p.offer.kind] }),
      h('div', { class: 'cards' },
        ...p.offer.choices.map((id, i) => {
          // 배선 테스트 잇기 카드 (data/wire.ts): 고르면 잇기 화면
          if (id === WIRE_CARD)
            return h('button', { class: 'card fuse wire', dataset: { rarity: 'fuse' }, onClick: () => pick(i) },
              h('div', { class: 'meta' }, h('span', { text: '배선' }), h('span', { text: '잇기' })),
              h('div', { class: 'name', text: '🔌 잇기' }),
              h('div', { class: 'fuse-how', text: '무기 A → B 선을 직접 긋는다' }),
              h('div', { class: 'desc', text: 'A 가 내보내는 순간마다 그 자리에서 B 가 한 번 더 열린다. B 는 원래대로도 쏜다. 이은 B 에 또 이으면 사슬 (4단까지)' }),
            );
          // 갈래 합성 카드: B 를 A 안에 (극적 반응)
          const fc = fuseCard(id);
          if (fc) {
            const fresh = p.newReact?.(id) ?? false;
            const note = p.note?.(id);
            const fx = p.fuseHow?.(id) ?? null;
            const pic = cardPic(p, id);
            return h('button', { class: pic ? 'card fuse has-pic' : 'card fuse', dataset: { rarity: 'fuse' }, onClick: () => pick(i) },
              pic,
              h('div', { class: 'meta' }, h('span', { text: fc.tag }), h('span', { class: fresh ? 'new-react' : '', text: fresh ? '새 반응!' : '합성' })),
              h('div', { class: 'name', text: fc.name }),
              gainChip(p, id),
              h('div', { class: 'fuse-sub', text: note ? `${fc.sub} · ${note}` : fc.sub }),
              fx ? h('div', { class: 'fuse-how', text: fx.how }) : null,
              h('div', { class: 'desc', text: fx ? fx.desc : fc.desc }),
            );
          }
          const def = getAugment(id);
          const n = p.stacks(id);
          const tags = def.tag ?? def.archetypes.map((a) => ARCHETYPE_LABEL[a]).join(' · ');
          const level = def.fallback ? '' : n === 0 ? 'NEW' : `Lv ${n} → ${n + 1}`;
          const body = p.body?.(id) ?? null;
          const pic = cardPic(p, id);
          const cls = pic ? 'card has-pic' : 'card';
          if (body) {
            return h('button', { class: cls, dataset: { rarity: def.rarity }, onClick: () => pick(i) },
              pic,
              h('div', { class: 'meta' }, h('span', { text: `합친 무기 · ${body.icons}` }), h('span', { text: '강화' })),
              h('div', { class: 'name', text: body.name }),
              gainChip(p, id),
              h('div', { class: 'fuse-sub', text: body.line }),
              h('div', { class: 'desc', text: n > 0 && def.levelDesc ? def.levelDesc(n + 1) : def.desc }),
            );
          }
          return h('button', { class: cls, dataset: { rarity: def.rarity }, onClick: () => pick(i) },
            pic,
            h('div', { class: 'meta' },
              h('span', { text: def.tag ? def.tag : `${def.evolution ? '진화 · ' : ''}${RARITY_LABEL[def.rarity]}${tags ? ` · ${tags}` : ''}` }),
              h('span', { text: level }),
            ),
            h('div', { class: 'name', text: def.name }),
            gainChip(p, id),
            p.note?.(id) ? h('div', { class: 'fuse-sub', text: p.note(id)! }) : null,
            // 그림이 있는 무기 카드: 무엇을 하는 무기인지 늘 적고, 레벨 업이면 이번에 오르는 것을 한 줄 더 (12-05 유저: "설명도 좀 잘 적어 줄 수 있게")
            pic && n > 0 && def.levelDesc
              ? h('div', { class: 'desc' }, def.desc, h('span', { class: 'lvup', text: def.levelDesc(n + 1) }))
              : h('div', { class: 'desc', text: n > 0 && def.levelDesc ? def.levelDesc(n + 1) : def.desc }),
          );
        }),
      ),
      h('button', {
        class: 'btn reroll',
        disabled: p.rerollsLeft <= 0,
        onClick: () => !locked && p.onReroll(),
      }, '리롤', h('small', { text: p.rerollsLeft > 0 ? `${p.rerollsLeft}회 남음` : '다 씀' })),
    ),
  );
}

/** 체감 (G): 카드 값 칩 (없으면 null) */
function gainChip(p: PickerProps, id: string): HTMLElement | null {
  const c = p.chip?.(id);
  return c ? h('div', { class: 'gain-chip', dataset: { tier: String(c.tier) }, text: c.text }) : null;
}

export interface WireProps {
  /** 가진 공격 무기 (얻은 순) */
  weapons: { id: string; lv: number }[];
  /** 지금 이음 [A, B] */
  wires: [string, string][];
  /** 이을 수 있나 */
  can(a: string, b: string): boolean;
  /** A 의 그 트리거에 이은 수 */
  trigCount(a: string, trig: WireTrig): number;
  /** 이은 B 의 트리거 */
  trigOf(b: string): WireTrig;
  /** 무기 그림 (없으면 이모지) */
  pic(id: string): string | null;
  onWire(a: string, b: string, trig: WireTrig): void;
  onBack(): void;
}

/**
 * 배선 테스트 잇기 화면: 보낼 무기 A → 받을 무기 B 를 차례로 누른다.
 * 무기마다 내보내는 순간 (A 일 때) · 열리는 모습 (B 일 때) 을 늘 보이고, 고르면 한 문장으로 무엇이 되는지
 */
export function wireScreen(p: WireProps): HTMLElement {
  let a: string | null = null;
  let b: string | null = null;
  let trig: WireTrig = 'hit';
  const free = (x: string, t: WireTrig) => p.trigCount(x, t) < WIRE_PORT.perTrig;
  const anyFree = (x: string) => WIRE_TRIGS.some((t) => free(x, t.k));
  const outText = (x: string, t: WireTrig) => (t === 'hit' ? wireOut(ARMS[x]) : WIRE_TRIGS.find((q) => q.k === t)!.say);
  const ic = (t: WireTrig) => WIRE_TRIGS.find((q) => q.k === t)!.ic;
  const name = (id: string) => `${ARMS[id].emoji} ${ARMS[id].name}`;
  const root = h('div', { class: 'overlay picker wire-screen' });
  const render = () => {
    const tiles = p.weapons.map(({ id, lv }) => {
      const asA = anyFree(id) && p.weapons.some((o) => p.can(id, o.id));
      const ok = a === null ? asA : id === a || p.can(a, id);
      const role = id === a ? 'a' : id === b ? 'b' : '';
      const src = p.pic(id);
      return h('button', {
        class: `wire-tile${role ? ` on-${role}` : ''}`,
        disabled: !ok,
        style: `--cat:${CATEGORY_COLOR[ARMS[id].cat]}`,
        onClick: () => {
          if (a === null) {
            a = id;
            trig = free(id, 'hit') ? 'hit' : WIRE_TRIGS.find((t) => free(id, t.k))!.k;
          } else if (id === a) {
            a = null;
            b = null;
          } else b = id === b ? null : id;
          render();
        },
      },
        src ? (() => { const img = h('img', { class: 'wire-pic' }); img.src = src; img.alt = ''; img.draggable = false; return img; })() : h('span', { class: 'wire-emoji', text: ARMS[id].emoji }),
        h('div', { class: 'wire-name', text: `${ARMS[id].name} · Lv${lv}` }),
        h('div', { class: 'wire-cat', text: CATEGORY_LABEL[ARMS[id].cat] ?? ARMS[id].cat }),
        h('div', { class: 'wire-out', text: `보냄 ▸ ${wireOut(ARMS[id])}` }),
        h('div', { class: 'wire-in', text: `받음 ◂ ${wireIn(ARMS[id])}` }),
        role ? h('span', { class: 'wire-badge', text: role.toUpperCase() }) : null,
      );
    });
    const step = a === null ? '① 보낼 무기 A 를 누르세요' : b === null ? '② 받을 무기 B 를 누르세요' : '③ 언제 보낼지 고르세요';
    const sentence = a && b
      ? `${name(a)}: ${ic(trig)} ${outText(a, trig).replace(' · ', ', ')}에서 → ${name(b)}: ${wireIn(ARMS[b])}`
      : a
        ? `${name(a)}: ${ic(trig)} ${outText(a, trig).replace(' · ', ', ')}에서 → ?`
        : '';
    // 언제 (트리거 셋): A 를 고르면 보임. 한 트리거에 셋까지
    const trigRow = a
      ? h('div', { class: 'wire-trigs' }, ...WIRE_TRIGS.map((t) => h('button', {
        class: `wire-trig${trig === t.k ? ' on' : ''}`,
        style: `--tc:${t.color}`,
        disabled: !free(a!, t.k),
        onClick: () => { trig = t.k; render(); },
      }, h('b', { text: t.ic }), ` ${t.name} `, h('small', { text: `${p.trigCount(a!, t.k)}/${WIRE_PORT.perTrig}` }))))
      : null;
    root.replaceChildren(
      h('div', { class: 'panel' },
        h('h2', { class: 'heading', text: '🔌 잇기' }),
        p.wires.length
          ? h('div', { class: 'wire-now' }, ...p.wires.map(([x, y]) => h('div', { text: `${name(x)} ${ic(p.trigOf(y))} → ${name(y)}` })))
          : h('div', { class: 'wire-now dim', text: '아직 이은 것 없음' }),
        h('div', { class: 'wire-step', text: step }),
        h('div', { class: 'wire-grid' }, ...tiles),
        trigRow,
        h('div', { class: 'wire-sentence', text: sentence }),
        h('div', { class: 'row' },
          h('button', { class: 'btn primary', disabled: !(a && b), onClick: () => a && b && p.onWire(a, b, trig), text: '잇기' }),
          h('button', { class: 'btn', onClick: p.onBack, text: '카드로' }),
        ),
      ),
    );
  };
  render();
  return root;
}

export interface PauseProps {
  onResume(): void;
  onQuit(): void;
  look: LookToggleProps;
}

export function pauseScreen(p: PauseProps): HTMLElement {
  return h('div', { class: 'overlay' },
    h('div', { class: 'panel' },
      h('h2', { class: 'heading', text: '일시정지' }),
      h('button', { class: 'btn primary', onClick: p.onResume, text: '계속' }),
      h('button', { class: 'btn', onClick: p.onQuit }, '포기', h('small', { text: '지금까지 보상은 받음' })),
      lookToggles(p.look),
    ),
  );
}

export interface ResultProps {
  summary: RunSummary;
  /** 반응 도감 (도파민 모드에서 합성했을 때): 이번 판 처음 본 반응 · 본 수 · 전체 */
  reacts?: { fresh: string[]; seen: number; total: number };
  onRetry(): void;
  onTitle(): void;
}

export function resultScreen(p: ResultProps): HTMLElement {
  const s = p.summary;
  const stat = (k: string, v: string) => [h('dt', { text: k }), h('dd', { text: v })];
  return h('div', { class: 'overlay' },
    h('div', { class: 'panel' },
      h('h2', { class: `heading result-${s.result}`, text: RESULT_TITLE[s.result] }),
      h('dl', { class: 'stats' },
        ...stat('웨이브', String(s.wave)),
        ...stat('처치', String(s.kills)),
        ...stat('최대 연쇄', String(s.maxChain)),
        ...stat('레벨', String(s.level)),
        ...(s.damageMult !== undefined ? stat('피해 배율', `×${s.damageMult.toFixed(2)}`) : []),
        ...stat('시간', fmtTime(s.durationSec)),
      ),
      // 도파민 모드: 무기별 피해 (합친 무기는 한 몸으로)
      p.reacts
        ? h('div', { class: 'center react-book', text: `반응 도감 ${p.reacts.seen} / ${p.reacts.total}${p.reacts.fresh.length ? ` · 새로 본 반응 ${p.reacts.fresh.join(', ')}` : ''}` })
        : null,
      (s.weaponDamage?.length ?? 0) > 0
        ? h('div', { class: 'wdmg' },
            h('div', { class: 'wdmg-title', text: '무기별 피해' }),
            ...s.weaponDamage!.map((r) => {
              const top = s.weaponDamage![0].dmg || 1;
              const total = s.weaponDamage!.reduce((t, x) => t + x.dmg, 0) || 1;
              return h('div', { class: 'wdmg-row' },
                h('span', { class: 'wdmg-name', text: `${r.icons} ${r.name}` }),
                h('span', { class: 'wdmg-bar' }, h('i', { style: `width:${Math.round((r.dmg / top) * 100)}%` })),
                h('span', { class: 'wdmg-pct', text: `${Math.round((r.dmg / total) * 100)}%` }),
              );
            }),
          )
        : null,
      s.picks.length > 0 &&
        h('div', { class: 'picks' }, ...s.picks.map((id) => h('span', { class: 'pick', dataset: { rarity: getAugment(id).rarity }, text: getAugment(id).name }))),
      h('div', { class: 'row' },
        h('button', { class: 'btn primary', onClick: p.onRetry, text: '다시' }),
        h('button', { class: 'btn', onClick: p.onTitle, text: '타이틀' }),
      ),
    ),
  );
}
