async function renderRegistry(root, kind, lang, load, node, link) {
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
 if(fallback)root.append(node('p',tr('Показаны сведения каталога без проверки наличия файлов.','Catalog entries shown without file existence verification.')),link('registry/works.json','JSON'));
 const rows=kind==='files'?data.files:(data||fallback).works.flatMap(w=>w.representations.map(f=>({...f,work:w[lang],workId:w.id})));
 const input=node('input','');input.type='search';input.placeholder=tr('Поиск по файлам и названиям','Search paths and titles');input.setAttribute('aria-label',input.placeholder);
 const select=node('select','');select.setAttribute('aria-label',tr('Репозиторий или произведение','Repository or work'));const field=kind==='files'?'repository':'work';for(const v of ['',...new Set(rows.map(f=>f[field]))]){const o=node('option',v||tr('Все','All'));o.value=v;select.append(o)}
 const status=node('p',''), list=node('div',''), more=node('button',tr('Показать ещё','Show more'));let limit=100;
 function draw(){const q=input.value.toLowerCase();const found=rows.filter(f=>(!select.value||f[field]===select.value)&&[f.path,f.repository,f.work,f.language,f.role,f.format,f.inventory_status].join(' ').toLowerCase().includes(q));status.textContent=tr('Найдено: ','Matches: ')+found.length;list.replaceChildren();for(const f of found.slice(0,limit)){const box=node('div','');box.className='registry-row';const url=f.github_url||f.file?.github_url;box.append(url?link(url,f.path):node('strong',f.path),node('p',[f.repository,f.work,f.language,f.format,f.role,f.inventory_status|| (kind==='works'?'unverified':''),f.action].filter(Boolean).join(' · ')));if(f.url)box.append(link(f.url,tr('Публичная версия','Public version')));if(f.publication_kind==='generated'){const states={reachable:tr('доступна','reachable'),not_published:tr('не опубликована','not published'),unverified:tr('не проверена','unverified')};box.append(node('p',tr('Генерируемая страница. Публикация: ','Generated page. Publication: ')+(states[f.publication_status]||states.unverified)+(f.publication_http_status?' (HTTP '+f.publication_http_status+')':'')));const details=node('details','');details.append(node('summary',tr('Исходные файлы и сборка','Source files and build')));for(const [records,paths] of [[f.source_files,f.source_paths],[f.generator_files,f.generator_paths]]){for(const r of records|| (paths||[]).map(path=>({path}))){const line=node('p','');line.append(r.file?.github_url?link(r.file.github_url,r.path):node('span',r.path));if(records&&!r.file)line.append(document.createTextNode(tr(' — не найден',' — missing')));details.append(line)}}box.append(details)}list.append(box)}more.hidden=found.length<=limit}
 input.oninput=select.onchange=()=>{limit=100;draw()};more.onclick=()=>{limit+=100;draw()};const toolbar=node('div','');toolbar.className='registry-toolbar';toolbar.append(input,select);if(jsonLink)toolbar.append(jsonLink);status.className='registry-count';list.className='registry-list';more.className='registry-more';root.append(toolbar,status,list,more);draw();
 if(kind==='works'){for(const w of (data||fallback).works){const h=node('h2',w[lang]);root.append(h,node('p',tr('Связанные проекты: проверка, не автоматическая замена.','Related projects: review, not automatic replacement.')));for(const p of w.review||[]){const url=p.urls[lang]||p.urls.ru||p.urls.en;const line=node('p','');if(url)line.append(link(url,p[lang]));else line.textContent=p[lang];root.append(line)}}}
}

async function renderMaterials(root,lang,load,node,link){
 const tr=(a,b)=>lang==='ru'?a:b;
 root.append(node('h1',tr('Каталог материалов','Material catalog')));
 let data;try{data=JSON.parse(await load('registry/materials.json'))}catch(e){root.append(node('p',tr('Каталог ещё не опубликован.','Catalog has not been published yet.')));return}
 const input=node('input','');input.type='search';input.placeholder=tr('Поиск по идентификатору и пути','Search identifiers and paths');input.setAttribute('aria-label',input.placeholder);
 const select=node('select','');select.setAttribute('aria-label',tr('Проект','Project'));
 for(const v of ['',...new Set(data.materials.map(m=>m.project))]){const o=node('option',v||tr('Все проекты','All projects'));o.value=v;select.append(o)}
 const toolbar=node('div','');toolbar.className='registry-toolbar';const download=link('registry/materials.json',tr('Скачать JSON','Download JSON'));download.download='';toolbar.append(input,select,download);
 const status=node('p','');status.className='registry-count';const list=node('div','');list.className='registry-list';root.append(node('p',tr('Группировка по исходным файлам; смысловое соответствие переводов не проверено.','Grouped by source files; semantic translation parity is not verified.')),toolbar,status,list);
 function draw(){const q=input.value.toLowerCase();const rows=data.materials.filter(m=>(!select.value||m.project===select.value)&&[m.id,...Object.values(m.editions).map(e=>e.path)].join(' ').toLowerCase().includes(q));status.textContent=tr('Найдено: ','Matches: ')+rows.length;list.replaceChildren();for(const m of rows){const row=node('div','');row.className='registry-row';row.append(node('strong',m.id));const links=node('div','');for(const l of ['ru','en']){const e=m.editions[l];if(links.childNodes.length)links.append(document.createTextNode(' · '));if(e){links.append(link(e.public_url||e.github_url,l.toUpperCase()));if(e.public_url)links.append(document.createTextNode(' ('),link(e.github_url,tr('исходник','source')),document.createTextNode(')'))}else links.append(node('span',l.toUpperCase()+tr(' — нет',' — missing')))}row.append(links);list.append(row)}}
 input.oninput=select.onchange=draw;draw();
}
