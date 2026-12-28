import unittest
from scripts.reconcile import reconcile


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


if __name__ == "__main__":
    unittest.main()
