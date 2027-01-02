import hashlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.dependencies import (links, SEARCH_FILES, search_refs, scan,
                                  MAP_CATALOGUE_PARSER_VERSION, CRITICISM_PARSER_VERSION,
                                  MAP_READINGS_FILES, MAP_READINGS_PARSER_VERSION,
                                  STRUCTURED_JSON_FILES, STRUCTURED_JSON_PARSER_VERSION,
                                  ARTICLE_MARKDOWN_PARSER_VERSION, HTML_PARSER_VERSION,
                                  MACHINE_GUIDE_PARSER_VERSION,
                                  WORKSPACE_DOC_PARSER_VERSION, CRITICISM_HOME_PARSER_VERSION, JS_PARSER_VERSION)


def footer_fixture():
    return {'version': 1, 'groups': [{
        'ru': 'Экосистема', 'en': 'Ecosystem', 'note': '/not-a-dependency.html',
        'links': [
            {'ru': 'Проекты', 'en': 'Projects', 'ruUrl': '/', 'enUrl': '/en/'},
            {'ru': 'Общие', 'en': 'Common', 'url': '/projects/catalog.json'},
            {'ru': 'ВС', 'en': 'Workspace',
             'ruUrl': '/workspace/#lang=ru&section=start',
             'enUrl': '/workspace/#lang=en&section=start'},
            {'ru': 'Внешняя ссылка', 'en': 'External',
             'url': 'https://example.org/source', 'external': True},
        ],
    }]}


class FooterDependencyTests(unittest.TestCase):
    def test_footer_links_use_explicit_fields_only(self):
        self.assertEqual(links('/assets/ecosystem-footer-links.json', json.dumps(footer_fixture())),
                         ['/en/index.html', '/index.html', '/projects/catalog.json',
                          '/workspace/index.html'])

    def test_footer_links_reject_invalid_schema_and_urls(self):
        bad_fields = (
            {'url': '/common/', 'ruUrl': '/missing/'},
            {'ruUrl': '/only-one/'},
            {'url': '//example.org/path'},
            {'url': 'https://example.org/path'},
            {'url': '/local/', 'external': True},
            {'url': 'https://prostostone.github.io/', 'external': True},
            {'url': '/local/', 'external': 'false'},
            {'url': 123},
            {'url': '/contains whitespace'},
        )
        for fields in bad_fields:
            with self.subTest(fields=fields):
                data = footer_fixture()
                data['groups'][0]['links'][0] = {'ru': 'Ссылка', 'en': 'Link', **fields}
                with self.assertRaises(ValueError):
                    links('/assets/ecosystem-footer-links.json', json.dumps(data))
        for data in ({'version': True, 'groups': []}, {'version': 1, 'groups': []},
                     {'version': 1, 'groups': [{'ru': 'Группа', 'links': []}]}):
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    links('/assets/ecosystem-footer-links.json', json.dumps(data))


class SearchDependencyTests(unittest.TestCase):
    def test_primary_index_uses_library_base_and_deduplicates(self):
        for language, filename in (('ru', 'model-2.html'), ('en', 'model_en-2.html')):
            data = {
                'sections': [
                    ['model', 'Title', filename + '#consequence-1-1', ['not-a-link.html']],
                    ['model', 'Title', filename + '#consequence-1-2', ['text']],
                ],
                'faq': [['Question', filename + '#consequence-1-1', ['alias.html'], 'note']],
            }
            self.assertEqual(links('/search/data/' + language + '.json', json.dumps(data)),
                             ['/Monophenomenalism/' + filename])

    def test_extra_indexes_both_languages(self):
        data = {
            'ru': [['Question', 'model-1.html#section', [], 'note']],
            'en': [['Question', 'model_en-1.html#section', [], 'note']],
        }
        self.assertEqual(links('/search/data/extra.json', json.dumps(data)),
                         ['/Monophenomenalism/model-1.html', '/Monophenomenalism/model_en-1.html'])

    def test_supplement_paths_resolve_to_their_own_sites(self):
        data = {'docs': [
            ['Justresearch', 'Title', '/Justresearch/en/01.html', 'text'],
            ['article', 'Title', '/yavlenie/en/start/', 'text'],
            ['article', 'Title', 'https://external.example/file.html', 'text'],
        ], 'terms': {'ignore.html': [1, 2]}}
        self.assertEqual(links('/search/data/supplement-en.json', json.dumps(data)),
                         ['/Justresearch/en/01.html', '/yavlenie/en/start/index.html'])

    def test_criticism_indexes_map_ids_to_their_language_catalogue(self):
        rows = [
            ['001', 'A title', 'keywords', ['https://ignore.example/'], ['text']],
            ['002', 'Other title', 'keywords', ['not-a-link.html'], []],
        ]
        for lang, target in (('ru', '/objections/index.html'), ('en', '/objections/en/index.html')):
            index = '/search/data/criticism-' + lang + '.json'
            self.assertIn(index, SEARCH_FILES)
            suffix = '' if lang == 'ru' else 'en/'
            inputs = ['/mapobjections/' + suffix + 'catalog.js',
                      '/objections/' + suffix + 'corpus.html',
                      '/search/data/criticism-queries.json']
            self.assertEqual(links(index, json.dumps(rows)), sorted([target] + inputs))
            self.assertEqual(links(index, '[]'), inputs)

    def test_criticism_map_rows_add_the_correct_language_map(self):
        for lang, suffix in (('ru', ''), ('en', 'en/')):
            index = '/search/data/criticism-' + lang + '.json'
            legacy = ['001', 'title', 'keywords', []]
            legacy_summary = ['002', 'title', 'keywords', [], []]
            mapped = ['003', 'title', 'keywords', [], [], ['question', 'answer']]
            data = json.dumps([legacy, legacy_summary, mapped])
            self.assertEqual(list(search_refs(index, data)),
                             ['/objections/' + suffix + '#cr-001',
                              '/objections/' + suffix + '#cr-002',
                              '/objections/' + suffix + '#list/cr-003',
                              '/mapobjections/' + suffix + '#read-CR-003'])
            self.assertEqual(links(index, data),
                             ['/mapobjections/' + suffix + 'catalog.js',
                              '/mapobjections/' + suffix + 'index.html',
                              '/objections/' + suffix + 'corpus.html',
                              '/objections/' + suffix + 'index.html',
                              '/search/data/criticism-queries.json'])

    def test_criticism_index_rejects_unexpected_schema(self):
        index = '/search/data/criticism-ru.json'
        row = ['001', 'title', 'keywords', []]
        for data in ({'docs': [row]}, [['001']], [[1, 'title', 'keywords', []]],
                     [['001/path', 'title', 'keywords', []]], [row, row],
                     [['001', 'title', 'keywords', 'not an array']],
                     [row + [[], ['question']]], [row + [[], ['question', 1]]],
                     [row + [[], ['question', 'answer', 'extra']]],
                     [row + [[], 'not an array']], [row + [[], ['question', 'answer'], []]]):
            with self.subTest(data=data), self.assertRaises(ValueError):
                links(index, json.dumps(data))

    def test_notes_and_query_fixtures_are_not_index_sources(self):
        self.assertNotIn('/search/data/notes.json', SEARCH_FILES)
        self.assertNotIn('/search/tests/query-cases.json', SEARCH_FILES)

    def test_html_still_uses_document_base(self):
        self.assertEqual(links('/search/questions-en.html', '<a href="../Monophenomenalism/model_en-2.html#x">read</a>'),
                         ['/Monophenomenalism/model_en-2.html'])


def map_catalogue(sources, items):
    return ('const mapCatalogue = ' + json.dumps({'sources': sources}) + ';\n'
            'mapCatalogue.items = ' + json.dumps(items) + ';\n')


class MapCatalogueTests(unittest.TestCase):
    def test_explicit_references_only_and_language_correct_articles(self):
        for language, suffix, target in (('ru', '', '/objections/'), ('en', '/en', '/objections/en/')):
            with self.subTest(language=language):
                root = 'https://prostostone.github.io'
                library = '/Monophenomenalism/model' + ('_en' if language == 'en' else '') + '-2.html'
                path = '/mapobjections' + suffix + '/catalog.js'
                sources = [
                    ['Title', root + library + '#consequence-1-1', 'https://github.com/proof'],
                    ['Title', root + library + '#consequence-1-2', root + '/ignore-pinned.html'],
                    ['Pinned source', 'https://github.com/proof', ''],
                    ['Further reading', root + '/Justresearch' + suffix + '/', ''],
                ]
                items = [
                    {'id': ident, 'article': root + target + '#list/cr-' + f'{ident:03d}',
                     'canonicalArticle': root + target + f'cr-{ident:03d}.html',
                     'a': root + '/ignore-prose.html'} for ident in (1, 2)
                ]
                self.assertEqual(links(path, map_catalogue(sources, items)),
                                 sorted([library, '/Justresearch' + suffix + '/index.html', target + 'index.html',
                                         target + 'cr-001.html', target + 'cr-002.html']))

    def test_unexpected_schema_and_wrong_article_fail_closed(self):
        path = '/mapobjections/catalog.js'
        sources = [['Title', 'https://prostostone.github.io/work.html', '']]
        item = {'id': 1, 'article': 'https://prostostone.github.io/objections/#list/cr-001',
                'canonicalArticle': 'https://prostostone.github.io/objections/cr-001.html'}
        inputs = [
            'const mapCatalogue = {};',
            map_catalogue([], [item]),
            map_catalogue([['Title']], [item]),
            map_catalogue(sources, []),
            map_catalogue(sources, [item, item]),
            map_catalogue(sources, [{'article': item['article']}]),
            map_catalogue(sources, [{'id': True, 'article': item['article']}]),
            map_catalogue(sources, [{'id': 2, 'article': item['article']}]),
            map_catalogue(sources, [{'id': 1}]),
            map_catalogue(sources, [{**item, 'article': item['article'].replace('/objections/', '/objections/en/')}]),
            map_catalogue(sources, [{'id': 1, 'article': item['article']}]),
            map_catalogue(sources, [{**item, 'canonicalArticle': item['canonicalArticle'].replace('/objections/', '/objections/en/')}]),
            map_catalogue(sources, [{**item, 'canonicalArticle': item['canonicalArticle'].replace('001', '002')}]),
            map_catalogue(sources, [{**item, 'canonicalArticle': item['article']}]),
            map_catalogue(sources, [item]) + 'runCode();',
        ]
        for malformed in inputs:
            with self.subTest(malformed=malformed), self.assertRaises(ValueError):
                links(path, malformed)

def map_readings(references, readings):
    return ('// References\nmapCatalogue.references = ' + json.dumps(references) + ';\n'
            '// Displayed readings\nmapCatalogue.readings = ' + json.dumps(readings) + ';\n')


def reading_fixture():
    root = 'https://prostostone.github.io'
    references = [
        ['Link', root + '/work.html#1', 'Title', root + '/ignore-pinned.html', 'Archive title'],
        ['Duplicate file', root + '/work.html#2'],
        ['External', 'https://example.org/article'],
    ]
    readings = [{'id': 1, 'where': [['Location', root + '/where/', 'Title']],
                 'quote': '<a href="' + root + '/quote.html#x">quoted</a>',
                 'reply': '<a href="' + root + '/reply.html">reply</a> '
                          '<p>' + root + '/ignore-prose.html</p>',
                 'challenge': '<a href="' + root + '/challenge.html">test</a>',
                 'note': root + '/ignore-note.html', 'refs': [0, 1, 2, 1]}]
    return references, readings


class MapReadingsTests(unittest.TestCase):
    def test_explicit_addresses_and_href_only_for_both_languages(self):
        references, readings = reading_fixture()
        for path in MAP_READINGS_FILES:
            with self.subTest(path=path):
                self.assertEqual(links(path, map_readings(references, readings)),
                                 ['/challenge.html', '/quote.html', '/reply.html',
                                  '/where/index.html', '/work.html'])

    def test_unexpected_schema_fails_closed_without_executing(self):
        path = '/mapobjections/readings.js'
        references, readings = reading_fixture()
        reading = readings[0]
        malformed = [
            map_readings([], readings),
            map_readings([['Title', 1]], readings),
            map_readings(references, []),
            map_readings(references, [reading, reading]),
            map_readings(references, [{**reading, 'id': True}]),
            map_readings(references, [{**reading, 'where': [['Only title']]}]),
            map_readings(references, [{**reading, 'refs': [3]}]),
            map_readings(references, [{**reading, 'refs': [True]}]),
            map_readings(references, [{**reading, 'quote': 1}]),
            map_readings(references, [{**reading, 'reply': '<a href="javascript:evil()">bad</a>'}]),
            map_readings(references, readings) + 'runCode();',
        ]
        for source in malformed:
            with self.subTest(source=source[:60]), self.assertRaises(ValueError):
                links(path, source)


ROOT = 'https://prostostone.github.io'


def lang_urls(path):
    return {'ru': ROOT + path + '/ru/', 'en': ROOT + path + '/en/'}


def project_fixture():
    return {
        'schema_version': 1, 'home': ROOT + '/', 'home_en': ROOT + '/en/',
        'catalog': ROOT + '/', 'root_index': ROOT + '/llms.txt',
        'primary_library': ROOT + '/Monophenomenalism/',
        'primary_index': ROOT + '/Monophenomenalism/llms.txt',
        'primary_catalog': ROOT + '/Monophenomenalism/corpus.json',
        'root_guides': lang_urls('/guides'),
        'publication_catalogs': {k: ROOT + '/' + k + '.html'
                                 for k in ('preprints', 'zenodo', 'philarchive')},
        'description': ROOT + '/ignore-prose.html',
        'works': [{k: lang_urls('/' + k) for k in ('urls', 'txt', 'pdf', 'local_reading_edition')}],
        'projects': [{
            'urls': lang_urls('/project'), 'llms': lang_urls('/index'),
            'guides': lang_urls('/help'), 'text_urls': lang_urls('/text'),
            'graph_data': lang_urls('/graph'),
            'data': {**lang_urls('/data'), 'format': ROOT + '/ignore-format.html'},
            'descEn': ROOT + '/ignore-description.html',
        }]
    }


def corpus_fixture():
    return {
        'schemaVersion': 1, 'baseUrl': ROOT + '/Monophenomenalism/',
        'projectCatalog': ROOT + '/projects/catalog.json',
        'sourceGuides': {**lang_urls('/source'), 'index': ROOT + '/source/llms.txt'},
        'publicationCatalogs': {k: ROOT + '/' + k + '.html'
                                for k in ('preprints', 'zenodo', 'philarchive')},
        'works': [{
            'editions': [{
                'fullText': ROOT + '/Monophenomenalism/model_ru.txt',
                'pdf': ROOT + '/Monophenomenalism/Work%20RU.pdf',
                'htmlParts': [ROOT + '/Monophenomenalism/model-1.html#section',
                              ROOT + '/Monophenomenalism/model-1.html#other'],
                'fullHtml': ROOT + '/Monophenomenalism/model.html',
                'description': ROOT + '/ignore-prose.html',
            }, {
                'fullText': ROOT + '/Monophenomenalism/model_en.txt',
                'pdf': ROOT + '/Monophenomenalism/Work%20EN.pdf',
                'htmlParts': [ROOT + '/Monophenomenalism/model_en-1.html'],
            }],
            'archiveLinks': [{'recordUrl': 'https://external.example/archive',
                              'fileUrl': 'https://external.example/file.pdf'}],
        }]
    }


def semantic_fixture(path):
    data = {
        'nodes': [
            {'id': 'a', 'page': ROOT + '/work.html#one', 'en': ROOT + '/work_en.html',
             'notes': ROOT + '/ignore-notes.html'},
            {'id': 'new', 'page': '', 'en': ''},
            {'id': 'b', 'page': ROOT + '/work.html#two', 'en': 'https://external.example/work'},
        ],
        'edges': [['a', 'b', ROOT + '/ignore-edge.html']],
        'theses': [ROOT + '/ignore-thesis.html'],
    }
    if path.endswith('-en.json'):
        for node in data['nodes']:
            node['ru'] = ROOT + '/work_ru.html' if node['id'] != 'new' else ''
    return data


class StructuredJsonTests(unittest.TestCase):
    def test_project_catalogue_reads_only_known_url_fields(self):
        data = project_fixture()
        data['projects'][0]['guides']['en'] = 'https://external.example/guide'
        refs = links('/projects/catalog.json', json.dumps(data))
        expected = ['/index.html', '/en/index.html', '/llms.txt', '/Monophenomenalism/index.html',
                    '/Monophenomenalism/llms.txt', '/Monophenomenalism/corpus.json',
                    '/preprints.html', '/zenodo.html', '/philarchive.html']
        for field in ('guides', 'urls', 'txt', 'pdf', 'local_reading_edition',
                      'project', 'index', 'text', 'graph', 'data'):
            expected.extend('/' + field + '/' + lang + '/index.html' for lang in ('ru', 'en'))
        expected.append('/help/ru/index.html')
        self.assertEqual(refs, sorted(expected))

    def test_project_catalogue_optional_author_profile_pair(self):
        data = project_fixture()
        original = links('/projects/catalog.json', json.dumps(data))
        data['author_profile'] = {'ru': ROOT + '/author/', 'en': ROOT + '/en/author/'}
        self.assertEqual(links('/projects/catalog.json', json.dumps(data)),
                         sorted(original + ['/author/index.html', '/en/author/index.html']))
        data['author_profile'] = {'ru': ROOT + '/author/'}
        with self.assertRaises(ValueError):
            links('/projects/catalog.json', json.dumps(data))

    def test_project_catalogue_optional_project_sitemap(self):
        data = project_fixture()
        original = links('/projects/catalog.json', json.dumps(data))
        data['sitemap'] = ROOT + '/ignore-root-sitemap.xml'
        data['works'][0]['sitemap'] = ROOT + '/ignore-work-sitemap.xml'
        data['projects'][0]['data']['sitemap'] = ROOT + '/ignore-nested-sitemap.xml'
        self.assertEqual(links('/projects/catalog.json', json.dumps(data)), original)
        data['projects'][0]['sitemap'] = ROOT + '/objections/sitemap.xml'
        self.assertEqual(links('/projects/catalog.json', json.dumps(data)),
                         sorted(original + ['/objections/sitemap.xml']))
        data['projects'][0]['sitemap'] = 'https://external.example/sitemap.xml'
        self.assertEqual(links('/projects/catalog.json', json.dumps(data)), original)

    def test_project_catalogue_rejects_invalid_project_sitemap(self):
        for invalid in (None, '', '/relative-sitemap.xml', 42,
                        {'url': ROOT + '/sitemap.xml'}, ROOT + '/bad sitemap.xml'):
            with self.subTest(invalid=invalid):
                data = project_fixture()
                data['projects'][0]['sitemap'] = invalid
                with self.assertRaises(ValueError):
                    links('/projects/catalog.json', json.dumps(data))

    def test_project_catalogue_reads_explicit_objection_readings(self):
        data = project_fixture()
        original = links('/projects/catalog.json', json.dumps(data))
        data['projects'][0]['data']['readings'] = {
            'ru': ROOT + '/mapobjections/readings.js',
            'en': ROOT + '/mapobjections/en/readings.js',
            'note': ROOT + '/ignore-note.html',
        }
        self.assertEqual(links('/projects/catalog.json', json.dumps(data)),
                         sorted(original + ['/mapobjections/readings.js',
                                            '/mapobjections/en/readings.js']))

    def test_project_catalogue_rejects_invalid_objection_readings(self):
        for invalid in ({'ru': ROOT + '/readings.js'}, None,
                        {'ru': '', 'en': ROOT + '/en/readings.js'},
                        {'ru': ROOT + '/readings.js', 'en': 42}):
            with self.subTest(invalid=invalid):
                data = project_fixture()
                data['projects'][0]['data']['readings'] = invalid
                with self.assertRaises(ValueError):
                    links('/projects/catalog.json', json.dumps(data))

    def test_primary_corpus_reads_known_edition_and_guide_fields(self):
        refs = links('/Monophenomenalism/corpus.json', json.dumps(corpus_fixture()))
        expected = ['/Monophenomenalism/index.html', '/projects/catalog.json',
                    '/source/ru/index.html', '/source/en/index.html', '/source/llms.txt',
                    '/preprints.html', '/zenodo.html', '/philarchive.html']
        expected.extend('/Monophenomenalism/' + name for name in
                        ('model_ru.txt', 'Work RU.pdf', 'model-1.html', 'model.html',
                         'model_en.txt', 'Work EN.pdf', 'model_en-1.html'))
        self.assertEqual(refs, sorted(expected))

    def test_semantic_maps_use_node_language_links_only(self):
        for path in ('/map/map-data.json', '/map/map-data-en.json'):
            expected = ['/work.html', '/work_en.html']
            if path.endswith('-en.json'):
                expected.append('/work_ru.html')
            with self.subTest(path=path):
                self.assertEqual(links(path, json.dumps(semantic_fixture(path))), sorted(expected))

    def test_structured_sources_reject_malformed_relevant_fields(self):
        catalogue = project_fixture()
        catalogue['projects'][0]['data']['ru'] = {'bad': 'shape'}
        corpus = corpus_fixture()
        corpus['works'][0]['editions'][0]['htmlParts'] = 'not a list'
        sem = semantic_fixture('/map/map-data.json')
        sem['nodes'][0]['page'] = 'not an absolute URL'
        sem_en = semantic_fixture('/map/map-data-en.json')
        del sem_en['nodes'][0]['ru']
        for path, data in (
            ('/projects/catalog.json', catalogue),
            ('/Monophenomenalism/corpus.json', corpus),
            ('/map/map-data.json', sem),
            ('/map/map-data-en.json', sem_en),
        ):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    links(path, json.dumps(data))
                with self.assertRaises(ValueError):
                    links(path, '{}')



class ArticleMarkdownTests(unittest.TestCase):
    def test_explicit_links_match_publisher_rules_and_deduplicate(self):
        for suffix, work in (('', 'working_map-1.html'), ('en/', 'working_map_en-1.html')):
            with self.subTest(suffix=suffix):
                path = '/yavlenie/content/' + suffix + 'article.md'
                article = (
                    '[metadata](/ignore.html)\nDescription\nArticle\n2026-12-28\n'
                    '[Working Map](https://prostostone.github.io/Monophenomenalism/' + work + '#one)\n'
                    '[Again](/Monophenomenalism/' + work + '#two)\n'
                    '[Related](/yavlenie/' + suffix + 'start/)\n'
                    '[External](https://example.com/elsewhere) [Local](#note)\n'
                    '[Not rendered](../ignore.html) https://prostostone.github.io/ignore-prose.html\n'
                )
                self.assertEqual(links(path, article), sorted([
                    '/Monophenomenalism/' + work, '/yavlenie/' + suffix + 'start/index.html']))

    def test_bad_article_header_fails_closed(self):
        with self.assertRaises(ValueError):
            links('/yavlenie/content/article.md', 'Incomplete heading')


class MachineGuideTests(unittest.TestCase):
    def test_plain_and_markdown_links_use_local_file_targets(self):
        text = """
[English map](https://prostostone.github.io/map/en.html#node).
https://prostostone.github.io/map/en.html?version=2
(https://prostostone.github.io/search/)
«https://prostostone.github.io/Monophenomenalism.»
<https://prostostone.github.io/Monophenomenalism/model_ru.txt>
[Other](https://example.org/not-local.html)
https://prostostone.github.io.example.org/not-local.html
https://prostostone.github.io/ai_guide_en.txt
"""
        self.assertEqual(links('/ai_guide_en.txt', text), [
            '/Monophenomenalism/index.html',
            '/Monophenomenalism/model_ru.txt',
            '/map/en.html',
            '/search/index.html',
        ])


class WorkspaceDocumentTests(unittest.TestCase):
    def test_workspace_markdown_links_and_plain_urls(self):
        text = '''[Rules](docs/writing.md) [Self](AGENTS.md)
[File](registry/files.json) [Again](/workspace/registry/files.json)
https://prostostone.github.io/map/ and https://prostostone.github.io/Monophenomenalism/model_ru.txt.
[External](https://example.org/no) https://prostostone.github.io.example.org/no
`https://prostostone.github.io/ignore-inline.html`
```md
[Example](https://prostostone.github.io/ignore-code.html)
```
Plain docs/ignore.md is not a link.
'''
        self.assertEqual(links('/workspace/AGENTS.md', text), [
            '/Monophenomenalism/model_ru.txt', '/map/index.html',
            '/workspace/docs/writing.md', '/workspace/registry/files.json'])

    def test_workspace_document_routes_use_source_files(self):
        for lang in ('ru', 'en'):
            with self.subTest(lang=lang):
                text = ('[Rules](https://prostostone.github.io/workspace/#lang=' + lang
                        + '&section=writing)\n[Inventory](https://prostostone.github.io/workspace/#lang=' + lang
                        + '&section=files&repository=ProstoStone%2Fworkspace)\n')
                self.assertEqual(links('/workspace/docs/' + lang + '/workflows.md', text),
                                 ['/workspace/docs/writing.md', '/workspace/registry/files.json'])
        for lang in ('ru','en'):
            self.assertEqual(links('/workspace/docs/' + lang + '/workflows.md',
                                   ROOT + '/workspace/#lang=' + lang + '&section=works&q=working_map_en.html&work=working-map'),
                             ['/workspace/registry/work-update-plans.json'])
        for fragment in ('lang=ru&section=works&repository=abc',
                         'lang=ru&section=works&work=x&work=y',
                         'lang=ru&section=writing&section=files', 'lang=unknown&section=writing',
                         'lang=ru&section=writing&q=x', 'lang=ru&section=unknown'):
            self.assertEqual(links('/workspace/docs/ru/workflows.md',
                                   ROOT + '/workspace/#' + fragment), ['/workspace/index.html'])


class HtmlJsonLdTests(unittest.TestCase):
    def test_explicit_relationships_merge_with_regular_links(self):
        for suffix in ('', '_en'):
            with self.subTest(suffix=suffix):
                root = ROOT + '/Monophenomenalism/'
                path = '/Monophenomenalism/model' + suffix + '-1.html'
                full = root + 'model' + suffix + '.html'
                txt = root + 'model' + suffix + '.txt'
                pdf = root + 'Work%20' + ('EN' if suffix else 'RU') + '.pdf'
                data = {
                    '@context': ROOT + '/ignore-context.json',
                    'url': ROOT + '/ignore-self.html',
                    'description': ROOT + '/ignore-description.html',
                    'author': {'url': ROOT + '/ignore-author.html'},
                    'isPartOf': {'url': full},
                    'encoding': [{'contentUrl': txt}, {'contentUrl': pdf},
                                 {'contentUrl': 'https://external.example/file.pdf'}],
                }
                html = ('<a href="' + txt + '">TXT</a>'
                        '<script type="application/ld+json">' + json.dumps(data) + '</script>'
                        '<script src="/ordinary.js"></script>')
                self.assertEqual(links(path, html), sorted([
                    full.removeprefix(ROOT), txt.removeprefix(ROOT),
                    pdf.removeprefix(ROOT).replace('%20', ' '), '/ordinary.js']))

    def test_graph_and_object_encoding_only(self):
        data = {'@graph': [
            {'isPartOf': [{'@id': ROOT + '/whole/'}, {'url': ROOT + '/whole/#x'}]},
            {'encoding': {'contentUrl': ROOT + '/one.pdf'}},
            {'author': {'isPartOf': {'url': ROOT + '/ignore-author-relation.html'}}},
        ]}
        html = ('<script type="application/ld+json">' + json.dumps(data) + '</script>'
                '<script type="application/json">{"isPartOf":{"url":"' + ROOT + '/ignore.html"}}</script>')
        self.assertEqual(links('/part.html', html), ['/one.pdf', '/whole/index.html'])

    def test_broken_jsonld_is_not_a_partial_graph(self):
        for html in ('<script type="application/ld+json">{bad}</script>',
                     '<script type="application/ld+json">{"isPartOf":{}}'):
            with self.subTest(html=html), self.assertRaises(ValueError):
                links('/part.html', html)


class CriticismCorpusLinksTests(unittest.TestCase):
    def test_home_marker_only_for_own_corpus_and_canonical_links(self):
        raw = '<div id="corpus" data-corpus-source="corpus.html"><a href="cr-001.html">CR-001</a></div>'
        for lang in ('', 'en/'):
            base = '/objections/' + lang
            self.assertEqual(links(base + 'index.html', raw),
                             [base + 'corpus.html', base + 'cr-001.html'])
        self.assertEqual(links('/other/index.html', raw), ['/other/cr-001.html'])

    def test_invalid_marker_cannot_point_outside_same_language_corpus(self):
        for marker in ('../corpus.html', 'https://external.example/corpus.html',
                       'corpus.html?version=1', 'corpus.html#cr-001', ''):
            with self.subTest(marker=marker), self.assertRaises(ValueError):
                links('/objections/en/index.html',
                      '<div id="corpus" data-corpus-source="' + marker + '">')
        for html in ('<div id="corpus" data-corpus-source="corpus.html" data-corpus-source="corpus.html">',
                     '<base href="/"><div id="corpus" data-corpus-source="corpus.html">'):
            with self.subTest(html=html), self.assertRaises(ValueError):
                links('/objections/index.html', html)


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.previous_cwd = os.getcwd()
        os.chdir(self.temp.name)
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(os.chdir, self.previous_cwd)
        Path('registry').mkdir()
        Path('registry/repositories.json').write_text(json.dumps({
            'repositories': [{'name': 'prostostone.github.io',
                              'website': 'https://prostostone.github.io/'}]
        }))
        self.out = Path('registry/dependencies.json')
        self.original = {'/a.html': {'sha': 'old', 'refs': ['/work.html']},
                         '/b.html': {'sha': 'B', 'refs': ['/other.html'],
                                     'parser_version': HTML_PARSER_VERSION}}
        self.out.write_text(json.dumps(self.original))
        self.raw = b'<a href="new.html">new</a>'
        self.sha = hashlib.sha1(b'blob %d\0' % len(self.raw) + self.raw).hexdigest()
        self.files = [{'repository': 'ProstoStone/prostostone.github.io',
                       'branch': 'main', 'path': 'a.html', 'sha': self.sha},
                      {'repository': 'ProstoStone/prostostone.github.io',
                       'branch': 'main', 'path': 'b.html', 'sha': 'B'}]

    def test_literal_dynamic_script_dependency_and_cached_source(self):
        path = '/portal-return.js'
        raw = b"const analytics=document.createElement('script');analytics.src='/assets/ecosystem-analytics.js';analytics.async=true;document.head.appendChild(analytics);"
        sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
        file = {'repository': 'ProstoStone/prostostone.github.io', 'branch': 'main',
                'path': path[1:], 'sha': sha}
        self.out.write_text(json.dumps({path: {'sha': sha, 'refs': []}}))
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(raw)) as read:
            scan([file]); read.assert_called_once()
        expected = {'sha': sha, 'refs': ['/assets/ecosystem-analytics.js'],
                    'parser_version': JS_PARSER_VERSION}
        self.assertEqual(json.loads(self.out.read_text())[path], expected)
        with patch('scripts.dependencies.urlopen', side_effect=AssertionError('cache should be used')):
            scan([file])
        self.assertEqual(json.loads(self.out.read_text())[path], expected)

    def test_dynamic_script_parser_does_not_infer_ambiguous_or_non_script_sources(self):
        source = ("const script=document.createElement('script');script.src='/assets/loader.mjs?v=2';"
                  "script.src='./ambiguous.js';script.src='/partial.js'+suffix;"
                  "script.src='//external.example/script.js';"
                  "const image=document.createElement('img');image.src='/not-script.js';"
                  "other.src='/not-constructed.js';")
        self.assertEqual(links('/loader.js', source), ['/assets/loader.mjs'])

    def test_partial_scan_keeps_previous_snapshot(self):
        before = self.out.read_bytes()
        with patch('scripts.dependencies.urlopen', side_effect=TimeoutError('temporary')):
            with self.assertRaisesRegex(RuntimeError, 'Incomplete dependency scan'):
                scan(self.files)
        self.assertEqual(self.out.read_bytes(), before)

    def test_mismatched_blob_keeps_previous_snapshot(self):
        before = self.out.read_bytes()
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(b'wrong')):
            with self.assertRaisesRegex(RuntimeError, 'Incomplete dependency scan'):
                scan(self.files)
        self.assertEqual(self.out.read_bytes(), before)

    def test_malformed_criticism_index_keeps_previous_snapshot(self):
        before = self.out.read_bytes()
        raw = b'[["not-an-id", "title", "keywords", []]]'
        sha = hashlib.sha1(b'blob %d\\0' % len(raw) + raw).hexdigest()
        file = {'repository': 'ProstoStone/prostostone.github.io', 'branch': 'main',
                'path': 'search/data/criticism-ru.json', 'sha': sha}
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(raw)):
            with self.assertRaisesRegex(RuntimeError, 'Incomplete dependency scan'):
                scan([file])
        self.assertEqual(self.out.read_bytes(), before)

    def criticism_index_fixture(self):
        path = '/search/data/criticism-en.json'
        raw = json.dumps([['001', 'title', 'keywords', [], [], ['question', 'answer']]]).encode()
        sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
        files = [{'repository': 'ProstoStone/prostostone.github.io', 'branch': 'main',
                  'path': path[1:], 'sha': sha}]
        cache = {path: {'sha': sha, 'refs': ['/objections/en/index.html'],
                        'parser_version': 1}}

        def source(path, refs=None, parser_version=None):
            files.append({'repository': 'ProstoStone/prostostone.github.io',
                          'branch': 'main', 'path': path[1:], 'sha': path})
            if refs is not None:
                cache[path] = {'sha': path, 'refs': refs,
                               'parser_version': parser_version}

        for suffix in ('', 'en/'):
            base = '/objections/' + suffix
            source(base + 'corpus.html')
            source(base + 'index.html', [base + 'corpus.html'],
                   CRITICISM_HOME_PARSER_VERSION)
        source('/mapobjections/en/catalog.js', [], MAP_CATALOGUE_PARSER_VERSION)
        source('/search/data/criticism-queries.json')
        self.out.write_text(json.dumps(cache))
        return path, raw, sha, files

    def test_criticism_cache_invalidates_only_old_parser_records(self):
        path, raw, sha, files = self.criticism_index_fixture()
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(raw)) as read:
            scan(files)
            read.assert_called_once()
        expected = {'sha': sha, 'refs': [
            '/mapobjections/en/catalog.js', '/mapobjections/en/index.html',
            '/objections/en/corpus.html', '/objections/en/index.html',
            '/search/data/criticism-queries.json'],
            'parser_version': CRITICISM_PARSER_VERSION}
        self.assertEqual(json.loads(self.out.read_text())[path], expected)
        with patch('scripts.dependencies.urlopen', side_effect=AssertionError('cache should be used')):
            scan(files)
        self.assertEqual(json.loads(self.out.read_text())[path], expected)

    def test_missing_criticism_index_input_keeps_previous_snapshot(self):
        path, raw, sha, files = self.criticism_index_fixture()
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(raw)):
            scan(files)
        before = self.out.read_bytes()
        for missing in ('/mapobjections/en/catalog.js', '/objections/en/corpus.html',
                        '/search/data/criticism-queries.json'):
            with self.subTest(missing=missing):
                incomplete = [file for file in files if '/' + file['path'] != missing]
                with patch('scripts.dependencies.urlopen',
                           side_effect=AssertionError('cache should be used')):
                    with self.assertRaisesRegex(RuntimeError, 'Incomplete criticism .* dependency'):
                        scan(incomplete)
                self.assertEqual(self.out.read_bytes(), before)

    def test_catalogue_cache_invalidates_only_old_parser_records(self):
        path = '/mapobjections/catalog.js'
        raw = map_catalogue(
            [['Title', 'https://prostostone.github.io/work.html', '']],
            [{'id': 1, 'article': 'https://prostostone.github.io/objections/#list/cr-001',
              'canonicalArticle': 'https://prostostone.github.io/objections/cr-001.html'}]
        ).encode()
        sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
        file = {'repository': 'ProstoStone/prostostone.github.io', 'branch': 'main',
                'path': 'mapobjections/catalog.js', 'sha': sha}
        self.out.write_text(json.dumps({path: {'sha': sha, 'refs': ['/objections/index.html', '/work.html'],
                                                'parser_version': MAP_CATALOGUE_PARSER_VERSION - 1}}))
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(raw)) as read:
            scan([file])
            read.assert_called_once()
        expected = {'sha': sha, 'refs': ['/objections/cr-001.html', '/objections/index.html', '/work.html'],
                    'parser_version': MAP_CATALOGUE_PARSER_VERSION}
        self.assertEqual(json.loads(self.out.read_text())[path], expected)
        with patch('scripts.dependencies.urlopen', side_effect=AssertionError('cache should be used')):
            scan([file])
        self.assertEqual(json.loads(self.out.read_text())[path], expected)

    def test_map_readings_cache_invalidates_old_generic_js_records(self):
        path = '/mapobjections/en/readings.js'
        raw = map_readings(*reading_fixture()).encode()
        sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
        file = {'repository': 'ProstoStone/prostostone.github.io', 'branch': 'main',
                'path': path.lstrip('/'), 'sha': sha}
        self.out.write_text(json.dumps({path: {'sha': sha, 'refs': []}}))
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(raw)) as read:
            scan([file])
            read.assert_called_once()
        expected = {'sha': sha, 'refs': links(path, raw.decode()),
                    'parser_version': MAP_READINGS_PARSER_VERSION}
        self.assertEqual(json.loads(self.out.read_text())[path], expected)
        with patch('scripts.dependencies.urlopen', side_effect=AssertionError('cache should be used')):
            scan([file])
        self.assertEqual(json.loads(self.out.read_text())[path], expected)

    def test_bad_map_readings_keeps_previous_snapshot(self):
        before = self.out.read_bytes()
        raw = b'mapCatalogue.references = [];'
        sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
        file = {'repository': 'ProstoStone/prostostone.github.io', 'branch': 'main',
                'path': 'mapobjections/readings.js', 'sha': sha}
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(raw)):
            with self.assertRaisesRegex(RuntimeError, 'Incomplete dependency scan'):
                scan([file])
        self.assertEqual(self.out.read_bytes(), before)

    def test_bad_map_catalogue_keeps_previous_snapshot(self):
        before = self.out.read_bytes()
        raw = b'const mapCatalogue = {};'
        sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
        file = {'repository': 'ProstoStone/prostostone.github.io', 'branch': 'main',
                'path': 'mapobjections/en/catalog.js', 'sha': sha}
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(raw)):
            with self.assertRaisesRegex(RuntimeError, 'Incomplete dependency scan'):
                scan([file])
        self.assertEqual(self.out.read_bytes(), before)


    def test_structured_json_sources_are_selected_and_cached(self):
        fixtures = {
            '/projects/catalog.json': project_fixture(),
            '/Monophenomenalism/corpus.json': corpus_fixture(),
            '/map/map-data.json': semantic_fixture('/map/map-data.json'),
            '/map/map-data-en.json': semantic_fixture('/map/map-data-en.json'),
            '/assets/ecosystem-footer-links.json': footer_fixture(),
        }
        self.assertEqual(set(fixtures), STRUCTURED_JSON_FILES)
        files, raws, stale = [], {}, {}
        for path, fixture in fixtures.items():
            raw = json.dumps(fixture).encode()
            sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
            files.append({'repository': 'ProstoStone/prostostone.github.io',
                          'branch': 'main', 'path': path.lstrip('/'), 'sha': sha})
            raws[path] = raw
            stale[path] = {'sha': sha, 'refs': []}
        self.out.write_text(json.dumps(stale))
        def read(url, **kwargs):
            path = '/' + url.split('/main/', 1)[1]
            return io.BytesIO(raws[path])
        with patch('scripts.dependencies.urlopen', side_effect=read) as mock:
            scan(files)
            self.assertEqual(mock.call_count, len(files))
        result = json.loads(self.out.read_text())
        self.assertEqual(set(result), STRUCTURED_JSON_FILES)
        for path, fixture in fixtures.items():
            self.assertEqual(result[path]['refs'], links(path, json.dumps(fixture)))
            self.assertEqual(result[path]['parser_version'], STRUCTURED_JSON_PARSER_VERSION)
        with patch('scripts.dependencies.urlopen', side_effect=AssertionError('cache should be used')):
            scan(files)
        self.assertEqual(json.loads(self.out.read_text()), result)

    def test_malformed_structured_json_keeps_previous_snapshot(self):
        before = self.out.read_bytes()
        raw = b'{"nodes":[{"id":"a","page":123,"en":""}]}'
        sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
        file = {'repository': 'ProstoStone/prostostone.github.io', 'branch': 'main',
                'path': 'map/map-data.json', 'sha': sha}
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(raw)):
            with self.assertRaisesRegex(RuntimeError, 'Incomplete dependency scan'):
                scan([file])
        self.assertEqual(self.out.read_bytes(), before)

    def test_malformed_footer_manifest_keeps_previous_snapshot(self):
        before = self.out.read_bytes()
        data = footer_fixture()
        data['groups'][0]['links'][0].pop('enUrl')
        raw = json.dumps(data).encode()
        sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
        file = {'repository': 'ProstoStone/prostostone.github.io', 'branch': 'main',
                'path': 'assets/ecosystem-footer-links.json', 'sha': sha}
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(raw)):
            with self.assertRaisesRegex(RuntimeError, 'Incomplete dependency scan'):
                scan([file])
        self.assertEqual(self.out.read_bytes(), before)

    def test_markdown_source_is_selected_cached_and_fail_closed(self):
        path = '/yavlenie/content/en/sample.md'
        raw = b'Title\nDesc\nArticle\n2026-12-28\n[Work](/Monophenomenalism/working_map_en-1.html)'
        sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
        file = {'repository': 'ProstoStone/yavlenie', 'branch': 'main',
                'path': 'content/en/sample.md', 'sha': sha}
        self.files = [file, {**file, 'path': 'README.md'}]
        Path('registry/repositories.json').write_text(json.dumps({
            'repositories': [{'name': 'yavlenie', 'website': 'https://prostostone.github.io/yavlenie/'}]
        }))
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(raw)) as read:
            scan(self.files)
            read.assert_called_once()
        expected = {path: {'sha': sha, 'refs': ['/Monophenomenalism/working_map_en-1.html'],
                           'parser_version': ARTICLE_MARKDOWN_PARSER_VERSION}}
        self.assertEqual(json.loads(self.out.read_text()), expected)
        with patch('scripts.dependencies.urlopen', side_effect=AssertionError('cache should be used')):
            scan(self.files)
        self.assertEqual(json.loads(self.out.read_text()), expected)
        before = self.out.read_bytes()
        invalid = b'Incomplete heading'
        invalid_sha = hashlib.sha1(b'blob %d\0' % len(invalid) + invalid).hexdigest()
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(invalid)):
            with self.assertRaisesRegex(RuntimeError, 'Incomplete dependency scan'):
                scan([{**file, 'sha': invalid_sha}])
        self.assertEqual(self.out.read_bytes(), before)

    def test_machine_guides_selected_cached_and_fail_closed(self):
        raw = b'[Map](https://prostostone.github.io/map/)'
        sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
        file = {**self.files[0], 'sha': sha}
        names = ['llms.txt', 'map/llms-en.txt', 'ai_guide.txt',
                 'ai_guide_ru.txt', 'ai_guide_en.txt']
        candidates = [{**file, 'path': name} for name in names +
                      ['llms-full.txt', 'model_ru.txt', 'README.txt']]
        old = {('/' + name): {'sha': sha, 'refs': []} for name in names}
        self.out.write_text(json.dumps(old))
        with patch('scripts.dependencies.urlopen', side_effect=lambda *a, **k: io.BytesIO(raw)) as read:
            scan(candidates)
            self.assertEqual(read.call_count, len(names))
        expected = {('/' + name): {'sha': sha, 'refs': ['/map/index.html'],
                                  'parser_version': MACHINE_GUIDE_PARSER_VERSION}
                    for name in names}
        self.assertEqual(json.loads(self.out.read_text()), expected)
        with patch('scripts.dependencies.urlopen', side_effect=AssertionError('cache should be used')):
            scan(candidates)
        self.assertEqual(json.loads(self.out.read_text()), expected)
        before = self.out.read_bytes()
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(b'changed')):
            with self.assertRaisesRegex(RuntimeError, 'Incomplete dependency scan'):
                scan([{**candidates[0], 'sha': '0' * 40}])
        self.assertEqual(self.out.read_bytes(), before)

    def test_workspace_docs_selected_cached_and_fail_closed(self):
        raw = b'[Rules](docs/writing.md) https://prostostone.github.io/map/'
        sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
        file = {'repository': 'ProstoStone/workspace', 'branch': 'main', 'sha': sha}
        names = ['AGENTS.md', 'docs/ru/workflows.md', 'docs/en/workflows.md', 'docs/translation.md']
        candidates = [{**file, 'path': name} for name in names +
                      ['README.md', 'scratch/draft.md', 'docs/private/draft.md', 'llms-full.txt']]
        Path('registry/repositories.json').write_text(json.dumps({
            'repositories': [{'name': 'workspace', 'website': ROOT + '/workspace/'}]}))
        self.out.write_text(json.dumps({('/workspace/' + name): {'sha': sha, 'refs': []} for name in names}))
        with patch('scripts.dependencies.urlopen', side_effect=lambda *a, **k: io.BytesIO(raw)) as read:
            scan(candidates)
            self.assertEqual(read.call_count, len(names))
        expected = {('/workspace/' + name): {'sha': sha,
                    'refs': ['/map/index.html', '/workspace/docs/writing.md'],
                    'parser_version': WORKSPACE_DOC_PARSER_VERSION} for name in names}
        self.assertEqual(json.loads(self.out.read_text()), expected)
        with patch('scripts.dependencies.urlopen', side_effect=AssertionError('cache should be used')):
            scan(candidates)
        self.assertEqual(json.loads(self.out.read_text()), expected)
        before = self.out.read_bytes()
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(b'changed')):
            with self.assertRaisesRegex(RuntimeError, 'Incomplete dependency scan'):
                scan([{**candidates[0], 'sha': '0' * 40}])
        self.assertEqual(self.out.read_bytes(), before)

    def test_html_cache_rebuilds_old_records_and_reuses_current_records(self):
        path = '/a.html'
        raw = ('<script type="application/ld+json">' +
               json.dumps({'isPartOf': {'url': ROOT + '/whole.html'}}) + '</script>').encode()
        sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
        file = {**self.files[0], 'sha': sha}
        self.out.write_text(json.dumps({path: {'sha': sha, 'refs': []}}))
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(raw)) as read:
            scan([file])
            read.assert_called_once()
        expected = {path: {'sha': sha, 'refs': ['/whole.html'],
                           'parser_version': HTML_PARSER_VERSION}}
        self.assertEqual(json.loads(self.out.read_text()), expected)
        with patch('scripts.dependencies.urlopen', side_effect=AssertionError('cache should be used')):
            scan([file])
        self.assertEqual(json.loads(self.out.read_text()), expected)

    def test_malformed_jsonld_keeps_previous_snapshot(self):
        before = self.out.read_bytes()
        raw = b'<script type="application/ld+json">{bad}</script>'
        sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(raw)):
            with self.assertRaisesRegex(RuntimeError, 'Incomplete dependency scan'):
                scan([{**self.files[0], 'sha': sha}])
        self.assertEqual(self.out.read_bytes(), before)

    def criticism_fixture(self, with_marker=True):
        raw = {}
        for prefix in ('', 'en/'):
            raw[prefix + 'index.html'] = (
                '<div id="corpus"' + (' data-corpus-source="corpus.html"' if with_marker else '') +
                '><a href="cr-001.html">CR-001</a></div>').encode()
            raw[prefix + 'corpus.html'] = b'<a href="/duplicate-raw-body.html">raw copy</a>'
            raw[prefix + 'cr-001.html'] = b'<a href="/canonical-article-source.html">source</a>'
        Path('registry/repositories.json').write_text(json.dumps({
            'repositories': [{'name': 'objections', 'website': ROOT + '/objections/'}]}))
        files = [{'repository':'ProstoStone/objections', 'branch':'main', 'path': path,
                  'sha':hashlib.sha1(b'blob %d\0' % len(body) + body).hexdigest()}
                 for path, body in raw.items()]
        def read(url, **kwargs):
            path = url.split('/main/', 1)[1]
            if path.endswith('corpus.html'):
                raise AssertionError('duplicate raw corpus must not be fetched')
            return io.BytesIO(raw[path])
        return files, read

    def test_generated_criticism_pages_scan_once_and_raw_source_stays_inventory_only(self):
        files, read = self.criticism_fixture()
        with patch('scripts.dependencies.urlopen', side_effect=read) as mock:
            scan(files)
            self.assertEqual(mock.call_count, 4)
        result = json.loads(self.out.read_text())
        for prefix in ('', 'en/'):
            base = '/objections/' + prefix
            self.assertNotIn(base + 'corpus.html', result)
            self.assertEqual(result[base + 'index.html']['refs'],
                             [base + 'corpus.html', base + 'cr-001.html'])
            self.assertEqual(result[base + 'index.html']['parser_version'], CRITICISM_HOME_PARSER_VERSION)
            self.assertEqual(result[base + 'cr-001.html']['refs'], ['/canonical-article-source.html'])
        with patch('scripts.dependencies.urlopen', side_effect=AssertionError('cache should be used')):
            scan(files)
        self.assertEqual(json.loads(self.out.read_text()), result)

    def test_missing_criticism_source_or_marker_preserves_previous_snapshot(self):
        before = self.out.read_bytes()
        for marker in (False, True):
            files, read = self.criticism_fixture(marker)
            if marker:
                files = [file for file in files if file['path'] != 'en/corpus.html']
            with patch('scripts.dependencies.urlopen', side_effect=read):
                with self.assertRaisesRegex(RuntimeError, 'Incomplete criticism corpus dependency'):
                    scan(files)
            self.assertEqual(self.out.read_bytes(), before)

    def test_successful_retry_replaces_edges_and_deletions_are_removed(self):
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(self.raw)):
            scan(self.files)
        self.assertEqual(json.loads(self.out.read_text())['/a.html']['refs'], ['/new.html'])
        scan(self.files[1:])
        self.assertEqual(set(json.loads(self.out.read_text())), {'/b.html'})
        scan([])
        self.assertEqual(json.loads(self.out.read_text()), {})


if __name__ == '__main__':
    unittest.main()
