function restoreRegistryFilters(input,select,filters){
 input.value=filters.query||'';
 select.value=Array.from(select.options).some(o=>o.value===filters.filter)?filters.filter:'';
}
function selectedRegistryFilters(input,select){return {query:input.value,filter:select.value}}

async function renderRegistry(root, kind, lang, load, node, link, filters={}, saveFilters=()=>{}) {
 const ru=lang==='ru', tr=(a,b)=>ru?a:b;
 const read=async p=>JSON.parse(await load(p));
 const source=kind==='files'?'registry/files.json':'registry/work-update-plans.json';
 const data=await read(source).catch(()=>null);
 const stamp=kind==='files'?data?.scanned_at:data?.inventory_scanned_at;
 root.append(node('h1',kind==='files'?tr('Реестр файлов','File inventory'):tr('Произведения и планы обновления','Works and update plans')));
 root.append(node('p',stamp?tr('Снимок: ','Snapshot: ')+new Date(stamp).toLocaleString(ru?'ru-RU':'en-GB',{dateStyle:'medium',timeStyle:'short',timeZone:'UTC'})+' UTC':tr('Автоматический снимок пока недоступен.','Automated snapshot is not yet available.')));
 const jsonLink=data?link(source,tr('Скачать JSON','Download JSON')):null; if(jsonLink)jsonLink.download='';
 if(kind==='files'&&!data)return;
 const fallback=kind==='works'&&!data?await read('registry/works.json'):null;
 if(fallback)root.append(node('p',tr('Показаны непроверенные ручные записи; остальные форматы и связанные проекты добавляются при успешной сверке.','Unverified curated entries; other formats and related projects are added on successful reconciliation.')),link('registry/works.json','JSON'));
 const rows=kind==='files'?data.files:(data||fallback).works.flatMap(w=>w.representations.map(f=>({...f,work:w[lang],workId:w.id})));
 const input=node('input','');input.type='search';input.placeholder=tr('Поиск по файлам и названиям','Search paths and titles');input.setAttribute('aria-label',input.placeholder);
 const select=node('select','');select.setAttribute('aria-label',tr('Репозиторий или произведение','Repository or work'));const field=kind==='files'?'repository':'workId';const options=new Map([['',tr('Все','All')]]);for(const row of rows)options.set(row[field],kind==='files'?row.repository:row.work);for(const [v,label] of options){const o=node('option',label);o.value=v;select.append(o)}
 const status=node('p',''), list=node('div',''), more=node('button',tr('Показать ещё','Show more'));let limit=100;
 let relations=null;
 const key=f=>f.repository+'/'+f.path;
 function draw(){const q=input.value.trim().toLowerCase();const found=rows.filter(f=>
 (!relations||relations.has(key(f)))&&(!select.value||f[field]===select.value)&&[f.path,f.repository,f.work,f.language,f.role,f.format,f.inventory_status,...(relations?.get(key(f))||[]).map(r=>r.title+" "+r.path)].join(' ').toLowerCase().includes(q));status.textContent=tr('Найдено: ','Matches: ')+found.length;list.replaceChildren();for(const f of found.slice(0,limit)){const box=node('div','');box.className='registry-row';const url=f.github_url||f.file?.github_url;box.append(url?link(url,f.path):node('strong',f.path),node('p',[f.repository,f.work,f.language,f.format,f.role,f.inventory_status|| (kind==='works'?'unverified':''),f.action].filter(Boolean).join(' · ')));if(f.url)box.append(link(f.url,tr('Публичная версия','Public version')));if(f.publication_kind==='generated'){const states={reachable:tr('доступна','reachable'),not_published:tr('не опубликована','not published'),unverified:tr('не проверена','unverified')};box.append(node('p',(f.format==='html'?tr('Генерируемая страница. Публикация: ','Generated page. Publication: '):tr('Генерируемый файл. Публикация: ','Generated file. Publication: '))+(states[f.publication_status]||states.unverified)+(f.publication_http_status?' (HTTP '+f.publication_http_status+')':'')));const details=node('details','');details.append(node('summary',tr('Исходные файлы и сборка','Source files and build')));for(const [records,paths] of [[f.source_files,f.source_paths],[f.generator_files,f.generator_paths]]){for(const r of records|| (paths||[]).map(path=>({path}))){const line=node('p','');line.append(r.file?.github_url?link(r.file.github_url,r.path):node('span',r.path));if(records&&!r.file)line.append(document.createTextNode(tr(' - не найден',' - missing')));details.append(line)}}box.append(details)}if(relations){
   const details=node('details',''), edges=relations.get(key(f));
   details.style.gridColumn='1 / -1';
   details.append(node('summary',tr('Связи','Connections')+' ('+edges.length+')'));
   for(const edge of edges){
     const line=node('p','');
     line.append(edge.title+' · ',link(edge.url,edge.path));
     details.append(line);
   }
   box.append(details);
 }
 list.append(box)}more.hidden=found.length<=limit}
 restoreRegistryFilters(input,select,filters);
 input.oninput=select.onchange=()=>{saveFilters(selectedRegistryFilters(input,select));limit=100;draw()};more.onclick=()=>{limit+=100;draw()};const toolbar=node('div','');toolbar.className='registry-toolbar';toolbar.append(input,select);if(jsonLink)toolbar.append(jsonLink);status.className='registry-count';list.className='registry-list';more.className='registry-more';root.append(toolbar);
 if(kind==='files'){
   const label=node('label',''), toggle=node('input',''), note=node('p','');
   toggle.type='checkbox';
   label.append(toggle,tr(' Только файлы со связями',' Only files with connections'));
   note.className='registry-count';
   note.hidden=true;
   root.append(label,note);
   toggle.onchange=async()=>{
     note.hidden=!toggle.checked;
     if(toggle.checked){
       toggle.disabled=true;
       note.textContent=tr('Загрузка…','Loading…');
       try{
         const [works,catalog]=await Promise.all([read('registry/work-update-plans.json').catch(()=>read('registry/works.json')),read('registry/materials.json')]);
         const extra=await Promise.all(['registry/repositories.json','registry/dependencies.json'].map(read)).catch(()=>[]);
         relations=connections(works,catalog,lang,data,...extra);
         note.textContent=!extra.length?tr('Технические связи пока недоступны.','Static references unavailable.'):tr('Раскройте связи для сверки версий, сборки и языковых пар. Показаны только связи из реестров.','Expand connections to review editions, builds and language pairs. Only registered connections are shown.');
       }catch{
         toggle.checked=false;
         note.textContent=tr('Не удалось загрузить связи.','Could not load connections.');
       }finally{toggle.disabled=false}
     }else relations=null;
     limit=100;draw();
   };
 }
 root.append(status,list,more);draw();
 if(kind==='works'&&data){for(const w of data.works){const h=node('h2',w[lang]);root.append(h,node('p',tr('Связанные проекты: проверка, не автоматическая замена.','Related projects: review, not automatic replacement.')));for(const p of w.review||[]){const url=p.urls[lang]||p.urls.ru||p.urls.en;const line=node('p','');if(url)line.append(link(url,p[lang]));else line.textContent=p[lang];root.append(line)}}}
}

async function renderMaterials(root,lang,load,node,link,filters={},saveFilters=()=>{}){
 const tr=(a,b)=>lang==='ru'?a:b;
 root.append(node('h1',tr('Каталог материалов','Material catalog')));
 let data;try{data=JSON.parse(await load('registry/materials.json'))}catch(e){root.append(node('p',tr('Каталог ещё не опубликован.','Catalog has not been published yet.')));return}
 const input=node('input','');input.type='search';input.placeholder=tr('Поиск по идентификатору и пути','Search identifiers and paths');input.setAttribute('aria-label',input.placeholder);
 const select=node('select','');select.setAttribute('aria-label',tr('Проект','Project'));
 for(const v of ['',...new Set(data.materials.map(m=>m.project))]){const o=node('option',v||tr('Все проекты','All projects'));o.value=v;select.append(o)}
 const toolbar=node('div','');toolbar.className='registry-toolbar';const download=link('registry/materials.json',tr('Скачать JSON','Download JSON'));download.download='';toolbar.append(input,select,download);
 const status=node('p','');status.className='registry-count';const list=node('div','');list.className='registry-list';root.append(node('p',tr('Группировка по исходным файлам; смысловое соответствие переводов не проверено.','Grouped by source files; semantic translation parity is not verified.')),toolbar,status,list);
 function draw(){const q=input.value.toLowerCase();const rows=data.materials.filter(m=>(!select.value||m.project===select.value)&&[m.id,...Object.values(m.editions).map(e=>e.path)].join(' ').toLowerCase().includes(q));status.textContent=tr('Найдено: ','Matches: ')+rows.length;list.replaceChildren();for(const m of rows){const row=node('div','');row.className='registry-row';row.append(node('strong',m.id));const links=node('div','');for(const l of ['ru','en']){const e=m.editions[l];if(links.childNodes.length)links.append(document.createTextNode(' · '));if(e){links.append(link(e.public_url||e.github_url,l.toUpperCase()));if(e.public_url){const source=data.sources?.[e.source_id],sourceUrl=source?.public_url&&e.source_anchor?source.public_url+'#'+encodeURIComponent(e.source_anchor):source?.github_url||e.github_url;links.append(document.createTextNode(' ('),link(sourceUrl,tr('исходник','source')),document.createTextNode(')'))}}else links.append(node('span',l.toUpperCase()+tr(' - нет',' - missing')))}row.append(links);list.append(row)}}
 restoreRegistryFilters(input,select,filters);
 input.oninput=select.onchange=()=>{saveFilters(selectedRegistryFilters(input,select));draw()};draw();
}

function connections({works},{materials},lang='en',inventory,sites,refs){
 const index=new Map();
 function add(key,title,target){
   if(!index.has(key))index.set(key,[]);
   index.get(key).push({title,path:target.path,url:target.url||target.github_url});
 }
 for(const work of works){
   for(const page of work.representations){
     const title=work[lang]+' · '+page.language.toUpperCase();
     for(const path of [...(page.source_paths||[]),...(page.generator_paths||[])]){
       add(page.repository+'/'+path,title,page);
     }
     if(page.publication_kind==='generated')continue;
     for(const other of work.representations){
       if(other===page)continue;
       if(other.language===page.language || (page.role==='canonical'&&other.role==='canonical')){
         add(page.repository+'/'+page.path,work[lang]+' · '+other.language.toUpperCase(),other);
       }
     }
   }
 }
 for(const material of materials){
   for(const [language,edition] of Object.entries(material.editions)){
     const second=language==='ru'?'en':'ru';
     const pair=material.editions[second];
     if(pair)add('ProstoStone/'+material.project+'/'+edition.path,material.id+' · '+second.toUpperCase(),pair);
   }
 }
 if(refs){
   const roots=new Map(sites.repositories.filter(s=>s.website).map(s=>['ProstoStone/'+s.name,new URL(s.website).pathname]));
   const paths=new Map(inventory.files.filter(f=>roots.has(f.repository)).map(f=>[roots.get(f.repository)+f.path,f]));
   const key=f=>f.repository+'/'+f.path;
   for(const [path,record] of Object.entries(refs)){
     const source=paths.get(path);
     if(!source || source.sha!==record.sha)continue;
     for(const ref of record.refs){
       const target=paths.get(ref);
       if(!target)continue;
       add(key(source),(lang==='ru'?'Ссылается на ':'References ')+target.repository,target);
       add(key(target),(lang==='ru'?'Ссылка из ':'Referenced by ')+source.repository,source);
     }
   }
 }
 return index;
}

if(typeof module!=='undefined' && require.main===module){
 const input=process.argv[2];
 if(!input)throw Error('Expected ProstoStone/repository/path');
 const map=connections(require(require('fs').existsSync(__dirname+'/registry/work-update-plans.json')?'./registry/work-update-plans.json':'./registry/works.json'),require('./registry/materials.json'),'en',
   require('./registry/files.json'),require('./registry/repositories.json'),
   require('fs').existsSync(__dirname+'/registry/dependencies.json')?require('./registry/dependencies.json'):null);
 console.log(JSON.stringify(map.get(input)||[],null,2));
}
