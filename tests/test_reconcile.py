import hashlib
import io
import json
import unittest
import tempfile
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch, call
from scripts import inventory
from types import SimpleNamespace
from scripts.materials import build_materials
from scripts.reconcile import (reconcile, with_primary_html, load_primary_corpus,
                               with_yavlenie_editions, with_project_reviews,
                               load_project_catalogue, load_yavlenie_catalogues, check_publication)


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


class DerivedPlanTests(unittest.TestCase):
    def setUp(self):
        self.base = "https://prostostone.github.io"
        self.catalogues = {}
        reps = []
        for lang, suffix in (("ru", ""), ("en", "en/")):
            prefix = self.base + "/yavlenie/" + suffix
            primary = self.base + "/Monophenomenalism/model" + ("_en" if lang == "en" else "") + "-1.html"
            html = prefix + "works/model/"
            reps.append({"repository": "ProstoStone/Monophenomenalism", "language": lang,
                         "format": "html", "url": primary})
            reps.append({"repository": "ProstoStone/yavlenie", "language": lang, "format": "html",
                         "publication_kind": "generated", "role": "mirror", "action": "verify_and_sync",
                         "url": html, "path": suffix + "works/model/index.html",
                         "output_path": suffix + "works/model/index.html",
                         "source_paths": ["originals/model-1.html"],
                         "generator_paths": ["build.py", "pdf_export.py"]})
            self.catalogues[lang] = {
                "language": lang, "url": prefix, "reading_editions": [
                    {"html": html, "official_html": primary, "txt": prefix + "text/work-model.txt",
                     "pdf": prefix + "pdf/work-model.pdf"}]}
        self.works = {"works": [{"id": "model", "representations": reps}]}
        self.root_catalogue = {
            "schema_version": 1, "works": [{"id": "model"}],
            "projects": [{"id": "criticism-catalogue", "ru": "Каталог критики", "en": "Catalog of Criticism",
                          "related": ["model"], "urls": {"ru": self.base + "/objections/",
                                                          "en": self.base + "/objections/en/"}},
                         {"id": "other", "related": []}]}

    def test_derives_reading_outputs_and_retains_build_inputs(self):
        result = with_yavlenie_editions(self.works, self.catalogues)
        reps = result["works"][0]["representations"]
        self.assertEqual(len(reps), 8)
        self.assertEqual(len(self.works["works"][0]["representations"]), 4)
        for lang, suffix in (("ru", ""), ("en", "en/")):
            local = [r for r in reps if r.get("publication_kind") == "generated" and r["language"] == lang]
            self.assertEqual([r["format"] for r in local], ["html", "txt", "pdf"])
            self.assertEqual([r["path"] for r in local[1:]], [suffix + "text/work-model.txt",
                                                               suffix + "pdf/work-model.pdf"])
            for item in local[1:]:
                self.assertEqual(item["path"], item["output_path"])
                self.assertEqual(item["source_paths"], local[0]["source_paths"])
                self.assertEqual(item["generator_paths"], local[0]["generator_paths"])
                self.assertEqual(item["action"], "verify_and_sync")
        self.assertEqual(with_yavlenie_editions(result, self.catalogues), result)

    def test_rejects_missing_editions_and_wrong_origin_language_or_format(self):
        row = self.catalogues["en"]["reading_editions"][0]
        for field, url in (("txt", "https://example.org/text/work-model.txt"),
                           ("pdf", self.base + "/yavlenie/pdf/work-model.pdf"),
                           ("pdf", self.base + "/yavlenie/en/pdf/work-model.txt"),
                           ("official_html", self.base + "/Monophenomenalism/model-1.html"),
                           ("html", self.base + "/yavlenie/works/model/")):
            with self.subTest(field=field, url=url):
                old = row[field]
                row[field] = url
                with self.assertRaises(ValueError):
                    with_yavlenie_editions(self.works, self.catalogues)
                row[field] = old
        self.catalogues["en"]["reading_editions"] = []
        with self.assertRaises(ValueError):
            with_yavlenie_editions(self.works, self.catalogues)

    def test_review_only_links_follow_project_catalogue_and_ignore_unrelated(self):
        result = with_project_reviews(self.works, self.root_catalogue)
        review = result["works"][0]["review"]
        self.assertEqual(len(review), 1)
        self.assertEqual(review[0]["id"], "criticism-catalogue")
        self.assertEqual(review[0]["action"], "review_not_replace")
        self.assertEqual(review[0]["urls"]["en"], self.base + "/objections/en/")
        self.root_catalogue["projects"][0]["en"] = "New label"
        self.assertEqual(with_project_reviews(result, self.root_catalogue)["works"][0]["review"][0]["en"], "New label")
        self.root_catalogue["projects"][0]["related"] = ["unknown"]
        with self.assertRaises(ValueError):
            with_project_reviews(result, self.root_catalogue)

    def test_catalogue_loads_pinned_root_blob_and_two_published_language_catalogues(self):
        raw = json.dumps(self.root_catalogue).encode()
        sha = hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
        inv = {"files": [{"repository": "ProstoStone/prostostone.github.io",
                          "path": "projects/catalog.json", "branch": "main", "sha": sha}]}
        self.assertEqual(load_project_catalogue(inv, lambda url, timeout: io.BytesIO(raw)), self.root_catalogue)
        with self.assertRaisesRegex(ValueError, "changed during"):
            load_project_catalogue(inv, lambda url, timeout: io.BytesIO(b"wrong"))
        urls = []
        def read(url, timeout):
            urls.append(url)
            lang = "en" if "/en/" in url else "ru"
            return io.BytesIO(json.dumps(self.catalogues[lang]).encode())
        self.assertEqual(load_yavlenie_catalogues(read), self.catalogues)
        self.assertEqual(urls, [self.base + "/yavlenie/catalog.json", self.base + "/yavlenie/en/catalog.json"])

    def test_publication_check_requires_expected_media_type(self):
        for suffix, mime in (("/work/", "text/html"), ("/work.txt", "text/plain"),
                             ("/work.pdf", "application/pdf")):
            url = self.base + suffix
            response = SimpleNamespace(status=200, headers=SimpleNamespace(get_content_type=lambda: mime),
                                       geturl=lambda: url)
            with patch("scripts.reconcile.urlopen") as mock:
                mock.return_value.__enter__.return_value = response
                self.assertEqual(check_publication(url)["publication_status"], "reachable")
                response.headers.get_content_type = lambda: "image/png"
                self.assertEqual(check_publication(url)["publication_status"], "unverified")


class MaterialPublicationTests(unittest.TestCase):
    def setUp(self):
        self.base = "https://prostostone.github.io/yavlenie/"
        self.catalogues = {}
        files = []
        for lang, suffix in (("ru", ""), ("en", "en/")):
            prefix = self.base + suffix
            self.catalogues[lang] = {
                "language": lang, "url": prefix, "items": [
                    {"slug": "start", "lang": lang, "url": prefix + "start/"}]}
            path = "content/" + suffix + "start.md"
            files.append({"repository": "ProstoStone/yavlenie", "path": path,
                          "sha": lang, "github_url": "https://github.com/ProstoStone/yavlenie/blob/main/" + path,
                          "public_url": None})
        files.append({"repository": "ProstoStone/Justresearch", "path": "01.html",
                      "sha": "static", "github_url": "https://github.com/ProstoStone/Justresearch/blob/main/01.html"})
        self.inventory = {"files": files}

    def test_derives_catalogue_urls_and_preserves_markdown_provenance(self):
        materials = build_materials(self.inventory, self.catalogues)["materials"]
        self.assertEqual(len(materials), 2)
        self.assertEqual(materials[0]["editions"]["ru"]["public_url"], "https://prostostone.github.io/Justresearch/01.html")
        self.assertEqual(materials[0]["missing_languages"], ["en"])
        self.assertNotIn("publication_kind", materials[0]["editions"]["ru"])
        self.assertEqual(materials[1]["missing_languages"], [])
        for lang, suffix in (("ru", ""), ("en", "en/")):
            edition = materials[1]["editions"][lang]
            self.assertEqual(edition["public_url"], self.catalogues[lang]["items"][0]["url"])
            self.assertEqual(edition["path"], "content/" + suffix + "start.md")
            self.assertEqual(edition["sha"], lang)
            self.assertTrue(edition["github_url"].endswith(edition["path"]))
            self.assertEqual(edition["publication_kind"], "generated")
        self.assertIsNone(self.inventory["files"][0]["public_url"])

    def criticism_files(self):
        paths = ["corpus.html", "en/corpus.html", "scripts/build_catalogue.py",
                 "cr-001.html", "en/cr-001.html", "cr-002.html", "en/cr-002.html"]
        return [{"repository":"ProstoStone/objections", "path":p, "sha":p,
                 "github_url":"https://github.com/ProstoStone/objections/blob/main/" + p}
                for p in paths]

    def test_criticism_canonical_pairs_reference_only_two_authored_sources(self):
        self.inventory["files"].extend(self.criticism_files())
        data = build_materials(self.inventory, self.catalogues)
        self.assertEqual(len(data["materials"]), 4)  # preserves both prior groups
        self.assertEqual(set(data["sources"]), {"objections:ru", "objections:en"})
        for group in [g for g in data["materials"] if g["project"] == "objections"]:
            self.assertEqual(group["missing_languages"], [])
            article = group["id"].split(":")[1]
            for lang, prefix in (("ru", ""), ("en", "en/")):
                edition = group["editions"][lang]
                source = data["sources"][edition["source_id"]]
                self.assertEqual(edition["path"], prefix + article + ".html")
                self.assertEqual(edition["public_url"], "https://prostostone.github.io/objections/" + edition["path"])
                self.assertEqual(edition["source_anchor"], article)
                self.assertEqual(edition["publication_kind"], "generated")
                self.assertEqual(source["path"], prefix + "corpus.html")
                self.assertEqual(source["role"], "authored_corpus")
                self.assertEqual(source["generator_path"], "scripts/build_catalogue.py")

    def test_criticism_materials_fail_closed_on_missing_duplicate_or_gapped_pairs(self):
        existing = self.inventory["files"].copy()
        valid = self.criticism_files()
        for missing in ("corpus.html", "en/corpus.html", "scripts/build_catalogue.py", "en/cr-002.html"):
            with self.subTest(missing=missing):
                self.inventory["files"] = existing + [f for f in valid if f["path"] != missing]
                with self.assertRaises(ValueError):
                    build_materials(self.inventory, self.catalogues)
        for duplicate in ("en/corpus.html", "cr-001.html", "scripts/build_catalogue.py"):
            with self.subTest(duplicate=duplicate):
                self.inventory["files"] = existing + valid + [next(f for f in valid if f["path"] == duplicate)]
                with self.assertRaises(ValueError):
                    build_materials(self.inventory, self.catalogues)
        self.inventory["files"] = existing + [
            {**f, "path": f["path"].replace("cr-002", "cr-003")} for f in valid]
        with self.assertRaises(ValueError):
            build_materials(self.inventory, self.catalogues)

    def test_rejects_bad_language_slug_url_and_duplicate_catalogue_row(self):
        row = self.catalogues["en"]["items"][0]
        for field, value in (("lang", "ru"), ("slug", "../start"),
                             ("url", "https://evil.example/start/"),
                             ("url", self.base + "start/"),
                             ("url", self.base + "en/other/"),
                             ("url", self.base + "en/start/?x=1")):
            with self.subTest(field=field, value=value):
                old = row[field]
                row[field] = value
                with self.assertRaises(ValueError):
                    build_materials(self.inventory, self.catalogues)
                row[field] = old
        self.catalogues["en"]["items"].append(row.copy())
        with self.assertRaises(ValueError):
            build_materials(self.inventory, self.catalogues)

    def test_rejects_missing_or_extra_published_article_and_duplicate_source(self):
        rows = self.catalogues["ru"]["items"]
        rows.append({"slug": "another", "lang": "ru", "url": self.base + "another/"})
        with self.assertRaises(ValueError):
            build_materials(self.inventory, self.catalogues)
        rows.pop()
        self.inventory["files"].append(self.inventory["files"][0].copy())
        with self.assertRaises(ValueError):
            build_materials(self.inventory, self.catalogues)
        self.inventory["files"].pop()
        self.catalogues["ru"]["items"] = [{"slug": "another", "lang": "ru", "url": self.base + "another/"}]
        with self.assertRaises(ValueError):
            build_materials(self.inventory, self.catalogues)


class InventoryTests(unittest.TestCase):
    @staticmethod
    def error(code, headers=None):
        return HTTPError("https://api.github.com/test", code, "test", headers or {}, None)

    def test_nine_repositories_use_ten_requests(self):
        names = ["workspace"] + [f"project{i}" for i in range(8)]
        repos = [{"name": name, "full_name": "ProstoStone/" + name, "default_branch": "main",
                  "private": False, "size": 1} for name in names]
        repos.append({"name": "private", "private": True})
        blob = {"path": "index.html", "type": "blob", "sha": "abc", "size": 3}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"repositories.json").write_text(json.dumps({"repositories": [
                {"repository": "https://github.com/ProstoStone/" + name} for name in names[:-1]
            ]}))
            with patch.object(inventory, "ROOT", root), patch.object(inventory, "get",
                    side_effect=[repos] + [{"truncated": False, "tree": [blob]}]*9) as get:
                inventory.main()
                self.assertEqual(get.call_count, 10)
                self.assertEqual(get.call_args_list[0],
                                 call("/users/ProstoStone/repos?type=owner&per_page=100&page=1"))
                self.assertEqual(set(get.call_args_list[i].args[0] for i in range(1,10)),
                                 {f"/repos/ProstoStone/{name}/git/trees/main?recursive=1" for name in names})
            data = json.loads((root/"files.json").read_text())
            self.assertEqual(len(data["files"]), 9)
            self.assertEqual(len(data["projects"]), 9)
            self.assertEqual(sum(p["scope"]=="pending_review" for p in data["projects"]), 1)

    def test_truncated_branch_uses_immutable_tree_and_child_sha(self):
        with patch.object(inventory, "get", side_effect=[
            {"truncated": True, "sha": "root-sha", "tree": []},
            {"truncated": False, "tree": [{"path": "dir", "type": "tree", "sha": "child-sha"}]},
            {"truncated": False, "tree": [{"path": "file.txt", "type": "blob", "sha": "blob-sha"}]}
        ]) as get:
            result = inventory.tree("ProstoStone/repo", "feature/name")
            self.assertEqual(result[0]["path"], "dir/file.txt")
            self.assertEqual(result[0]["sha"], "blob-sha")
            self.assertEqual(get.call_args_list, [
                call("/repos/ProstoStone/repo/git/trees/feature%2Fname?recursive=1"),
                call("/repos/ProstoStone/repo/git/trees/root-sha"),
                call("/repos/ProstoStone/repo/git/trees/child-sha?recursive=1")
            ])

    def test_short_rate_limit_wait_uses_latest_header_and_one_retry(self):
        err = self.error(403, {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1010",
                               "Retry-After": "15"})
        with patch.object(inventory.time, "time", return_value=1000), \
                patch.object(inventory.time, "sleep") as sleep, \
                patch.object(inventory.urllib.request, "urlopen", side_effect=[err, io.BytesIO(b'{"ok":true}')]) as req:
            self.assertEqual(inventory.get("/test"), {"ok": True})
            sleep.assert_called_once_with(15)
            self.assertEqual(req.call_count, 2)

    def test_reset_header_alone_waits_past_reset(self):
        with patch.object(inventory.time, "time", return_value=1000.5):
            self.assertEqual(inventory.rate_limit_delay(self.error(403, {
                "X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1010"})), 11)

    def test_long_limit_aborts_without_retry(self):
        with patch.object(inventory.time, "time", return_value=1000), \
                patch.object(inventory.time, "sleep") as sleep, \
                patch.object(inventory.urllib.request, "urlopen", side_effect=self.error(403, {
                    "X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "2000"})) as req:
            with self.assertRaisesRegex(RuntimeError, "retry no earlier than .*snapshot retained"):
                inventory.get("/test")
            sleep.assert_not_called()
            self.assertEqual(req.call_count, 1)

    def test_repeated_limit_stops_after_one_retry(self):
        with patch.object(inventory.time, "sleep") as sleep, \
                patch.object(inventory.urllib.request, "urlopen", side_effect=self.error(429, {
                    "Retry-After": "1"})) as req:
            with self.assertRaisesRegex(RuntimeError, "snapshot retained"):
                inventory.get("/test")
            sleep.assert_called_once_with(1)
            self.assertEqual(req.call_count, 2)

    def test_permission_error_is_not_retried(self):
        with patch.object(inventory.time, "sleep") as sleep, \
                patch.object(inventory.urllib.request, "urlopen", side_effect=self.error(403, {
                    "X-RateLimit-Remaining": "20", "X-RateLimit-Reset": "2000"})) as req:
            with self.assertRaises(HTTPError):
                inventory.get("/test")
            sleep.assert_not_called()
            self.assertEqual(req.call_count, 1)

    def test_incomplete_scan_preserves_previous_snapshot(self):
        repos = [{"name": name, "full_name": "ProstoStone/" + name,
                  "default_branch": "main", "private": False, "size": 1} for name in ("a", "b")]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"repositories.json").write_text('{"repositories":[]}')
            for name in ("files.json", "inventory-changes.json"):
                (root/name).write_text("previous verified snapshot")
            with patch.object(inventory, "ROOT", root), patch.object(inventory, "get",
                    side_effect=[repos, {"truncated": False, "tree": []}, self.error(403)]):
                with self.assertRaises(HTTPError):
                    inventory.main()
            for name in ("files.json", "inventory-changes.json"):
                self.assertEqual((root/name).read_text(), "previous verified snapshot")

    def test_empty_repository_is_retained_and_has_no_files(self):
        repo = {"name": "empty", "full_name": "ProstoStone/empty",
                "default_branch": "main", "private": False, "size": 0}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"repositories.json").write_text('{"repositories":[]}')
            with patch.object(inventory, "ROOT", root), patch.object(inventory, "get",
                    side_effect=[[repo], self.error(409)]):
                inventory.main()
            data = json.loads((root/"files.json").read_text())
            self.assertEqual(data["projects"][0]["repository"], repo["full_name"])
            self.assertEqual(data["files"], [])


if __name__ == "__main__":
    unittest.main()
