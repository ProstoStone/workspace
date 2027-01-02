import unittest
from scripts.health import compare, Links


class HealthTests(unittest.TestCase):
    def test_named_links(self):
        url = 'https://philarchive.org/rec/DUDMYI'
        self.assertEqual(compare(f'[{url}]({url}).', url)['missing_urls'], [])
        self.assertEqual(compare(f'[PhilArchive]({url}).', 'PhilArchive')['missing_urls'], [url])

    def test_omitted_phrase(self):
        self.assertGreater(compare('one two three four', 'one four')['phrases'], 0)

    def test_legacy_and_reader_anchors(self):
        page = Links()
        page.feed('<h3 id="section"><span id="old"></span>Title</h3><h3>Next</h3>')
        self.assertEqual(page.ids, {'old','section','mf-reader-h3-2'})
