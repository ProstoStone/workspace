import hashlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.dependencies import (links, SEARCH_FILES, search_refs, scan,
                                  MAP_CATALOGUE_PARSER_VERSION, CRITICISM_PARSER_VERSION)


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
            self.assertEqual(links(index, json.dumps(rows)), [target])
            self.assertEqual(links(index, '[]'), [])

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
                             ['/mapobjections/' + suffix + 'index.html',
                              '/objections/' + suffix + 'index.html'])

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
                     'a': root + '/ignore-prose.html'} for ident in (1, 2)
                ]
                self.assertEqual(links(path, map_catalogue(sources, items)),
                                 sorted([library, '/Justresearch' + suffix + '/index.html', target + 'index.html']))

    def test_unexpected_schema_and_wrong_article_fail_closed(self):
        path = '/mapobjections/catalog.js'
        sources = [['Title', 'https://prostostone.github.io/work.html', '']]
        item = {'id': 1, 'article': 'https://prostostone.github.io/objections/#list/cr-001'}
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
            map_catalogue(sources, [{'id': 1, 'article': item['article'].replace('/objections/', '/objections/en/')}]),
            map_catalogue(sources, [item]) + 'runCode();',
        ]
        for malformed in inputs:
            with self.subTest(malformed=malformed), self.assertRaises(ValueError):
                links(path, malformed)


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
                         '/b.html': {'sha': 'B', 'refs': ['/other.html']}}
        self.out.write_text(json.dumps(self.original))
        self.raw = b'<a href="new.html">new</a>'
        self.sha = hashlib.sha1(b'blob %d\0' % len(self.raw) + self.raw).hexdigest()
        self.files = [{'repository': 'ProstoStone/prostostone.github.io',
                       'branch': 'main', 'path': 'a.html', 'sha': self.sha},
                      {'repository': 'ProstoStone/prostostone.github.io',
                       'branch': 'main', 'path': 'b.html', 'sha': 'B'}]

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

    def test_criticism_cache_invalidates_only_old_parser_records(self):
        path = '/search/data/criticism-en.json'
        raw = json.dumps([['001', 'title', 'keywords', [], [], ['question', 'answer']]]).encode()
        sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
        file = {'repository': 'ProstoStone/prostostone.github.io', 'branch': 'main',
                'path': 'search/data/criticism-en.json', 'sha': sha}
        self.out.write_text(json.dumps({path: {'sha': sha, 'refs': ['/objections/en/index.html']}}))
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(raw)) as read:
            scan([file])
            read.assert_called_once()
        expected = {'sha': sha, 'refs': ['/mapobjections/en/index.html', '/objections/en/index.html'],
                    'parser_version': CRITICISM_PARSER_VERSION}
        self.assertEqual(json.loads(self.out.read_text())[path], expected)
        with patch('scripts.dependencies.urlopen', side_effect=AssertionError('cache should be used')):
            scan([file])
        self.assertEqual(json.loads(self.out.read_text())[path], expected)

    def test_catalogue_cache_invalidates_only_old_parser_records(self):
        path = '/mapobjections/catalog.js'
        raw = map_catalogue(
            [['Title', 'https://prostostone.github.io/work.html', '']],
            [{'id': 1, 'article': 'https://prostostone.github.io/objections/#list/cr-001'}]
        ).encode()
        sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
        file = {'repository': 'ProstoStone/prostostone.github.io', 'branch': 'main',
                'path': 'mapobjections/catalog.js', 'sha': sha}
        self.out.write_text(json.dumps({path: {'sha': sha, 'refs': []}}))
        with patch('scripts.dependencies.urlopen', return_value=io.BytesIO(raw)) as read:
            scan([file])
            read.assert_called_once()
        expected = {'sha': sha, 'refs': ['/objections/index.html', '/work.html'],
                    'parser_version': MAP_CATALOGUE_PARSER_VERSION}
        self.assertEqual(json.loads(self.out.read_text())[path], expected)
        with patch('scripts.dependencies.urlopen', side_effect=AssertionError('cache should be used')):
            scan([file])
        self.assertEqual(json.loads(self.out.read_text())[path], expected)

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
