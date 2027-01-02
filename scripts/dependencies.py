"""Static references only. Never fetch or execute links found in site content."""
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urljoin, urlsplit
from urllib.request import urlopen


def scripts(text):
    yield from re.findall(r"""(?:\bfrom\s*|\bimport\s*\(?\s*|\bnew URL\(\s*|\bfetch\(\s*)['"]([^'"\s]+)['"](?=\s*[,);]|\s*$)""", text, re.M)
    for prefix, suffix in re.findall(r"""new URL\(['"]([^'"]+)['"]\s*\+\s*lang\s*\+\s*['"]([^'"]+)['"]\s*,\s*import.meta.url""", text):
        for lang in ('ru', 'en'):
            yield prefix + lang + suffix


# A literal root-relative script.src assignment is a dependency only when
# the receiver is explicitly constructed as a script element. Relative paths
# would depend on the embedding document, so do not guess their target.
JS_PARSER_VERSION = 1


def script_source_assignments(text):
    variables = re.findall(r"(?:\bconst|\blet|\bvar)\s+([A-Za-z_$][\w$]*)\s*=\s*document\.createElement\(\s*['\"]script['\"]\s*\)", text)
    for name in set(variables):
        pattern = r"(?<![\w$.])" + re.escape(name) + r"\.src\s*=\s*(['\"])(/(?!/)[A-Za-z0-9._/-]+\.m?js(?:\?[^'\"\s]*)?)\1(?=\s*(?:[;,)\}]|$))"
        for _, ref in re.findall(pattern, text):
            yield ref


def styles(text):
    return re.findall(r"""(?:url\(\s*|@import\s+)['"]?([^'")\s;]+)""", re.sub(r'/\*.*?\*/', '', text, flags=re.S))


# Read only the two explicit relationship fields present in published JSON-LD.
# Do not follow contexts, expand arbitrary properties or scrape text for URLs.
HTML_PARSER_VERSION = 1
# The notebook shells explicitly load one authored corpus per language.
# Its duplicate article bodies are not a second source of public-link edges.
CRITICISM_CORPORA = {
    '/objections/index.html': '/objections/corpus.html',
    '/objections/en/index.html': '/objections/en/corpus.html',
}
CRITICISM_HOME_PARSER_VERSION = 2


def jsonld_refs(text):
    def nodes(value):
        if isinstance(value, list):
            for item in value:
                yield from nodes(item)
        elif isinstance(value, dict):
            yield value
            if '@graph' in value:
                yield from nodes(value['@graph'])

    for node in nodes(json.loads(text)):
        for field, url_fields in (('isPartOf', ('url', '@id')),
                                  ('encoding', ('contentUrl',))):
            values = node.get(field, [])
            if not isinstance(values, list):
                values = [values]
            for value in values:
                if not isinstance(value, dict):
                    continue
                for url_field in url_fields:
                    ref = value.get(url_field)
                    if isinstance(ref, str):
                        url = urlsplit(ref)
                        if url.scheme in ('http', 'https') and url.netloc:
                            yield ref


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []
        self.tag = self.base = ''
        self.jsonld = None
        self.corpus_sources = []

    def handle_starttag(self, tag, attrs):
        self.tag = tag
        if tag == 'div' and dict(attrs).get('id') == 'corpus':
            self.corpus_sources.extend(val for name, val in attrs if name == 'data-corpus-source')
        if tag == 'script' and (dict(attrs).get('type') or '').strip().lower() == 'application/ld+json':
            self.jsonld = []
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
        if tag == 'script' and self.jsonld is not None:
            self.refs.extend(jsonld_refs(''.join(self.jsonld)))
            self.jsonld = None
        self.tag = ''

    def handle_data(self, text):
        if self.tag == 'script':
            if self.jsonld is not None:
                self.jsonld.append(text)
            else:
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
CRITICISM_MAP_TARGETS = {
    '/search/data/criticism-ru.json': '/mapobjections/',
    '/search/data/criticism-en.json': '/mapobjections/en/',
}
# Explicit inputs to Search's tools/sync_criticism.py; these are build
# dependencies, not result URLs. Keep the runtime targets separately above.
CRITICISM_BUILD_INPUTS = {
    path: (
        target + 'corpus.html',
        CRITICISM_MAP_TARGETS[path] + 'catalog.js',
        '/search/data/criticism-queries.json',
    )
    for path, target in CRITICISM_TARGETS.items()
}
# Invalidate only the two derived indexes when their build inputs are tracked.
CRITICISM_PARSER_VERSION = 2
SEARCH_FILES.update(CRITICISM_TARGETS)
LIBRARY_BASE = 'https://prostostone.github.io/Monophenomenalism/'
MAP_CATALOGUE_TARGETS = {
    '/mapobjections/catalog.js': '/objections/',
    '/mapobjections/en/catalog.js': '/objections/en/',
}
# Invalidate catalogue cache records produced before canonical article links.
MAP_CATALOGUE_PARSER_VERSION = 2
MAP_READINGS_FILES = {'/mapobjections/readings.js', '/mapobjections/en/readings.js'}
MAP_READINGS_PARSER_VERSION = 1


# These published JSON sources contain known, explicit addressing fields.
# They are not generic JSON URL crawls; descriptions, notes, edges and labels
# cannot introduce dependencies.
PROJECT_CATALOGUE = '/projects/catalog.json'
PRIMARY_CORPUS = '/Monophenomenalism/corpus.json'
SEMANTIC_MAPS = {'/map/map-data.json', '/map/map-data-en.json'}
FOOTER_LINKS = '/assets/ecosystem-footer-links.json'
STRUCTURED_JSON_FILES = {PROJECT_CATALOGUE, PRIMARY_CORPUS, FOOTER_LINKS} | SEMANTIC_MAPS
STRUCTURED_JSON_PARSER_VERSION = 4

# Yavlenie publishes articles from these Markdown files, not from tracked HTML.
# Match its own build.py inline-link syntax; do not scan arbitrary prose or metadata.
ARTICLE_MARKDOWN_PATH = re.compile(r'/yavlenie/content/(?:en/)?[a-z0-9-]+\.md\Z')
ARTICLE_MARKDOWN_PARSER_VERSION = 1

# Only the tracked machine-navigation guides; never scan primary-work TXT,
# generated llms-full.txt, or other prose. The inventory selects existing files.
MACHINE_GUIDE_PATH = re.compile(r'/(?:llms(?:-en)?|ai_guide(?:_ru|_en)?)\.txt\Z')
MACHINE_GUIDE_PARSER_VERSION = 1

# The Workspace renders AGENTS.md and existing docs Markdown in its root UI.
# Its documentation links are distinct sources from articles and machine guides.
WORKSPACE_DOC_PATH = re.compile(r'/workspace/(?:AGENTS\.md|docs/(?:ru/|en/)?[a-z0-9-]+\.md)\Z')
WORKSPACE_DOC_PARSER_VERSION = 2


def machine_guide_refs(text):
    # Markdown link destinations and plain absolute URLs use the same syntax
    # in the published guides. Closing delimiters do not belong to the URL.
    for match in re.finditer(r"""https?://[^\s<>"'\x60\[\]«»“”‘’()]+""", text):
        ref = match.group().rstrip('.,;:!?')
        url = urlsplit(ref)
        if url.netloc.lower() != 'prostostone.github.io':
            continue
        # Some existing guides link to the library without its trailing slash.
        # The published redirect resolves to the tracked directory index.
        if url.path == '/Monophenomenalism':
            ref = url._replace(path='/Monophenomenalism/').geturl()
        yield ref



def workspace_document_refs(text):
    # Markdown destinations plus ordinary URLs, not example code or prose paths.
    link = re.compile(r'\[[^\]\n]+\]\((https?://[^\s)]+|(?:\.{0,2}/)?[\w][\w./-]*(?:#[\w.-]+)?)\)')
    fence = None
    for line in text.splitlines():
        marker = re.match(r'\s*(`{3,}|~{3,})', line)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
            continue
        if fence is not None:
            continue
        line = re.sub(r'(`+).*?\1', ' ', line)
        for match in link.finditer(line):
            yield match.group(1)
        yield from machine_guide_refs(link.sub(' ', line))


def workspace_document_target(url):
    # These section routes occur in the published docs or support shared filters. Resolve them to
    # the actual data/document file shown by the UI rather than its HTML shell.
    if url.path not in ('/workspace/', '/workspace/index.html') or not url.fragment:
        return None
    params = parse_qs(url.fragment, keep_blank_values=True)
    if any(len(values) != 1 for values in params.values()):
        return None
    if params.get('lang') not in (['ru'], ['en']):
        return None
    if params.get('section') == ['writing'] and set(params) == {'lang', 'section'}:
        return '/workspace/docs/writing.md'
    if params.get('section') == ['files'] and set(params) <= {'lang', 'section', 'q', 'repository'}:
        return '/workspace/registry/files.json'
    if params.get('section') == ['works'] and set(params) <= {'lang', 'section', 'q', 'work'}:
        return '/workspace/registry/work-update-plans.json'
    return None


def article_markdown_refs(text):
    fields = text.replace('\r\n', '\n').split('\n', 4)
    if len(fields) != 5:
        raise ValueError('Unexpected Yavlenie article header')
    body = fields[4]
    for match in re.finditer(r'\[([^\]]+)\]\((https://[^\s)]+|/[^\s)]+|#[^\s)]+)\)', body):
        yield match.group(2)


def json_object(value, field):
    if not isinstance(value, dict):
        raise ValueError(f'Unexpected {field} object')
    return value


def json_rows(value, field):
    if not isinstance(value, list) or not value:
        raise ValueError(f'Unexpected {field} list')
    for row in value:
        yield json_object(row, field)


def json_url(value, *, allow_empty=False):
    if allow_empty and value == '':
        return
    if not isinstance(value, str) or re.search(r'\s', value):
        raise ValueError('Unexpected URL field')
    url = urlsplit(value)
    if url.scheme not in ('http', 'https') or not url.netloc:
        raise ValueError('Unexpected URL field')
    yield value


def json_url_fields(obj, fields, optional=()):
    for field in fields:
        if field in obj or field not in optional:
            yield from json_url(obj.get(field))


def project_catalogue_refs(data):
    if type(data.get('schema_version')) is not int or data['schema_version'] != 1:
        raise ValueError('Unexpected project catalogue schema')
    yield from json_url_fields(data, ('home', 'home_en', 'catalog', 'root_index',
                                      'primary_library', 'primary_index', 'primary_catalog'))
    yield from json_url_fields(json_object(data.get('root_guides'), 'root guides'), ('ru', 'en'))
    if 'author_profile' in data:
        yield from json_url_fields(json_object(data['author_profile'], 'author profile'), ('ru', 'en'))
    yield from json_url_fields(json_object(data.get('publication_catalogs'), 'publication catalogues'),
                               ('preprints', 'zenodo', 'philarchive'))
    for work in json_rows(data.get('works'), 'works'):
        for field in ('urls', 'txt', 'pdf', 'local_reading_edition'):
            yield from json_url_fields(json_object(work.get(field), field), ('ru', 'en'))
    for project in json_rows(data.get('projects'), 'projects'):
        yield from json_url_fields(json_object(project.get('urls'), 'project URLs'), ('ru', 'en'))
        yield from json_url_fields(project, ('sitemap',), optional=('sitemap',))
        for field in ('llms', 'guides', 'text_urls', 'graph_data', 'data'):
            if field in project:
                value = json_object(project[field], field)
                yield from json_url_fields(value, ('ru', 'en'))
                if field == 'data' and 'readings' in value:
                    yield from json_url_fields(json_object(value['readings'], 'readings'), ('ru', 'en'))


def primary_corpus_refs(data):
    if type(data.get('schemaVersion')) is not int or data['schemaVersion'] != 1:
        raise ValueError('Unexpected primary corpus schema')
    yield from json_url_fields(data, ('baseUrl', 'projectCatalog'))
    yield from json_url_fields(json_object(data.get('sourceGuides'), 'source guides'), ('ru', 'en', 'index'))
    yield from json_url_fields(json_object(data.get('publicationCatalogs'), 'publication catalogues'),
                               ('preprints', 'zenodo', 'philarchive'))
    for work in json_rows(data.get('works'), 'works'):
        for edition in json_rows(work.get('editions'), 'editions'):
            yield from json_url_fields(edition, ('fullText', 'pdf', 'fullHtml'), optional=('fullHtml',))
            parts = edition.get('htmlParts')
            if not isinstance(parts, list) or not parts:
                raise ValueError('Unexpected htmlParts list')
            for part in parts:
                yield from json_url(part)
        # External archive URLs and author metadata are not file dependencies.


def semantic_map_refs(path, data):
    seen = set()
    for node in json_rows(data.get('nodes'), 'semantic map nodes'):
        ident = node.get('id')
        if not isinstance(ident, str) or not ident or ident in seen:
            raise ValueError('Unexpected semantic map node ID')
        seen.add(ident)
        fields = ('page', 'en', 'ru') if path.endswith('-en.json') or 'ru' in node else ('page', 'en')
        for field in fields:
            # One map node is a linkless placeholder with empty URL strings.
            yield from json_url(node.get(field), allow_empty=True)


def footer_links_refs(data):
    """Read the common footer manifest, not labels or other prose."""
    if type(data.get('version')) is not int or data['version'] != 1:
        raise ValueError('Unexpected footer links schema')

    def labels(row):
        if any(not isinstance(row.get(lang), str) or not row[lang].strip()
               for lang in ('ru', 'en')):
            raise ValueError('Unexpected footer link label')

    for group in json_rows(data.get('groups'), 'footer groups'):
        labels(group)
        for link in json_rows(group.get('links'), 'footer links'):
            labels(link)
            fields = set(link) & {'url', 'ruUrl', 'enUrl'}
            if fields not in ({'url'}, {'ruUrl', 'enUrl'}):
                raise ValueError('Unexpected footer URL fields')
            external = link.get('external', False)
            if type(external) is not bool:
                raise ValueError('Unexpected footer external flag')
            for field in sorted(fields):
                value = link[field]
                if not isinstance(value, str) or not value or re.search(r'\s|\\', value):
                    raise ValueError('Unexpected footer URL field')
                url = urlsplit(value)
                if external:
                    if (url.scheme not in ('http', 'https') or not url.hostname
                            or url.hostname.lower() == 'prostostone.github.io'):
                        raise ValueError('Unexpected external footer URL')
                    continue  # Third-party links are not file dependencies.
                if (not value.startswith('/') or value.startswith('//')
                        or url.scheme or url.netloc or not url.path):
                    raise ValueError('Unexpected local footer URL')
                yield value


def structured_json_refs(path, text):
    data = json_object(json.loads(text), 'structured JSON')
    if path == PROJECT_CATALOGUE:
        yield from project_catalogue_refs(data)
    elif path == PRIMARY_CORPUS:
        yield from primary_corpus_refs(data)
    elif path in SEMANTIC_MAPS:
        yield from semantic_map_refs(path, data)
    elif path == FOOTER_LINKS:
        yield from footer_links_refs(data)


def search_refs(path, text):
    data = json.loads(text)
    if path in CRITICISM_TARGETS:
        # criticism.mjs builds result URLs from a three-digit ID, not text fields.
        if not isinstance(data, list):
            raise ValueError('Unexpected criticism index schema')
        seen = set()
        for row in data:
            if (not isinstance(row, list) or len(row) not in (4, 5, 6)
                    or not isinstance(row[0], str) or not re.fullmatch(r'[0-9]{3}', row[0])
                    or row[0] == '000' or row[0] in seen
                    or not all(isinstance(value, str) for value in row[1:3])
                    or not all(isinstance(value, list) and all(isinstance(item, str) for item in value)
                               for value in row[3:])
                    or (len(row) == 6 and len(row[5]) != 2)):
                raise ValueError('Unexpected criticism index row')
            seen.add(row[0])
            if len(row) == 6:
                yield CRITICISM_TARGETS[path] + '#list/cr-' + row[0]
                yield CRITICISM_MAP_TARGETS[path] + '#read-CR-' + row[0]
            else:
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


def map_catalogue_refs(path, text):
    # The published catalogue is two JSON literals assigned in JavaScript.
    # Parse those literals only; never execute the script or scrape prose for URLs.
    decoder = json.JSONDecoder()
    match = re.match(r'\s*const\s+mapCatalogue\s*=\s*', text)
    if not match:
        raise ValueError('Unexpected map catalogue declaration')
    catalogue, end = decoder.raw_decode(text, match.end())
    match = re.match(r'\s*;\s*mapCatalogue\.items\s*=\s*', text[end:])
    if not match:
        raise ValueError('Unexpected map catalogue items declaration')
    items, end = decoder.raw_decode(text, end + match.end())
    if not re.fullmatch(r'\s*;\s*', text[end:]):
        raise ValueError('Unexpected map catalogue suffix')

    if (not isinstance(catalogue, dict) or not isinstance(catalogue.get('sources'), list)
            or not catalogue['sources'] or not isinstance(items, list) or not items):
        raise ValueError('Unexpected map catalogue schema')
    for row in catalogue['sources']:
        if (not isinstance(row, list) or len(row) != 3
                or not all(isinstance(value, str) for value in row)):
            raise ValueError('Unexpected map catalogue source')
        url = urlsplit(row[1])
        if url.scheme not in ('http', 'https') or not url.netloc:
            raise ValueError('Unexpected map catalogue reader URL')
        # row[2] is a pinned external source, not a local file dependency.
        yield row[1]

    seen = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError('Unexpected map catalogue item')
        ident = item.get('id')
        if type(ident) is not int or ident <= 0 or ident in seen:
            raise ValueError('Unexpected map catalogue ID')
        seen.add(ident)
        expected = ('https://prostostone.github.io' + MAP_CATALOGUE_TARGETS[path]
                    + '#list/cr-' + f'{ident:03d}')
        if item.get('article') != expected:
            raise ValueError('Unexpected map catalogue article URL')
        yield item['article']
        canonical = ('https://prostostone.github.io' + MAP_CATALOGUE_TARGETS[path]
                     + 'cr-' + f'{ident:03d}' + '.html')
        if item.get('canonicalArticle') != canonical:
            raise ValueError('Unexpected map catalogue canonical article URL')
        yield item['canonicalArticle']


class ReadingLinks(HTMLParser):
    """Read hrefs from displayed reading HTML, not scripts or arbitrary prose."""
    def __init__(self):
        super().__init__()
        self.refs = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            for name, value in attrs:
                if name == 'href':
                    self.refs.extend(json_url(value))


def map_readings_refs(text):
    # The two reading assignments contain JSON literals separated by comments.
    # Do not execute JS or harvest apparent URLs from labels, notes or prose.
    decoder = json.JSONDecoder()
    gap = r'(?:\s|//[^\r\n]*(?:\r?\n|$))*'

    def assignment(rest, name):
        match = re.match(gap + r'mapCatalogue\.' + name + r'\s*=\s*', rest)
        if not match:
            raise ValueError('Unexpected map readings declaration')
        value, end = decoder.raw_decode(rest, match.end())
        semi = re.match(r'\s*;', rest[end:])
        if not semi:
            raise ValueError('Unexpected map readings assignment')
        return value, rest[end + semi.end():]

    references, rest = assignment(text, 'references')
    readings, rest = assignment(rest, 'readings')
    if not re.fullmatch(gap, rest):
        raise ValueError('Unexpected map readings suffix')
    if not isinstance(references, list) or not references:
        raise ValueError('Unexpected map reading references')
    for ref in references:
        if (not isinstance(ref, list) or len(ref) not in (2, 5)
                or any(not isinstance(value, str) for value in ref)):
            raise ValueError('Unexpected map reading reference')
        yield from json_url(ref[1])
        if len(ref) == 5:
            # Archived editions remain external evidence, not file dependencies.
            list(json_url(ref[3]))

    seen = set()
    required = {'id', 'where', 'quote', 'reply', 'note', 'refs'}
    for reading in json_rows(readings, 'map readings'):
        if not required <= reading.keys() <= required | {'challenge'}:
            raise ValueError('Unexpected map reading fields')
        ident = reading['id']
        if type(ident) is not int or not 1 <= ident <= 999 or ident in seen:
            raise ValueError('Unexpected map reading ID')
        seen.add(ident)
        if not isinstance(reading['where'], list) or not reading['where']:
            raise ValueError('Unexpected map reading locations')
        for where in reading['where']:
            if (not isinstance(where, list) or len(where) != 3
                    or any(not isinstance(value, str) for value in where)):
                raise ValueError('Unexpected map reading location')
            yield from json_url(where[1])
        indices = reading['refs']
        if (not isinstance(indices, list) or not indices
                or any(type(index) is not int or not 0 <= index < len(references)
                       for index in indices)):
            raise ValueError('Unexpected map reading reference indices')
        if not isinstance(reading['note'], str):
            raise ValueError('Unexpected map reading note')
        for field in ('quote', 'reply', 'challenge'):
            if field in reading:
                if not isinstance(reading[field], str):
                    raise ValueError('Unexpected map reading HTML')
                parser = ReadingLinks()
                parser.feed(reading[field])
                parser.close()
                yield from parser.refs


def links(path, text):
    base = 'https://prostostone.github.io' + path
    if path in SEARCH_FILES:
        base = 'https://prostostone.github.io/' if '/supplement-' in path else LIBRARY_BASE
        refs = search_refs(path, text)
    elif path in MAP_CATALOGUE_TARGETS:
        refs = map_catalogue_refs(path, text)
    elif path in MAP_READINGS_FILES:
        refs = map_readings_refs(text)
    elif path in STRUCTURED_JSON_FILES:
        refs = structured_json_refs(path, text)
    elif ARTICLE_MARKDOWN_PATH.fullmatch(path):
        refs = article_markdown_refs(text)
    elif WORKSPACE_DOC_PATH.fullmatch(path):
        base = 'https://prostostone.github.io/workspace/'
        refs = workspace_document_refs(text)
    elif MACHINE_GUIDE_PATH.search(path):
        refs = machine_guide_refs(text)
    elif path.endswith('.html'):
        page = Page()
        page.feed(text)
        page.close()
        if page.jsonld is not None:
            raise ValueError('Unclosed JSON-LD script')
        base = urljoin(base, page.base)
        refs = page.refs
        if path in CRITICISM_CORPORA and page.corpus_sources:
            # Only the exact public same-language source marker is a dependency.
            if page.corpus_sources != ['corpus.html']:
                raise ValueError('Unexpected criticism corpus source marker')
            expected = 'https://prostostone.github.io' + CRITICISM_CORPORA[path]
            if urljoin(base, page.corpus_sources[0]) != expected:
                raise ValueError('Unexpected criticism corpus source route')
            refs.append(expected)
    else:
        refs = styles(text) if path.endswith('.css') else list(scripts(text)) + list(script_source_assignments(text))
    result = set()
    for ref in refs:
        if ref.startswith(('#', 'data:')):
            continue
        url = urlsplit(urljoin(base, ref))
        if url.hostname == 'prostostone.github.io':
            if (path in SEARCH_FILES and path not in CRITICISM_TARGETS and '/supplement-' not in path
                    and not url.path.startswith('/Monophenomenalism/')):
                continue
            target = (workspace_document_target(url) if WORKSPACE_DOC_PATH.fullmatch(path) else None) or unquote(url.path)
            result.add(target + 'index.html' if target.endswith('/') else target)
    result.update(CRITICISM_BUILD_INPUTS.get(path, ()))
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
        cached = old.get(path, {})
        parser_version = (MAP_CATALOGUE_PARSER_VERSION if path in MAP_CATALOGUE_TARGETS
                          else MAP_READINGS_PARSER_VERSION if path in MAP_READINGS_FILES
                          else CRITICISM_PARSER_VERSION if path in CRITICISM_TARGETS
                          else STRUCTURED_JSON_PARSER_VERSION if path in STRUCTURED_JSON_FILES
                          else ARTICLE_MARKDOWN_PARSER_VERSION if ARTICLE_MARKDOWN_PATH.fullmatch(path)
                          else WORKSPACE_DOC_PARSER_VERSION if WORKSPACE_DOC_PATH.fullmatch(path)
                          else MACHINE_GUIDE_PARSER_VERSION if MACHINE_GUIDE_PATH.search(path)
                          else CRITICISM_HOME_PARSER_VERSION if path in CRITICISM_CORPORA
                          else HTML_PARSER_VERSION if path.endswith('.html')
                          else JS_PARSER_VERSION if path.endswith(('.js', '.mjs'))
                          else None)
        if cached.get('sha') == sha and cached.get('parser_version') == parser_version:
            return path, cached
        url = 'https://raw.githubusercontent.com/{}/{}/{}'.format(
            f['repository'], quote(f['branch'], safe=''), quote(f['path']))
        try:
            with urlopen(url, timeout=15) as response:
                raw = response.read()
            if hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest() != sha:
                raise ValueError('snapshot mismatch')
            record = dict(sha=sha, refs=links(path, raw.decode('utf-8')))
            if parser_version is not None:
                record['parser_version'] = parser_version
            return path, record
        except (OSError, ValueError) as err:
            print('::warning::Static references unavailable', path, type(err).__name__)
            return path, None

    sources = sorted(p for p in paths if (p in SEARCH_FILES or p in STRUCTURED_JSON_FILES
                                      or ARTICLE_MARKDOWN_PATH.fullmatch(p)
                                      or WORKSPACE_DOC_PATH.fullmatch(p)
                                      or MACHINE_GUIDE_PATH.search(p)
                                      or p.endswith(('.html','.js','.mjs','.css')))
                     and '/tests/' not in p and '/templates/' not in p
                     and p not in CRITICISM_CORPORA.values())
    with ThreadPoolExecutor(max_workers=6) as pool:
        records = dict(pool.map(read, sources))
    failed = [p for p, record in records.items() if record is None]
    if failed:
        # Never publish a partial replacement; the existing workflow retries.
        raise RuntimeError(f"Incomplete dependency scan ({len(failed)} of {len(sources)} unavailable); previous snapshot retained")
    if any(source in paths for source in CRITICISM_CORPORA.values()):
        for home, source in CRITICISM_CORPORA.items():
            if source not in paths or source not in records.get(home, {}).get('refs', []):
                raise RuntimeError('Incomplete criticism corpus dependency; previous snapshot retained')
    for index, inputs in CRITICISM_BUILD_INPUTS.items():
        if index in paths and (not set(inputs) <= paths.keys()
                               or not set(inputs) <= set(records.get(index, {}).get('refs', []))):
            raise RuntimeError('Incomplete criticism index build dependency; previous snapshot retained')
    out.write_text(json.dumps(records, ensure_ascii=False, separators=(',', ':\u0020'), indent=1)+'\n')
    print('Static references scanned:', len(records), 'of', len(sources))
