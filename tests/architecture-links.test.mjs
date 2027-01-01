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

test('Website links use the root catalog for English and fall back safely',()=>{
  const website = runInNewContext(js.slice(js.indexOf('function localizedWebsite('),js.indexOf('function inline('))+';localizedWebsite',{URL});
  const catalog={home:'https://prostostone.github.io/',home_en:'https://prostostone.github.io/en/',projects:[{urls:{ru:'https://prostostone.github.io/objections/',en:'https://prostostone.github.io/objections/en/'}},{urls:{ru:'https://prostostone.github.io/mapobjections/'}}]};
  assert.equal(website(catalog.home,'en',catalog),catalog.home_en);
  assert.equal(website('https://prostostone.github.io/objections/','en',catalog),'https://prostostone.github.io/objections/en/');
  assert.equal(website('https://prostostone.github.io/objections/','ru',catalog),'https://prostostone.github.io/objections/');
  assert.equal(website('https://prostostone.github.io/mapobjections/','en',catalog),'https://prostostone.github.io/mapobjections/');
  assert.equal(website(catalog.home,'en',null),catalog.home);
  assert.equal(website(catalog.home,'en',{...catalog,home_en:'https://other.example/'}),catalog.home);
});

const routeContext={URLSearchParams,ids:['start','materials','files','works','architecture'],lang:'en',current:'materials',renderVersion:1,location:{hash:'#lang=en&section=materials'},history:{state:{kept:true},replaceState(state,title,hash){this.replaces=(this.replaces||0)+1;routeContext.location.hash=hash;assert.equal(state,this.state)}},$:()=>({value:''})};
const routes=runInNewContext(js.slice(js.indexOf('function registryFilterParam('),js.indexOf('function applyRoute('))+';({readRoute,sectionHash,replaceRegistryFilters})',routeContext);
test('Registry URL carries exactly scoped filters and survives language changes',()=>{
  const query='Карта & model + # ß',filter='ProstoStone/yavlenie';
  for(const [section,name,value] of [['files','repository',filter],['materials','project','yavlenie'],['works','work','working-map']]){
    const en=routes.sectionHash(section,'en',{query,filter:value});
    const parsed=routes.readRoute(en);
    assert.equal(parsed.query,query);
    assert.equal(parsed.filter,value);
    assert.equal(new URLSearchParams(en.slice(1)).get(name),value);
    const ru=routes.sectionHash(section,'ru',parsed);
    assert.equal(routes.readRoute(ru).lang,'ru');
    assert.equal(routes.readRoute(ru).query,query);
    assert.equal(routes.readRoute(ru).filter,value);
  }
  assert.equal(routes.sectionHash('architecture','en',{query,filter}),'#lang=en&section=architecture');
  assert.equal(routes.sectionHash('works','ru',{}),'#lang=ru&section=works');
  assert.equal(routes.readRoute('#lang=en&section=materials').query,'');
  assert.equal(routes.readRoute('#lang=en&section=files').filter,'');
  assert.equal(routes.readRoute('#lang=en&section=unknown&q=abc&project=x').section,'start');
  assert.equal(routes.readRoute('#lang=en&section=works&q=abc&repository=x').filter,'');
  assert.equal(routes.readRoute('#lang=en&section=works').filter,'');
});
test('Filter edits replace only the active route, without a new history entry',()=>{
  routes.replaceRegistryFilters('materials',{query:'a',filter:'yavlenie'},1);
  assert.equal(routeContext.history.replaces,1);
  assert.equal(routeContext.location.hash,'#lang=en&section=materials&q=a&project=yavlenie');
  routes.replaceRegistryFilters('materials',{query:'a',filter:'yavlenie'},1);
  routes.replaceRegistryFilters('materials',{query:'b',filter:'yavlenie'},0);
  routes.replaceRegistryFilters('files',{query:'b',filter:'yavlenie'},1);
  assert.equal(routeContext.history.replaces,1);
  routes.replaceRegistryFilters('materials',{query:'',filter:''},1);
  assert.equal(routeContext.location.hash,'#lang=en&section=materials');
  assert.equal(routeContext.history.replaces,2);
});
test('Registry controls restore recognized filters and safely fall back for obsolete ones',()=>{
  const ui=read('registry-ui.js');
  const state=runInNewContext(ui.slice(0,ui.indexOf('async function renderRegistry('))+';({restoreRegistryFilters,selectedRegistryFilters})',{});
  const input={value:''},select={value:'',options:[{value:''},{value:'ProstoStone/yavlenie'}]};
  state.restoreRegistryFilters(input,select,{query:'вопрос & test',filter:'ProstoStone/yavlenie'});
  assert.equal(state.selectedRegistryFilters(input,select).query,'вопрос & test');
  assert.equal(state.selectedRegistryFilters(input,select).filter,'ProstoStone/yavlenie');
  state.restoreRegistryFilters(input,select,{query:'',filter:'obsolete'});
  assert.equal(input.value,'');
  assert.equal(select.value,'');
});

function registryDOM(tag,textContent=''){
  return {tag,textContent,children:[],value:'',style:{},
    get options(){return this.children},get childNodes(){return this.children},
    append(...items){this.children.push(...items)},replaceChildren(...items){this.children=items},
    setAttribute(){}};
}
const registryUI=runInNewContext(read('registry-ui.js')+';({renderRegistry,renderMaterials})',{
  document:{createTextNode:text=>registryDOM('text',text)},URL
});
const findTag=(root,tag)=>root.tag===tag?root:root.children.filter(x=>typeof x==='object').map(x=>findTag(x,tag)).find(Boolean);
const findClass=(root,cls)=>root.className===cls?root:root.children.filter(x=>typeof x==='object').map(x=>findClass(x,cls)).find(Boolean);
const registryLink=(url,title)=>Object.assign(registryDOM('a',title),{href:url});
for(const lang of ['en','ru']) test('Registry entry restores actual result lists and emits filter edits: '+lang,async()=>{
  const materials=[
    {project:'yavlenie',id:'weightlessness',editions:{ru:{path:'content/weightlessness.md',github_url:'https://example.org/source'},en:{path:'content/en/weightlessness.md',github_url:'https://example.org/en/source'}}},
    {project:'yavlenie',id:'mistakes',editions:{ru:{path:'content/mistakes.md',github_url:'https://example.org/other'}}},
    {project:'second-reading',id:'weightlessness',editions:{ru:{path:'other.md',github_url:'https://example.org/another'}}}
  ];
  const files=[
    {repository:'ProstoStone/yavlenie',path:'content/weightlessness.md'},
    {repository:'ProstoStone/yavlenie',path:'content/en/weightlessness.md'},
    {repository:'ProstoStone/yavlenie',path:'content/mistakes.md'},
    {repository:'ProstoStone/second-reading',path:'weightlessness.md'}
  ];
  for(const kind of ['materials','files']){
    const root=registryDOM('main'),saved=[],filter=kind==='materials'?'yavlenie':'ProstoStone/yavlenie';
    const load=async()=>JSON.stringify(kind==='materials'?{materials}:{files});
    const state={query:'weightlessness',filter};
    const save=state=>saved.push(state);
    if(kind==='materials')await registryUI.renderMaterials(root,lang,load,registryDOM,registryLink,state,save);
    else await registryUI.renderRegistry(root,kind,lang,load,registryDOM,registryLink,state,save);
    const input=findTag(root,'input'),select=findTag(root,'select'),list=findClass(root,'registry-list');
    assert.equal(input.value,'weightlessness');
    assert.equal(select.value,filter);
    assert.equal(list.children.length,kind==='materials'?1:2);
    assert.equal(saved.length,0);
    input.value='mistakes';input.oninput();
    assert.equal(list.children.length,1);
    assert.equal(saved[0].query,'mistakes');
    assert.equal(saved[0].filter,filter);
    select.value='';select.onchange();
    assert.equal(saved[1].filter,'');
  }
});

for(const lang of ['en','ru']) test('Work filters use stable IDs and local labels in plan and fallback: '+lang,async()=>{
  const works=[
    {id:'working-map',en:'Working Map',ru:'Рабочая карта',representations:[
      {path:'working_map_ru.html',repository:'ProstoStone/Monophenomenalism',language:'ru'},
      {path:'working_map_en.html',repository:'ProstoStone/Monophenomenalism',language:'en'}]},
    {id:'monophenomenalism',en:'Monophenomenalism',ru:'Монофеноменализм',representations:[
      {path:'monophenomenalism_en.html',repository:'ProstoStone/Monophenomenalism',language:'en'}]}
  ];
  for(const fallback of [false,true]){
    const root=registryDOM('main'),saved=[];
    const load=async path=>{
      if(fallback&&path.endsWith('work-update-plans.json'))throw Error('Missing snapshot');
      return JSON.stringify({works});
    };
    await registryUI.renderRegistry(root,'works',lang,load,registryDOM,registryLink,{query:'en.html',filter:'working-map'},state=>saved.push(state));
    const input=findTag(root,'input'),select=findTag(root,'select'),list=findClass(root,'registry-list');
    assert.equal(input.value,'en.html');
    assert.equal(select.value,'working-map');
    assert.equal(select.options[1].textContent,works[0][lang]);
    assert.deepEqual(select.options.map(o=>o.value),['','working-map','monophenomenalism']);
    assert.equal(list.children.length,1);
    assert.equal(saved.length,0);
    input.value='';input.oninput();
    assert.equal(list.children.length,2);
    assert.equal(saved[0].query,'');
    assert.equal(saved[0].filter,'working-map');
    select.value='';select.onchange();
    assert.equal(list.children.length,3);
    assert.equal(saved[1].filter,'');
    const invalid=registryDOM('main');
    await registryUI.renderRegistry(invalid,'works',lang,load,registryDOM,registryLink,{query:'',filter:'obsolete'});
    assert.equal(findTag(invalid,'select').value,'');
    assert.equal(findClass(invalid,'registry-list').children.length,3);
  }
});

test('Criticism material links canonical article and exact shared source anchor', async()=>{
  const root=registryDOM('main'),origin='https://prostostone.github.io/objections/';
  const sources={'objections:ru':{public_url:origin+'corpus.html'},'objections:en':{public_url:origin+'en/corpus.html'}};
  const editions=Object.fromEntries(['ru','en'].map(lang=>{
    const prefix=lang==='en'?'en/':'';
    return [lang,{path:prefix+'cr-001.html',public_url:origin+prefix+'cr-001.html',
      source_id:'objections:'+lang,source_anchor:'cr-001',github_url:'https://example.org/generated'}];
  }));
  const load=async()=>JSON.stringify({sources,materials:[{project:'objections',id:'objections:cr-001',editions}]});
  await registryUI.renderMaterials(root,'en',load,registryDOM,registryLink,{query:'',filter:'objections'});
  const result=findClass(root,'registry-list').children[0].children[1].children;
  assert.deepEqual(result.filter(x=>x.tag==='a').map(x=>x.href),[
    origin+'cr-001.html',origin+'corpus.html#cr-001',origin+'en/cr-001.html',origin+'en/corpus.html#cr-001'
  ]);
});

function menuHarness() {
  const handlers={}, navCalls=[], focused=[];
  const elements=Object.fromEntries(['menu','side','q'].map(id=>[id,{
    open:false,attrs:{},focus(){focused.push(id)},setAttribute(k,v){this.attrs[k]=v},
    contains(target){return target===this},
  }]));
  elements.side.classList={
    contains:()=>elements.side.open,
    toggle:(name,value)=>elements.side.open=value,
  };
  const context={
    $:id=>elements[id], lang:'ru', matchMedia:()=>({matches:true}),
    navigate:(...args)=>navCalls.push(args),
    document:{addEventListener(name,fn){handlers[name]=fn}},
  };
  const helpers=js.slice(js.indexOf('function setMobileMenu('),js.indexOf('function navigate('));
  const setup=js.slice(js.indexOf("$('menu').onclick="),js.indexOf("$('q').oninput="));
  const {sectionClick}=runInNewContext(helpers+setup+';({sectionClick})',context);
  const event=(props={})=>({button:0,detail:0,preventDefault(){this.prevented=true},
    stopPropagation(){this.stopped=true},...props});
  return {handlers,navCalls,focused,elements,context,sectionClick,event};
}
test('Keyboard opening exposes the search; Escape closes and restores menu focus',()=>{
  const {elements,focused,handlers,event}=menuHarness();
  elements.menu.onclick(event());
  assert.equal(elements.side.open,true);
  assert.equal(elements.menu.attrs['aria-expanded'],'true');
  assert.deepEqual(focused,['q']);
  const escape=event({key:'Escape'});handlers.keydown(escape);
  assert.equal(escape.prevented,true);
  assert.equal(elements.side.open,false);
  assert.equal(elements.menu.attrs['aria-expanded'],'false');
  assert.deepEqual(focused,['q','menu']);
  const closed=event({key:'Escape'});handlers.keydown(closed);
  assert.equal(closed.prevented,undefined);
});
test('Pointer opening and dismissal retain their behavior without moving focus',()=>{
  const {elements,focused,handlers,event,context}=menuHarness();
  elements.menu.onclick(event({detail:1}));
  assert.deepEqual(focused,[]);
  handlers.click(event({target:elements.side}));
  assert.equal(elements.side.open,true);
  const outside=event({target:{}});handlers.click(outside);
  assert.equal(outside.prevented,true);
  assert.equal(outside.stopped,true);
  assert.equal(elements.side.open,false);
  elements.menu.onclick(event({detail:1}));
  context.matchMedia=()=>({matches:false});
  handlers.keydown(event({key:'Escape'}));
  assert.equal(elements.side.open,true);
  assert.deepEqual(focused,[]);
});
for(const lang of ['ru','en'])test('Keyboard section links request heading focus; pointer and modified links are preserved: '+lang,()=>{
  const {navCalls,context,sectionClick,event}=menuHarness();
  context.lang=lang;
  const keyboard=event();sectionClick(keyboard,'materials');
  assert.equal(keyboard.prevented,true);
  const pointer=event({detail:1});sectionClick(pointer,'works');
  assert.equal(pointer.prevented,true);
  const modified=event({ctrlKey:true});sectionClick(modified,'files');
  assert.equal(modified.prevented,undefined);
  assert.deepEqual(navCalls,[['materials',lang,true],['works',lang,false]]);
});

test('Private statistics entry is bilingual and contains only a protected link',()=>{
  const build=runInNewContext(js.slice(js.indexOf('function statisticsLink('),js.indexOf('function localizedWebsite('))+';statisticsLink',{link:(url,title)=>({href:url,textContent:title})});
  for(const [lang,label] of [['ru','Статистика'],['en','Statistics']]){
    const a=build(lang);assert.equal(a.textContent,label);assert.equal(a.href,'https://ecosystem-statistics.starryadage.chatgpt.site/');assert.equal(a.target,'_self');assert.equal(a.rel,'nofollow noreferrer');assert.equal(a.id,'private-statistics');
  }
  assert.match(js,/append\(statisticsLink\(lang\)\)/);
  assert.ok(!html.includes('siwc_bypass_bearer_token'));
});
