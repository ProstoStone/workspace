"""Derive material pairs from inventory and the published Yavlenie catalogues."""
import json
import re
from pathlib import Path
from urllib.parse import quote


def yavlenie_publications(catalogues):
    """Match explicit catalogue URLs to the publisher's slug/language schema."""
    origin = "https://prostostone.github.io/yavlenie/"
    result = {}
    for lang, suffix in (("ru", ""), ("en", "en/")):
        base = origin + suffix
        catalogue = catalogues[lang]
        if catalogue["language"] != lang or catalogue["url"] != base:
            raise ValueError("Unexpected Yavlenie article catalogue language or origin")
        rows = catalogue["items"]
        if not isinstance(rows, list) or not rows:
            raise ValueError("Missing Yavlenie articles")
        for row in rows:
            slug, url = row["slug"], row["url"]
            if (not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9-]+", slug)
                    or row["lang"] != lang or url != base + slug + "/"):
                raise ValueError("Unexpected Yavlenie article slug, language or URL")
            key = (lang, slug)
            if key in result:
                raise ValueError("Duplicate Yavlenie article: " + slug)
            result[key] = url
    return result


CRITICISM_REPO = "ProstoStone/objections"
CRITICISM_BASE = "https://prostostone.github.io/objections/"


def criticism_materials(files):
    """Pair canonical tracked CR pages; register their authored corpora only once."""
    sources, pages, generator = {}, {"ru": {}, "en": {}}, None
    for f in files:
        if f["repository"].lower() != CRITICISM_REPO.lower():
            continue
        path = f["path"]
        if path == "scripts/build_catalogue.py":
            if generator is not None:
                raise ValueError("Duplicate criticism generator")
            generator = f
        elif path in ("corpus.html", "en/corpus.html"):
            lang = "en" if path.startswith("en/") else "ru"
            if lang in sources:
                raise ValueError("Duplicate criticism corpus: " + path)
            sources[lang] = f
        else:
            match = re.fullmatch(r"(en/)?cr-(\d{3})\.html", path)
            if not match:
                continue
            lang = "en" if match[1] else "ru"
            ident = match[2]
            if ident == "000" or ident in pages[lang]:
                raise ValueError("Invalid or duplicate criticism article: " + path)
            pages[lang][ident] = f

    if not sources and not any(pages.values()):
        return {}, {}  # legacy notebook before canonical pages were published
    ids = set(pages["ru"])
    if (set(sources) != {"ru", "en"} or generator is None or not ids
            or ids != set(pages["en"])
            or ids != {f"{i:03d}" for i in range(1, max(map(int, ids)) + 1)}):
        raise ValueError("Incomplete criticism corpora or bilingual canonical article set")

    records = {}
    groups = {}
    for lang, f in sources.items():
        records["objections:" + lang] = {
            "path": f["path"], "sha": f["sha"], "github_url": f["github_url"],
            "public_url": CRITICISM_BASE + f["path"],
            "role": "authored_corpus", "generator_path": generator["path"],
        }
    for ident in sorted(ids):
        group_id = "objections:cr-" + ident
        group = {"id": group_id, "project": "objections", "kind": "criticism", "editions": {}}
        for lang in ("ru", "en"):
            f = pages[lang][ident]
            group["editions"][lang] = {
                "path": f["path"], "sha": f["sha"], "github_url": f["github_url"],
                "public_url": CRITICISM_BASE + f["path"],
                "publication_kind": "generated", "source_id": "objections:" + lang,
                "source_anchor": "cr-" + ident,
            }
        groups[group_id] = group
    return records, groups


def build_materials(inventory, catalogues):
    publications = yavlenie_publications(catalogues)
    used = set()
    sources, groups = criticism_materials(inventory["files"])
    for f in inventory["files"]:
        repo = f["repository"].split("/")[-1]
        path = f["path"]
        if repo in ("Justresearch", "second-reading"):
            m = re.fullmatch(r"(en/)?(\d+)\.html", path)
            if not m:
                continue
            lang = "en" if m[1] else "ru"
            key = m[2]
            url = "https://prostostone.github.io/" + repo + "/" + quote(path)
            kind = "research" if repo == "Justresearch" else "episode"
        elif repo == "yavlenie":
            m = re.fullmatch(r"content/(en/)?([^/]+)\.md", path)
            if not m:
                continue
            lang = "en" if m[1] else "ru"
            key = m[2]
            publication = (lang, key)
            if publication not in publications or publication in used:
                raise ValueError("Missing or duplicate Yavlenie publication for " + path)
            used.add(publication)
            url = publications[publication]
            kind = "content"
        else:
            continue
        ident = repo + ":" + key
        group = groups.setdefault(ident, {"id":ident,"project":repo,"kind":kind,"editions":{}})
        edition = {"path":path,"sha":f["sha"],"github_url":f["github_url"],"public_url":url}
        if repo == "yavlenie":
            edition["publication_kind"] = "generated"
        group["editions"][lang] = edition
    if used != set(publications):
        raise ValueError("Published Yavlenie articles do not match the inventory")
    for group in groups.values():
        group["missing_languages"] = sorted({"ru","en"} - group["editions"].keys())
        if group["missing_languages"]:
            print("::warning::Missing language counterpart: " + group["id"])
    data = {"schema": 1,
            "scope": "Filename-derived pairs; Yavlenie public_url is the generated article from its published catalogue, not the Markdown source URL. Criticism entries are generated canonical pages; source_id identifies the shared authored corpus and source_anchor the corresponding article. Titles, reachability and semantic or version parity are not verified.",
            "materials": [groups[k] for k in sorted(groups)]}
    if sources:
        data["sources"] = sources
    return data


def write_materials(root, data):
    (root / "materials.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Catalogued {len(data['materials'])} material groups")


if __name__ == "__main__":
    if __package__:
        from .reconcile import load_yavlenie_catalogues
    else:
        from reconcile import load_yavlenie_catalogues
    root = Path("registry")
    inventory = json.loads((root / "files.json").read_text())
    write_materials(root, build_materials(inventory, load_yavlenie_catalogues()))
