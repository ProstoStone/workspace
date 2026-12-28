import hashlib
import io
import json
import unittest
from scripts.reconcile import reconcile, with_primary_html, load_primary_corpus


class ReconcileTests(unittest.TestCase):
    def setUp(self):
        self.repo = "ProstoStone/yavlenie"
        self.paths = ["originals/model-1.html", "originals/model-2.html", "originals/model-3.html", "build.py"]
        self.inventory = {"scanned_at": "test", "files": [
            {"repository": self.repo, "path": path, "sha": path} for path in self.paths
        ]}
        self.generated = {"repository": self.repo, "path": "works/model/index.html",
                          "publication_kind": "generated", "output_path": "works/model/index.html",
                          "source_paths": self.paths[:3], "generator_paths": self.paths[3:],
                          "url": "https://prostostone.github.io/yavlenie/works/model/"}
        self.normal = {"repository": self.repo, "path": self.paths[0]}
        self.works = {"works": [{"id": "model", "representations": [self.generated, self.normal]}]}

    def run_reconcile(self, publication_status="reachable"):
        return reconcile(self.inventory, self.works, lambda url: {"publication_status": publication_status})["works"][0]["representations"]

    def test_generated_output_need_not_exist_in_repository(self):
        generated, normal = self.run_reconcile()
        self.assertEqual(generated["inventory_status"], "generated_sources_found")
        self.assertEqual(generated["publication_status"], "reachable")
        self.assertIsNone(generated["file"])
        self.assertEqual(len(generated["source_files"]), 3)
        self.assertEqual(normal["inventory_status"], "found")

    def test_missing_source_and_reachable_page_are_independent(self):
        self.inventory["files"].pop(1)
        generated, _ = self.run_reconcile()
        self.assertEqual(generated["inventory_status"], "generated_sources_incomplete")
        self.assertEqual(generated["publication_status"], "reachable")

    def test_unavailable_page_does_not_make_sources_missing(self):
        generated, _ = self.run_reconcile("unverified")
        self.assertEqual(generated["inventory_status"], "generated_sources_found")
        self.assertEqual(generated["publication_status"], "unverified")



class PrimaryHtmlTests(unittest.TestCase):
    def setUp(self):
        repo = "ProstoStone/Monophenomenalism"
        self.base = "https://prostostone.github.io/Monophenomenalism/"
        self.manual = [
            {"repository": repo, "path": "working_map_ru.txt", "format": "txt"},
            {"repository": repo, "path": "working_map-1.html", "format": "html"},
            {"repository": "ProstoStone/yavlenie", "path": "works/map/index.html", "format": "html"},
        ]
        self.works = {"works": [{"id": "working-map", "representations": self.manual}]}
        self.corpus = {"works": [{"id": "working_map", "editions": [
            {"language": "ru", "htmlParts": [self.base + "working_map-1.html", self.base + "working_map-2.html"],
             "fullHtml": self.base + "working_map.html"},
            {"language": "en", "htmlParts": [self.base + "working_map_en-1.html"]},
        ]}]}

    def test_derives_all_parts_and_optional_full_version_without_duplicates(self):
        items = with_primary_html(self.works, self.corpus)["works"][0]["representations"]
        self.assertEqual(len(items), 6)
        self.assertEqual([x["path"] for x in items if x["format"] == "html" and x["repository"] == "ProstoStone/Monophenomenalism"],
                         ["working_map-1.html", "working_map-2.html", "working_map.html", "working_map_en-1.html"])
        self.assertIn(self.manual[0], items)
        self.assertIn(self.manual[-1], items)
        self.assertEqual(len(self.works["works"][0]["representations"]), 3)

    def test_wrong_site_or_incomplete_edition_fails_closed(self):
        self.corpus["works"][0]["editions"][0]["htmlParts"] = ["https://example.org/a.html"]
        with self.assertRaises(ValueError):
            with_primary_html(self.works, self.corpus)
        self.corpus["works"][0]["editions"].pop(0)
        with self.assertRaises(ValueError):
            with_primary_html(self.works, self.corpus)

    def test_primary_corpus_blob_is_pinned_to_inventory(self):
        raw = json.dumps(self.corpus).encode()
        sha = hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
        inv = {"files": [{"repository":"ProstoStone/Monophenomenalism","path":"corpus.json","branch":"main","sha":sha}]}
        self.assertEqual(load_primary_corpus(inv, lambda url, timeout: io.BytesIO(raw)), self.corpus)
        with self.assertRaisesRegex(ValueError, "changed during"):
            load_primary_corpus(inv, lambda url, timeout: io.BytesIO(b"wrong"))


if __name__ == "__main__":
    unittest.main()
