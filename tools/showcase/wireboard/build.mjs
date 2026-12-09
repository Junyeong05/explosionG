// 배선판 시안 (wire-board): node tools/showcase/wireboard/build.mjs
//   docs/showcase/wire-board.html  그대로 여는 완전한 HTML
//   dist-showcase/wire-board.html  Artifact 로 올리는 판 (doctype·head·body 없이 내용만)
import { execSync } from 'node:child_process';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';

const data = execSync('npx tsx tools/showcase/wireboard/data.ts', { encoding: 'utf8', maxBuffer: 64 << 20 });
const tpl = readFileSync('tools/showcase/wireboard/page.html', 'utf8').replace('/*__DATA__*/[]', () => data.replace(/<\/script/gi, '<\/script'));
mkdirSync('docs/showcase', { recursive: true });
writeFileSync('docs/showcase/wire-board.html', tpl);
const part = (tag) => new RegExp(`<!--${tag}-->([\\s\\S]*?)<!--/${tag}-->`).exec(tpl)[1].trim();
mkdirSync('dist-showcase', { recursive: true });
writeFileSync('dist-showcase/wire-board.html', `${part('PAGE')}\n${part('BODY')}\n`);
console.log(`docs/showcase/wire-board.html (${Math.round(tpl.length / 1024)} KB) · dist-showcase/wire-board.html`);
