import json
import unittest

from scripts.dependencies import links, SEARCH_FILES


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

    def test_notes_and_query_fixtures_are_not_index_sources(self):
        self.assertNotIn('/search/data/notes.json', SEARCH_FILES)
        self.assertNotIn('/search/tests/query-cases.json', SEARCH_FILES)

    def test_html_still_uses_document_base(self):
        self.assertEqual(links('/search/questions-en.html', '<a href="../Monophenomenalism/model_en-2.html#x">read</a>'),
                         ['/Monophenomenalism/model_en-2.html'])


if __name__ == '__main__':
    unittest.main()
