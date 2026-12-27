import { ARMS } from '../../../src/data/chaos';
import { FIXED_DT } from '../../../src/data/balance';
import { Haptics } from '../../../src/feedback/Haptics';
import { Sfx } from '../../../src/feedback/Sfx';
import { Renderer } from '../../../src/render/Renderer';
import { C11_CARDS } from '../../../src/render/art/c11cards';
import { c11Theme } from '../../../src/render/art/c11Theme';
import type { Command } from '../../../src/sim/types';
import type { World } from '../../../src/sim/World';
import { LANES, MODES, makeTapWorld, stepTapWorld } from './tap-scene';

/**
 * 탭 미리보기 (12-27 유저 "탭 미리보기 만들기"): 직접 눌러 보는 판 하나. 위에서 탭 방식 넷 (지금 · 톡톡 · 모아서 · 집중) 을 바꾸고,
 * 아래에서 탭에 이은 무기를 자리 바꾸기로 바꾼다. 게임 규칙 · 그림 그대로 (RunConfig.tap · wire), 레벨 업 카드만 뺌.
 */
const page = {
  name: '탭 미리보기',
  search: '게임 판을 직접 눌러 싸우며 탭 방식 넷 (지금, 톡톡, 모아서 한 방, 집중) 을 비교하는 미리보기. 위 단추로 방식을 바꾸고, 탭에 이은 무기 여섯의 자리를 서로 바꾸고, 방식마다 버틴 초를 기록한다. 어두운 돌바닥 위 세로 화면 디펜스 게임.',
};

const css = `
main { max-width:980px; word-break:keep-all }
.play { display:grid; grid-template-columns:minmax(0, 1.25fr) minmax(260px, 1fr); gap:20px 24px; align-items:start }
.stage { position:relative }
.stage canvas { display:block; width:100%; aspect-ratio:360 / 640; max-height:calc(100svh - 150px); margin:0 auto; border-radius:12px; background:var(--stage); cursor:crosshair; touch-action:none; -webkit-user-select:none; user-select:none; -webkit-tap-highlight-color:transparent }
.modes { display:grid; grid-template-columns:repeat(4, minmax(0, 1fr)); gap:6px; margin:10px 0 }
.modes button, .btn { min-height:44px; border:1px solid var(--line); background:var(--card); color:var(--fg); border-radius:10px; padding:6px; font:inherit; font-weight:600; font-size:14px; cursor:pointer; line-height:1.25 }
.modes button[aria-pressed="true"] { background:var(--accent); border-color:var(--accent); color:#fff }
button:focus-visible { outline:2px solid var(--accent); outline-offset:2px }
.end { position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:8px; padding:20px; text-align:center; background:rgba(11, 13, 20, .78); color:#f3efe2; border-radius:12px; border:0; width:100%; font:inherit; cursor:pointer }
.end[hidden] { display:none }
.end b { font-size:30px; line-height:1.1 }
.end span { font-size:15px; max-width:26ch }
.end i { font-style:normal; margin-top:10px; background:#f3efe2; color:#1b1c18; border-radius:10px; padding:10px 22px; font-weight:700 }
.side { padding-top:2px }
.side h2 { border:0; margin:0 0 6px; padding:0; font-size:18px }
.side section { margin-bottom:22px }
.side p { margin:0; font-size:15px }
.side .ask { font-size:22px; font-weight:700; line-height:1.2; margin-bottom:4px }
.lane { display:grid; grid-template-columns:auto 1fr auto 1fr; gap:6px; align-items:center; margin-top:6px; color:var(--mute); font-size:13px }
.slot { display:flex; align-items:center; gap:8px; min-height:52px; border:1px solid var(--line); background:var(--card); color:var(--fg); border-radius:10px; padding:4px 8px; font:inherit; font-size:14px; font-weight:600; text-align:left; cursor:pointer }
.slot img { width:40px; height:40px; object-fit:contain; flex:none }
.slot[aria-pressed="true"] { border-color:var(--accent); box-shadow:inset 0 0 0 1px var(--accent) }
.best { display:grid; grid-template-columns:auto 1fr auto; gap:6px 10px; align-items:center; font-size:14px; font-variant-numeric:tabular-nums }
.best div { height:10px; border-radius:5px; background:var(--line); overflow:hidden }
.best div i { display:block; height:100%; background:var(--accent) }
.hint { color:var(--mute); font-size:13px !important; margin-top:6px !important }
@media (max-width:640px) { .play { grid-template-columns:minmax(0, 1fr) } main { padding-block:12px 40px } h1 { font-size:20px } .modes button { font-size:13px; padding:4px 2px } }
`;

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls = '', text = ''): HTMLElementTagNameMap[K] => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text) e.textContent = text;
  return e;
};

const main = document.querySelector('main')!;
document.head.append(el('style', '', css));
const canvas = el('canvas');
canvas.setAttribute('aria-label', '게임 판. 눌러서 싸운다');
const end = el('button', 'end');
const stage = el('div', 'stage');
stage.append(canvas, end);
const modes = el('div', 'modes');
const left = el('div');
left.append(el('h1', '', page.name), modes, stage);
const side = el('div', 'side');
const play = el('div', 'play');
play.append(left, side);
main.append(play);

const ask = el('p', 'ask');
const how = el('p');
const about = el('section');
about.append(ask, how);
const lanesBox = el('section');
const bestBox = el('section');
const sound = el('button', 'btn', '소리 켜기');
sound.style.paddingInline = '16px';
side.append(about, lanesBox, bestBox, sound);

const pics = new Map(C11_CARDS.map((c) => [c.id, c.src]));
const lanes: [string, string][] = LANES.map((l) => [l[0], l[1]]);
let picked: { lane: number; i: 0 | 1 } | null = null;
let mode = 2;
let seed = 1;
let world: World | null = null;
let running = false;
let cmds: Command[] = [];
let acc = 0;
let sfx: Sfx | null = null;
const haptics = new Haptics();
const best = MODES.map(() => 0);

const r = new Renderer(canvas, () => ({ w: canvas.clientWidth || 360, h: canvas.clientHeight || 640 }));

/** 새 판: 방식 · 이음을 바꾸면 처음부터. 같은 씨앗이라 적이 똑같이 나온다 */
function reset(start: boolean): void {
  world = makeTapWorld(MODES[mode].mode, lanes, seed);
  r.reset();
  r.srcColors = true;
  r.flat = true;
  r.toon = true;
  r.hpBars = true;
  r.theme = c11Theme('full');
  r.cdLook = 'rim';
  r.motif = true;
  r.wireLook = 'arc';
  cmds = [];
  acc = 0;
  running = start;
  end.hidden = start;
  if (!start) cover(MODES[mode].name, MODES[mode].how, '시작');
}

function cover(title: string, text: string, btn: string): void {
  end.replaceChildren(el('b', '', title), el('span', '', text), el('i', '', btn));
  end.hidden = false;
}

function renderSide(): void {
  modes.replaceChildren(...MODES.map((m, i) => {
    const b = el('button', '', m.name);
    b.setAttribute('aria-pressed', String(i === mode));
    b.onclick = () => {
      mode = i;
      renderSide();
      reset(true);
    };
    return b;
  }));
  ask.textContent = MODES[mode].ask;
  how.textContent = MODES[mode].how;

  lanesBox.replaceChildren(el('h2', '', '탭에 이은 무기'), ...lanes.map((l, li) => {
    const row = el('div', 'lane');
    const slot = (i: 0 | 1) => {
      const b = el('button', 'slot');
      const img = el('img');
      img.src = pics.get(l[i]) ?? '';
      img.alt = '';
      b.append(img, ARMS[l[i]].name);
      b.setAttribute('aria-pressed', String(picked?.lane === li && picked.i === i));
      b.onclick = () => {
        if (!picked) picked = { lane: li, i };
        else {
          const a = lanes[picked.lane][picked.i];
          const same = picked.lane === li && picked.i === i;
          lanes[picked.lane][picked.i] = lanes[li][i];
          lanes[li][i] = a;
          picked = null;
          if (!same) reset(true);
        }
        renderSide();
      };
      return b;
    };
    row.append(el('span', '', '탭 →'), slot(0), el('span', '', '→'), slot(1));
    return row;
  }), el('p', 'hint', picked ? '바꿀 자리를 하나 더 누르세요.' : '두 자리를 차례로 누르면 서로 바뀝니다. 왼쪽 셋이 탭한 자리에 바로 나오고, 그 무기가 맞히면 오른쪽이 이어서 나옵니다.'));

  const top = Math.max(60, ...best);
  const grid = el('div', 'best');
  MODES.forEach((m, i) => {
    const bar = el('div');
    const f = el('i');
    f.style.width = `${(100 * best[i]) / top}%`;
    bar.append(f);
    grid.append(el('span', '', m.name), bar, el('span', '', best[i] ? `${best[i]}초` : '아직'));
  });
  bestBox.replaceChildren(el('h2', '', '최고 기록'), grid);
}

canvas.addEventListener('pointerdown', (e) => {
  if (!running) return;
  e.preventDefault();
  const p = r.toLogical(e.clientX, e.clientY);
  cmds.push({ t: 'press', x: p.x, y: p.y }, { t: 'release', x: p.x, y: p.y });
});
end.onclick = () => reset(true);
sound.onclick = () => {
  if (!sfx) sfx = new Sfx();
  else sfx.enabled = !sfx.enabled;
  if (sfx.enabled) sfx.unlock();
  sound.textContent = sfx.enabled ? '소리 끄기' : '소리 켜기';
};
new ResizeObserver(() => r.resize()).observe(canvas);

function step(w: World): void {
  stepTapWorld(w, cmds);
  cmds = [];
  const ev = w.drainEvents();
  if (ev.length) {
    r.consume(ev);
    haptics.consume(ev);
    sfx?.consume(ev);
  }
  const heavy = r.punchTakeHeavy();
  if (ev.length) sfx?.punch(ev, heavy, r.punchActive);
  haptics.punch(heavy);
  if (w.phase !== 'ended') return;
  running = false;
  const sec = Math.round(w.time);
  best[mode] = Math.max(best[mode], sec);
  renderSide();
  cover(`${sec}초 버팀`, `${MODES[mode].name} · 처치 ${w.kills}`, '다시');
}

let last = performance.now();
function tick(now: number): void {
  const dt = Math.min(0.1, Math.max(0, (now - last) / 1000));
  last = now;
  const w = world;
  if (w) {
    const stop = running ? r.punchStop(dt) * r.tensionStop(dt) : 0;
    acc += dt * stop;
    for (let n = 0; running && acc >= FIXED_DT; n++) {
      if (n === 6) {
        acc = 0;
        break;
      }
      step(w);
      acc -= FIXED_DT;
    }
    r.draw(w, dt * stop);
    const tz = r.tensionTake();
    sfx?.tension(tz, r.tensionActive);
  }
  requestAnimationFrame(tick);
}
document.addEventListener('visibilitychange', () => (last = performance.now()));
renderSide();
reset(false);
requestAnimationFrame(tick);
// 확인용 (tools/meeting · Playwright)
(window as unknown as { __tap: unknown }).__tap = { get world() { return world; }, r };
