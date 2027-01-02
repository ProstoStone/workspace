"""Public Pages checks and reverse citations. Never modify a source edition."""
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
from urllib.request import urlopen, Request
import html, json, re, time

BASE = 'https://prostostone.github.io'
LIB = '/Monophenomenalism/'
ROOT = Path('registry')


def read(name):
    return json.loads((ROOT / (name+'.json')).read_text())


def fetch(url):
    if not url.startswith((BASE+'/', 'https://api.github.com/repos/ProstoStone/')):
        raise ValueError(url)
    for delay in (0, 1, 3):
        time.sleep(delay)
        try:
            with urlopen(Request(url, headers={'User-Agent':'ProstoStone-workspace'}), timeout=18) as r:
                if r.geturl().split('/')[2] != url.split('/')[2]:
                    raise ValueError(url)
                return r.read().decode('utf-8-sig')
        except (OSError, UnicodeError, ValueError):
            pass
    return ''


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
        self.ids = set()
        self.count = Counter()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.add(a['id'])
        if tag in ('h2','h3','h4'):
            self.count[tag] += 1
            if 'id' not in a:
                self.ids.add(f'mf-reader-{tag}-{self.count[tag]}')
        if tag == 'a' and a.get('href'):
            self.urls.append(a['href'])


def publication(name):
    runs = fetch('https://api.github.com/repos/ProstoStone/'+name+'/actions/runs?per_page=30')
    if not runs:
        return {}
    result = {}
    for run in json.loads(runs)['workflow_runs']:
        key = {'pages build and deployment':'pages','Publish site':'pages',
               'Refresh published search':'search','Refresh ecosystem inventory':'inventory',
               'Audit published ecosystem SEO':'seo'}.get(run['name'])
        if key and run['status']=='completed':
            result.setdefault(key, [run['conclusion'],run['updated_at'],run['html_url'],run['head_sha']])
            if run['conclusion']=='success' and key=='pages':
                result.setdefault('published',run['updated_at'])
    return result


def words(s):
    return re.findall(r'[^\W\d_]+',re.sub(r'https?://\S+',' ',s.lower().replace('ё','е')))


def compare(a,b):
    # Ignore metadata order and page numbers, flag missing phrases as well as words.
    def phrases(s):
        w = words(s)
        return Counter(zip(w,w[1:],w[2:]))
    urls = lambda s: set(x.rstrip('.,;)') for x in re.findall(r'https?://[^\s)\]]+',s))
    gaps = phrases(a)-phrases(b)
    return {'missing_urls':sorted(urls(a)-urls(b)), 'phrases':sum(gaps.values()),
            'examples':[' '.join(x) for x in list(gaps)[:4]]}


def build():
    repos = read('repositories')['repositories']
    inventory = read('files')
    works = read('work-update-plans')['works']
    materials = read('materials')['materials']
    issues = set()
    projects = {p['name']:dict(site=p['website']) for p in repos}
    by_lang = {'ru':{},'en':{}}
    pages = {p['website'] for p in repos}
    for item in materials:
        for lang in by_lang:
            url = item['editions'].get(lang,{}).get('public_url')
            if not url:
                issues.add('translation '+item['id']+' '+lang)
            else:
                by_lang[lang][url] = item
                if item['project']!='objections':
                    pages.add(url)
    for w in works:
        for r in w['representations']:
            if r['format'] in ('html','txt'):
                pages.add(r['url'])
            if r.get('inventory_status') not in ('found','generated_sources_found') or r.get('publication_status','reachable')!='reachable':
                issues.add('edition '+r['url'])
    with ThreadPoolExecutor(6) as pool:
        for name, info in zip(projects,pool.map(publication,projects)):
            projects[name]['runs'] = info
            if 'pages' not in info:
                issues.add('workflow '+name+' pages')
            for key,run in info.items():
                if key!='published' and run[0]!='success':
                    issues.add('workflow '+name+' '+key)
        data = dict(zip(sorted(pages),pool.map(fetch,sorted(pages))))
    if sum(not x for x in data.values())>len(data)//10:
        raise RuntimeError('Incomplete network snapshot')
    for url,content in data.items():
        if not content:
            issues.add('url '+url)
    for name,p in projects.items():
        p['available'] = bool(data[p['site']])
        p['pairs'] = sum(m['project']==name and len(m['editions'])==2 for m in materials)
    editions = []
    for w in works:
        for lang in by_lang:
            a,b = [next(r['url'] for r in w['representations'] if r['language']==lang and
                        r['role']==role and r['format']=='txt') for role in ('canonical','mirror')]
            diff = compare(data[a],data[b])
            if diff['missing_urls'] or diff['phrases']>40:
                issues.add('text '+w['id']+' '+lang)
            editions.append(dict(work=w['id'],lang=lang,original=a,mirror=b,**diff))
    titles = {}
    library = {}
    for url,content in data.items():
        if url.startswith(BASE+LIB) and url.endswith('.html'):
            doc = Links()
            doc.feed(content)
            library[url] = doc.ids
            counts = Counter()
            for tag,attrs,body in re.findall(r'<(h[234])([^>]*)>(.*?)</\1>',content,re.S):
                counts[tag] += 1
                ids = re.findall(r' id="([^"]+)"',attrs+' '+body)
                if ' id=' not in attrs:
                    ids.append(f'mf-reader-{tag}-{counts[tag]}')
                for anchor in ids:
                    titles[url+'#'+anchor] = html.unescape(re.sub('<[^>]+>', '', body))
    links = defaultdict(list)

    def add(target,kind,title,url,archive=''):
        part,_,anchor = target.partition('#')
        if part not in library:
            return
        if anchor and unquote(anchor) not in library[part]:
            issues.add('anchor '+target)
            return
        row = [kind,title,url,archive]
        key = target[len(BASE):]
        if row not in links[key]:
            links[key].append(row)

    for lang, items in by_lang.items():
        en = lang=='en'
        suffix = 'en/' if en else ''
        get = lambda path: json.loads(fetch(BASE+path))
        index = get('/search/data/supplement-'+lang+'.json')['docs']
        cr = {int(x[0]) for x in get('/search/data/criticism-'+lang+'.json')}
        docs = {BASE+x[2]:x[1] for x in index}
        articles = {}
        for url,item in items.items():
            if item['project']=='objections':
                num = int(item['id'].split('-')[-1])
                articles[num] = url
                if num not in cr:
                    issues.add('index '+url)
                continue
            if url not in docs:
                issues.add('index '+url)
            doc = Links()
            doc.feed(data[url])
            if item['project']=='yavlenie':
                model = BASE+LIB+('model_en-1.html' if en else 'model-1.html')
                prose = re.search(r'<article\b[^>]*>(.*?)</article>',data[url],re.S)
                visible = lambda raw: ' '.join(html.unescape(re.sub('<[^>]+>', '', raw)).split())
                if prose:
                    for anchor,statement in re.findall(r'<(?:p|li) id="(thesis-[1-5])">(?:[1-5]\. )?(.*?)</(?:p|li)>',data[model]):
                        if visible(statement) in visible(prose[1]):
                            add(model+'#'+anchor,'quotation',docs.get(url,item['id']),url)
            for href in doc.urls:
                target = urljoin(url,href)
                if '#' in target:
                    add(target,item['project'],docs.get(url,item['id']),url)
        raw = fetch(BASE+'/mapobjections/'+suffix+'readings.js')
        refs, readings = [json.JSONDecoder().raw_decode(raw.split('mapCatalogue.'+key+' = ',1)[1].lstrip())[0]
                          for key in ('references','readings')]
        if set(articles)!=cr or set(articles)!={r['id'] for r in readings}:
            issues.add('CR '+lang)
        for r in readings:
            if r['id'] not in articles:
                continue
            for i in r['refs']:
                ref = refs[i]
                norm = lambda s: re.sub(r'\W','',s.casefold())
                if (ref[1] in titles and len(ref)>2 and ref[2] and
                        not ref[2].endswith('in Russian') and norm(titles[ref[1]])!=norm(ref[2])):
                    issues.add('heading '+ref[1])
                add(ref[1],'objections',f"CR-{r['id']:03}",articles[r['id']],ref[3] if len(ref)>3 else '')
        graph = get('/map/map-data'+('-en' if en else '')+'.json')
        for n in graph['nodes']:
            if n.get('page'):
                add(n['page'],'map',n['title'],BASE+'/map/'+('en.html' if en else '')+'#node='+n['id'])
    if not links:
        raise ValueError('No verified references')
    changes = read('inventory-changes')
    modified = [[key,x['repository'],x['path']] for key in ('added','removed','modified') for x in changes[key]]
    return dict(changes=modified,projects=projects,editions=editions,issues=sorted(issues),links=dict(links),
                pending=[p['repository'] for p in inventory['projects'] if p['scope']!='registered'],
                scanned=inventory['scanned_at'])


def main():
    report = build()
    dest = ROOT/'health.json'
    old = json.loads(dest.read_text()) if dest.exists() else {}
    now = datetime.now(timezone.utc).isoformat()
    events = old.get('events',[])
    if report['scanned']!=old.get('scanned'):
        for repo in sorted({x[1] for x in report['changes']}):
            events.insert(0,[report['scanned'],'files',repo,True])
    for key in ('issues','pending'):
        before,after = set(old.get(key,[])),set(report[key])
        for item in sorted(before ^ after):
            event = [now,key,item,item in after]
            events.insert(0,event)
            print('::warning::' if item in after else 'Resolved',item)
    report.update(checked=now,events=events[:100])
    # Do not publish a new commit just to reflect our own deployment or a clock tick.
    def relevant(snapshot):
        return {k:v for k,v in snapshot.items() if k not in ('checked','projects')}, {
            name:(p['available'],p['pairs'],p['runs'].get('pages',[])[3:] if name!='workspace' else [])
            for name,p in snapshot.get('projects',{}).items()}
    if relevant(report)==relevant(old):
        print('No state changes')
        return
    dest.write_text(json.dumps(report,ensure_ascii=False,separators=(',',':'))+'\n')
    print(len(report['links']),'targets',len(report['issues']),'checks for review')


if __name__=='__main__':
    main()
