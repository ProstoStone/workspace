async function renderRegistry(root, kind, lang, load, node, link) {
 const ru=lang==='ru', tr=(a,b)=>ru?a:b;
 const read=async p=>JSON.parse(await load(p));
 const inventory=await read('registry/files.json').catch(()=>null);
 root.append(node('h1',kind==='files'?tr('Реестр файлов','File inventory'):tr('Произведения и планы обновления','Works and update plans')));
 root.append(node('p',inventory?tr('Снимок: ','Snapshot: ')+new Date(inventory.scanned_at).toLocaleString(ru?'ru-RU':'en-GB',{dateStyle:'medium',timeStyle:'short',timeZone:'UTC'})+' UTC':tr('Автоматический снимок пока недоступен.','Automated snapshot is not yet available.')));
 const source=kind==='files'?'registry/files.json':'registry/work-update-plans.json';
 const data=kind==='files'?inventory:await read(source).catch(()=>null);
 const jsonLink=data?link(source,tr('Скачать JSON','Download JSON')):null; if(jsonLink)jsonLink.download='';
 if(kind==='files'&&!data)return;
 const fallback=kind==='works'&&!data?await read('registry/works.json'):null;
 if(fallback)root.append(node('p',tr('Показаны сведения каталога без проверки наличия файлов.','Catalog entries shown without file existence verification.')),link('registry/works.json','JSON'));
 const rows=kind==='files'?data.files:(data||fallback).works.flatMap(w=>w.representations.map(f=>({...f,work:w[lang],workId:w.id})));
 const input=node('input','');input.type='search';input.placeholder=tr('Поиск по файлам и названиям','Search paths and titles');input.setAttribute('aria-label',input.placeholder);
 const select=node('select','');select.setAttribute('aria-label',tr('Репозиторий или произведение','Repository or work'));const field=kind==='files'?'repository':'work';for(const v of ['',...new Set(rows.map(f=>f[field]))]){const o=node('option',v||tr('Все','All'));o.value=v;select.append(o)}
 const status=node('p',''), list=node('div',''), more=node('button',tr('Показать ещё','Show more'));let limit=100;
 function draw(){const q=input.value.toLowerCase();const found=rows.filter(f=>(!select.value||f[field]===select.value)&&[f.path,f.repository,f.work,f.language,f.role,f.format,f.inventory_status].join(' ').toLowerCase().includes(q));status.textContent=tr('Найдено: ','Matches: ')+found.length;list.replaceChildren();for(const f of found.slice(0,limit)){const box=node('div','');box.className='registry-row';const url=f.github_url||f.file?.github_url||f.url;box.append(url?link(url,f.path):node('strong',f.path),node('p',[f.repository,f.work,f.language,f.format,f.role,f.inventory_status|| (kind==='works'?'unverified':''),f.action].filter(Boolean).join(' · ')));if(f.url)box.append(link(f.url,tr('Публичная версия','Public version')));list.append(box)}more.hidden=found.length<=limit}
 input.oninput=select.onchange=()=>{limit=100;draw()};more.onclick=()=>{limit+=100;draw()};const toolbar=node('div','');toolbar.className='registry-toolbar';toolbar.append(input,select);if(jsonLink)toolbar.append(jsonLink);status.className='registry-count';list.className='registry-list';more.className='registry-more';root.append(toolbar,status,list,more);draw();
 if(kind==='works'){for(const w of (data||fallback).works){const h=node('h2',w[lang]);root.append(h,node('p',tr('Связанные проекты: проверка, не автоматическая замена.','Related projects: review, not automatic replacement.')));for(const p of w.review||[]){const url=p.urls[lang]||p.urls.ru||p.urls.en;const line=node('p','');if(url)line.append(link(url,p[lang]));else line.textContent=p[lang];root.append(line)}}}
}
