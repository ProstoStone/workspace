import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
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
            "note": "Known catalog entries only; found confirms a repository path, generated_sources_found confirms listed build inputs, and reachable confirms HTTP access. None establishes version or content parity. Review references separately.",
            "works": out}


def main():
    root = Path("registry")
    inventory = json.loads((root / "files.json").read_text())
    works = json.loads((root / "works.json").read_text())
    result = reconcile(inventory, works)
    (root / "work-update-plans.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
