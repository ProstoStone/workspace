async function renderHealth(root, lang, node, link) {
 const ru=lang==='ru', t=(a,b)=>ru?a:b;
 const date=value=>value?new Date(value).toLocaleString(ru?'ru-RU':'en-GB',{dateStyle:'medium',timeStyle:'short',timeZone:'UTC'})+' UTC':'—';
 const add=(target,tag,text)=>{const n=node(tag,text);target.append(n);return n};
 const section=(title)=>add(root,'h2',title);
 const actions='https://github.com/ProstoStone/workspace/actions/workflows/health.yml';
 add(root,'h1',t('Состояние экосистемы','Ecosystem health'));
 const hint=add(root,'p',t('Загружаю сводку…','Loading report…'));
 let h;
 try{
   const r=await fetch('registry/health.json',{cache:'no-cache'});
   if(!r.ok)throw Error(r.status);
   h=await r.json();
 }catch{
   hint.textContent=t('Сводка пока недоступна. ','Report unavailable. ');
   hint.append(link(actions,t('Проверить сборку','Check the build')));return;
 }
 hint.textContent=t('Состояние на ','Snapshot at ')+date(h.checked)+' · ';
 hint.append(link(actions,t('Последние проверки','Recent checks')));
 const stats=add(root,'div','');stats.className='health-grid';
 for(const [number,label] of [[Object.keys(h.projects).length,t('проектов','projects')],
 [Object.values(h.projects).reduce((sum,p)=>sum+p.pairs,0),t('пар RU и EN','RU and EN pairs')],
 [Object.keys(h.links).length,t('адресов со связями','linked destinations')],
 [h.issues.length,t('для проверки','to review')]]){
   const cell=add(stats,'div','');add(cell,'strong',String(number));add(cell,'small',label);
 }
 const advice={
  index:t('Сверить индекс поиска','Review search coverage'),text:t('Сверить TXT','Review TXT'),
  anchor:t('Проверить раздел','Check section'),translation:t('Добавить перевод','Review translation'),
  url:t('Проверить доступность','Check availability'),edition:t('Проверить издание','Check edition'),
  workflow:t('Проверить запуск','Inspect run'),CR:t('Сверить номера CR','Compare CR IDs'),
  heading:t('Сверить заголовок','Review heading')};
 const describe=x=>x.replace(/^\S+/,key=>advice[key]||key);
 if(h.issues.length || h.pending.length){
   section(t('Что требует внимания','Needs attention'));
   for(const issue of h.issues)add(root,'p',describe(issue));
   for(const repo of h.pending)add(root,'p',t('Проверить назначение нового проекта · ','Review new project · ')+repo);
 }
 section(t('Публикации','Publications'));
 add(root,'p',t('Дата последней успешной публикации в доступной истории. Прочерк означает, что данных нет.','Last successful publication in available history. A dash means no data.'));
 for(const [name,p] of Object.entries(h.projects)){
   const row=add(root,'div','');row.className='health-row';
   row.append(link(p.site,name));
   add(row,'span',p.available?t('Открывается','Reachable'):t('Проверить','Check'));
   row.append(link(p.runs.pages?.[2]||'https://github.com/ProstoStone/'+name+'/actions',date(p.runs.published)));
   for(const key of ['search','inventory','seo'])if(p.runs[key]){
     const [status,stamp,url]=p.runs[key];
     row.append(link(url,({search:t('Сборка поиска','Search build'),inventory:t('Инвентаризация','Inventory'),seo:'SEO'})[key]+' · '+status+' · '+date(stamp)));
   }
 }
 section(t('Сверка текстов','Text comparison'));
 add(root,'p',t('Показаны сочетания трёх слов из оригинала, которых нет в выгрузке «Явления». На число влияют заголовки и порядок слов. Совпадение не доказывает смысловую точность.','Three-word sequences from the original absent in the reading export. Headings and word order affect counts. This check cannot establish semantic accuracy.'));
 for(const e of h.editions){
   const d=add(root,'details','');
   add(d,'summary',e.work+' · '+e.lang.toUpperCase()+' · '+e.phrases+t(' фраз, ',' phrases, ')+e.missing_urls.length+t(' пропущенных адресов',' missing URLs'));
   d.append(link(e.original,t('Оригинал','Original')),' · ',link(e.mirror,t('Явление','Phenomenon')),' · ',link('#lang='+lang+'&section=works&work='+e.work,t('План обновления','Update plan')));
   if(e.examples.length)add(d,'p',e.examples.join(' · '));
   for(const u of e.missing_urls)add(d,'p',u);
 }
 section(t('Что изменилось','Changes'));
 add(root,'p',date(h.scanned)+' · '+t('Изменения последнего снимка файлов','Latest file changes'));
 const changes=add(root,'details','');add(changes,'summary',t('Файлов · ','Files · ')+h.changes.length);
 for(const [kind,repo,path] of h.changes)add(changes,'div',({added:'+',removed:'−',modified:'↻'})[kind]+' '+repo+'/'+path);
 for(const [stamp,kind,item,active] of h.events.slice(0,20)){
   add(root,'p',date(stamp)+' · '+(kind==='files'?t('Файлы','Files'):active?t('Обнаружено','Detected'):t('Устранено','Resolved'))+' · '+describe(item));
 }
 root.append(link('registry/health.json',t('Скачать сводку и связи в JSON','Download snapshot and citations as JSON')));
}
