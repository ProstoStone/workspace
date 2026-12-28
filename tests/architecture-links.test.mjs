import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
const read = path => readFileSync(new URL('../' + path, import.meta.url), 'utf8');
const html = read('index.html');
const js = [...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)]
  .map(([, body]) => body)
  .find(body => body.includes('function markdown('));
assert.ok(js, 'Markdown renderer script not found');
const make = (tag, textContent = '') => ({ tag, textContent, children: [],
  append(...items) { this.children.push(...items); }
});
const document = { createElement: make, createTextNode: s => make('text', s) };
const markdown = runInNewContext(js.slice(js.indexOf('function node('), js.indexOf('async function render('))+';markdown', { document, current: 'architecture' });
const links = root => root.children.flatMap(n=>n.children).filter(el=>el.tag==='a').map(el=>[el.href,el.textContent]);
for (const lang of ['en','ru']) test('Each quoted architecture URL remains distinct: '+lang,()=>{
  const text = read('docs/'+lang+'/architecture.md');
  const expected = text.split('\n').filter(l=>/^[\w_]+: \{/.test(l))
    .flatMap(l=>Object.values(JSON.parse(l.slice(l.indexOf('{')))))
    .filter(x=>typeof x==='string'&&x.startsWith('https://'));
  assert.ok(expected.length>=20);
  const root = make('main');
  markdown(text,root);
  const rendered = links(root).map(([url])=>url);
  for(const u of expected) assert.ok(rendered.includes(u),u);
  assert.ok(rendered.every(u=>!/["{}]/.test(u)));
});
test('Direct, prose and relative Markdown links remain usable',()=>{
  const root = make('main');
  markdown('[Agent instructions](AGENTS.md). https://example.org/RU. See (https://example.org/EN).',root);
  assert.deepEqual(links(root),[['AGENTS.md','Agent instructions'],['https://example.org/RU','https://example.org/RU'],['https://example.org/EN','https://example.org/EN']]);
});
