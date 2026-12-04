#!/usr/bin/env node
// 로컬(내 컴퓨터)에서 처음 한 번: 의존성 설치 → 타입 검사 → 테스트, 원하면 디자인 브랜치를 옆 폴더로.
//   node tools/setup-local.mjs            설치 + 검사
//   node tools/setup-local.mjs --design   + 디자인 브랜치를 옆 폴더 <이 폴더 이름>-design 에 (git worktree)
//   node tools/setup-local.mjs --quick    설치만 (검사 건너뜀)
// 정리: docs/local-setup.md
import { execSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { basename, dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const GAME = 'claude/adoring-sagan-qq9qvc';
const DESIGN = 'claude/happy-rubin-9wl2lw';
const args = new Set(process.argv.slice(2));

const run = (cmd, opts = {}) => execSync(cmd, { cwd: ROOT, stdio: 'inherit', ...opts });
const out = (cmd) => {
  try { return execSync(cmd, { cwd: ROOT, stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim(); } catch { return ''; }
};
const step = (s) => console.log(`\n▶ ${s}`);

const major = Number(process.versions.node.split('.')[0]);
if (major < 20) {
  console.error(`Node ${process.versions.node} 은 너무 낮다. 20 이상 (CI 는 22): https://nodejs.org`);
  process.exit(1);
}
console.log(`Node ${process.versions.node} · 폴더 ${ROOT}`);

const branch = out('git rev-parse --abbrev-ref HEAD');
if (branch) {
  console.log(`지금 브랜치: ${branch}`);
  if (branch !== GAME && branch !== DESIGN) {
    console.log(`  (게임 작업 브랜치는 ${GAME}: git switch ${GAME})`);
  }
}

step('의존성 설치 (npm ci)');
run('npm ci');

if (!args.has('--quick')) {
  step('타입 검사');
  run('npm run typecheck');
  step('테스트');
  run('npm test');
}

if (args.has('--design')) {
  const dest = resolve(ROOT, '..', `${basename(ROOT)}-design`);
  step(`디자인 브랜치 → ${dest}`);
  if (existsSync(dest)) {
    console.log('  이미 있음, 건너뜀');
  } else {
    run(`git fetch origin ${DESIGN}`);
    const local = out(`git rev-parse --verify --quiet refs/heads/${DESIGN}`);
    run(local
      ? `git worktree add "${dest}" ${DESIGN}`
      : `git worktree add -b ${DESIGN} "${dest}" origin/${DESIGN}`);
    run(`git -C "${dest}" branch --set-upstream-to=origin/${DESIGN}`);
  }
}

let pw = false;
try { await import('playwright'); pw = true; } catch { /* 선택 */ }

console.log(`
✔ 준비 끝
  게임 띄우기      npm run dev          (주소는 터미널에 나옴, 폰도 같은 와이파이면 Network 주소로)
  플레이 빌드      npm run play         → docs/play/index.html 을 브라우저로 열기
  미리보기 페이지  npm run showcase -- <이름>  → docs/showcase/<이름>.html
  테스트           npm test
  Playwright       ${pw ? '있음' : '없음 (화면 점검 도구용, 선택: npm i --no-save playwright && npx playwright install chromium)'}
  포털 보고        portalShare 를 옆 폴더에: git clone https://github.com/Junyeong05/portalShare.git ${join('..', 'portalShare')}
`);
