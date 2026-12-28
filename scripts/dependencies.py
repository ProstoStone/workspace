"""Static references only. Never fetch or execute links found in site content."""
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit
from urllib.request import urlopen


def scripts(text):
    yield from re.findall(r"""(?:\bfrom\s*|\bimport\s*\(?\s*|\bnew URL\(\s*|\bfetch\(\s*)['"]([^'"\s]+)['"](?=\s*[,);]|\s*$)""", text, re.M)
    for prefix, suffix in re.findall(r"""new URL\(['"]([^'"]+)['"]\s*\+\s*lang\s*\+\s*['"]([^'"]+)['"]\s*,\s*import.meta.url""", text):
        for lang in ('ru', 'en'):
            yield prefix + lang + suffix


def styles(text):
    return re.findall(r"""(?:url\(\s*|@import\s+)['"]?([^'")\s;]+)""", re.sub(r'/\*.*?\*/', '', text, flags=re.S))


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []
        self.tag = self.base = ''

    def handle_starttag(self, tag, attrs):
        self.tag = tag
        for name, val in attrs:
            if not val:
                continue
            if tag == 'base' and name == 'href':
                self.base = val
            elif name in ('href', 'src', 'action'):
                self.refs.append(val)
            elif name == 'style':
                self.refs.extend(styles(val))

    def handle_endtag(self, tag):
        self.tag = ''

    def handle_data(self, text):
        if self.tag == 'script':
            self.refs.extend(scripts(text))
        if self.tag == 'style':
            self.refs.extend(styles(text))


# Only explicit URL fields and the exact criticism ID-to-link mapping from search.
SEARCH_FILES = {
    '/search/data/ru.json', '/search/data/en.json', '/search/data/extra.json',
    '/search/data/supplement-ru.json', '/search/data/supplement-en.json',
}
CRITICISM_TARGETS = {
    '/search/data/criticism-ru.json': '/objections/',
    '/search/data/criticism-en.json': '/objections/en/',
}
SEARCH_FILES.update(CRITICISM_TARGETS)
LIBRARY_BASE = 'https://prostostone.github.io/Monophenomenalism/'


def search_refs(path, text):
    data = json.loads(text)
    if path in CRITICISM_TARGETS:
        # criticism.mjs builds result URLs from a three-digit ID, not text fields.
        if not isinstance(data, list):
            raise ValueError('Unexpected criticism index schema')
        seen = set()
        for row in data:
            if (not isinstance(row, list) or len(row) not in (4, 5)
                    or not isinstance(row[0], str) or not re.fullmatch(r'[0-9]{3}', row[0])
                    or row[0] == '000' or row[0] in seen
                    or not all(isinstance(value, str) for value in row[1:3])
                    or not all(isinstance(value, list) and all(isinstance(item, str) for item in value)
                               for value in row[3:])):
                raise ValueError('Unexpected criticism index row')
            seen.add(row[0])
            yield CRITICISM_TARGETS[path] + '#cr-' + row[0]
        return
    if path.endswith('/extra.json'):
        groups = ((data[lang], 1) for lang in ('ru', 'en'))
    elif '/supplement-' in path:
        groups = ((data['docs'], 2),)
    else:
        groups = ((data['sections'], 2), (data['faq'], 1))
    for rows, column in groups:
        for row in rows:
            ref = row[column]
            if isinstance(ref, str):
                yield ref


def links(path, text):
    base = 'https://prostostone.github.io' + path
    if path in SEARCH_FILES:
        base = 'https://prostostone.github.io/' if '/supplement-' in path else LIBRARY_BASE
        refs = search_refs(path, text)
    elif path.endswith('.html'):
        page = Page()
        page.feed(text)
        base = urljoin(base, page.base)
        refs = page.refs
    else:
        refs = styles(text) if path.endswith('.css') else scripts(text)
    result = set()
    for ref in refs:
        if ref.startswith(('#', 'data:')):
            continue
        url = urlsplit(urljoin(base, ref))
        if url.hostname == 'prostostone.github.io':
            if (path in SEARCH_FILES and path not in CRITICISM_TARGETS and '/supplement-' not in path
                    and not url.path.startswith('/Monophenomenalism/')):
                continue
            target = unquote(url.path)
            result.add(target + 'index.html' if target.endswith('/') else target)
    return sorted(result - {path})


def scan(files):
    out = Path('registry/dependencies.json')
    old = json.loads(out.read_text()) if out.exists() else {}
    sites = json.loads(Path('registry/repositories.json').read_text())['repositories']
    roots = {'ProstoStone/'+s['name']: urlsplit(s['website']).path for s in sites if s['website']}
    paths = {roots[f['repository']]+f['path']: f for f in files if f['repository'] in roots}

    def read(path):
        f = paths[path]
        sha = f['sha']
        if old.get(path, {}).get('sha') == sha:
            return path, old[path]
        url = 'https://raw.githubusercontent.com/{}/{}/{}'.format(
            f['repository'], quote(f['branch'], safe=''), quote(f['path']))
        try:
            with urlopen(url, timeout=15) as response:
                raw = response.read()
            if hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest() != sha:
                raise ValueError('snapshot mismatch')
            return path, dict(sha=sha, refs=links(path, raw.decode('utf-8')))
        except (OSError, ValueError) as err:
            print('::warning::Static references unavailable', path, type(err).__name__)
            return path, None

    sources = sorted(p for p in paths if (p in SEARCH_FILES or p.endswith(('.html','.js','.mjs','.css')))
                     and '/tests/' not in p and '/templates/' not in p)
    with ThreadPoolExecutor(max_workers=6) as pool:
        records = dict(pool.map(read, sources))
    failed = [p for p, record in records.items() if record is None]
    if failed:
        # Never publish a partial replacement; the existing workflow retries.
        raise RuntimeError(f"Incomplete dependency scan ({len(failed)} of {len(sources)} unavailable); previous snapshot retained")
    out.write_text(json.dumps(records, ensure_ascii=False, separators=(',', ':\u0020'), indent=1)+'\n')
    print('Static references scanned:', len(records), 'of', len(sources))
