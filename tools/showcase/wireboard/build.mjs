// 배선판 시안 (wire-board) · 배선 파이프라인 시안 (wire-pipe) · 포트 트리 구상 (wire-tree): node tools/showcase/wireboard/build.mjs [board|pipe|tree|forms]
//   docs/showcase/<이름>.html  그대로 여는 완전한 HTML
//   dist-showcase/<이름>.html  Artifact 로 올리는 판 (doctype·head·body 없이 내용만)
import { execSync } from 'node:child_process';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';

const which = process.argv[2] ?? 'board';
const [src, name] = which === 'pipe' ? ['pipe.html', 'wire-pipe'] : which === 'tree' ? ['tree.html', 'wire-tree'] : which === 'forms' ? ['forms.html', 'wire-forms'] : ['page.html', 'wire-board'];
const data = execSync('npx tsx tools/showcase/wireboard/data.ts', { encoding: 'utf8', maxBuffer: 64 << 20 });
const tpl = readFileSync(`tools/showcase/wireboard/${src}`, 'utf8').replace('/*__DATA__*/[]', () => data.replace(/<\/script/gi, '<\/script'));
mkdirSync('docs/showcase', { recursive: true });
writeFileSync(`docs/showcase/${name}.html`, tpl);
const part = (tag) => new RegExp(`<!--${tag}-->([\\s\\S]*?)<!--/${tag}-->`).exec(tpl)[1].trim();
mkdirSync('dist-showcase', { recursive: true });
writeFileSync(`dist-showcase/${name}.html`, `${part('PAGE')}\n${part('BODY')}\n`);
console.log(`docs/showcase/${name}.html (${Math.round(tpl.length / 1024)} KB) · dist-showcase/${name}.html`);
