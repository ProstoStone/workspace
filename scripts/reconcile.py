import hashlib
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlsplit
from urllib.request import Request, urlopen


def check_publication(url):
    # Only explicit public ecosystem URLs are checked; a network failure is
    # not proof that the generated page is absent.
    if urlsplit(url).scheme != "https" or urlsplit(url).netloc != "prostostone.github.io":
        return {"publication_status": "unverified"}
    try:
        req = Request(url, method="HEAD", headers={"User-Agent": "Workspace-Publication-Check/1.0"})
        with urlopen(req, timeout=15) as response:
            status = response.status
            is_html = response.headers.get_content_type() == "text/html"
            same_origin = urlsplit(response.geturl()).netloc == "prostostone.github.io"
            return {"publication_status": "reachable" if status == 200 and is_html and same_origin else "unverified",
                    "publication_http_status": status}
    except HTTPError as exc:
        return {"publication_status": "not_published" if exc.code in (404, 410) else "unverified",
                "publication_http_status": exc.code}
    except (URLError, TimeoutError, OSError):
        return {"publication_status": "unverified"}



PRIMARY_REPO = "ProstoStone/Monophenomenalism"
PRIMARY_BASE = "/Monophenomenalism/"


def load_primary_corpus(inventory, opener=urlopen):
    # Use the exact source blob described by this inventory, not a possibly
    # delayed Pages deployment.
    entry = next((f for f in inventory["files"]
                  if f["repository"].lower() == PRIMARY_REPO.lower() and f["path"] == "corpus.json"), None)
    if entry is None:
        raise ValueError("Primary corpus.json is absent from the inventory")
    url = f"https://raw.githubusercontent.com/{PRIMARY_REPO}/{quote(entry['branch'], safe='')}/corpus.json"
    with opener(url, timeout=15) as response:
        raw = response.read()
    sha = hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
    if sha != entry["sha"]:
        raise ValueError("Primary corpus.json changed during inventory refresh")
    return json.loads(raw)


def primary_html_path(url):
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.netloc != "prostostone.github.io"
            or not parsed.path.startswith(PRIMARY_BASE) or parsed.query or parsed.fragment):
        raise ValueError("Unexpected primary HTML URL: " + url)
    path = unquote(parsed.path[len(PRIMARY_BASE):])
    if not path.endswith(".html") or any(p in ("", ".", "..") for p in path.split("/")):
        raise ValueError("Unexpected primary HTML path: " + path)
    return path


def with_primary_html(works, corpus):
    """Derive library renditions only; retain curated roles and mirrors."""
    by_id = {}
    seen = set()
    for work in corpus["works"]:
        ident = work["id"].replace("_", "-")
        if ident in by_id:
            raise ValueError("Duplicate primary work: " + ident)
        languages, reps = set(), []
        for edition in work["editions"]:
            lang = edition["language"]
            if lang not in ("ru", "en") or lang in languages:
                raise ValueError("Unexpected primary edition language: " + lang)
            languages.add(lang)
            parts = edition["htmlParts"]
            if not isinstance(parts, list) or not parts:
                raise ValueError("Missing HTML parts for " + ident + " " + lang)
            urls = parts + ([edition["fullHtml"]] if edition.get("fullHtml") else [])
            for url in urls:
                path = primary_html_path(url)
                if path in seen:
                    raise ValueError("Duplicate primary HTML path: " + path)
                seen.add(path)
                reps.append({"language": lang, "role": "rendition", "format": "html",
                             "url": url, "repository": PRIMARY_REPO, "path": path,
                             "status": "catalog_declared", "action": "rebuild_or_replace"})
        if languages != {"ru", "en"}:
            raise ValueError("Incomplete primary language pair: " + ident)
        by_id[ident] = reps
    if set(by_id) != {w["id"] for w in works["works"]}:
        raise ValueError("Primary corpus work IDs do not match the semantic registry")
    result = []
    for work in works["works"]:
        curated = [r for r in work["representations"]
                   if not (r["repository"].lower() == PRIMARY_REPO.lower() and r["format"] == "html")]
        primary = [r for r in curated if r["repository"].lower() == PRIMARY_REPO.lower()]
        other = [r for r in curated if r["repository"].lower() != PRIMARY_REPO.lower()]
        result.append({**work, "representations": primary + by_id[work["id"]] + other})
    return {**works, "works": result}


def reconcile(inventory, works, publication_check=check_publication):
    lookup = {(f["repository"].lower(), f["path"]): f for f in inventory["files"]}
    out = []
    for work in works["works"]:
        entries = []
        for item in work["representations"]:
            repo = item["repository"].lower()
            if item.get("publication_kind") == "generated":
                sources = [{"path": p, "file": lookup.get((repo, p))}
                           for p in item.get("source_paths", [])]
                generators = [{"path": p, "file": lookup.get((repo, p))}
                              for p in item.get("generator_paths", [])]
                complete = bool(sources and generators) and all(f["file"] for f in sources + generators)
                entries.append({**item, "inventory_status": "generated_sources_found" if complete else "generated_sources_incomplete",
                                "file": None, "source_files": sources, "generator_files": generators,
                                **publication_check(item["url"])})
            else:
                f = lookup.get((repo, item["path"]))
                entries.append({**item, "inventory_status": "found" if f else "not_found", "file": f})
        out.append({**work, "representations": entries})
    return {"schema": 1, "inventory_scanned_at": inventory["scanned_at"],
            "note": "Primary HTML renditions are derived from library corpus.json. Other entries are curated; found confirms a repository path, generated_sources_found confirms listed build inputs, and reachable confirms HTTP access. None establishes version or content parity. Review references separately.",
            "works": out}


def main():
    root = Path("registry")
    inventory = json.loads((root / "files.json").read_text())
    works = json.loads((root / "works.json").read_text())
    result = reconcile(inventory, with_primary_html(works, load_primary_corpus(inventory)))
    (root / "work-update-plans.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
