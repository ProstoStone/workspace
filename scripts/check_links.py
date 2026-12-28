"""Bounded public URL checks; report failures without modifying sources."""
import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from concurrent.futures import ThreadPoolExecutor

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

urls = {r["website"] for r in read("registry/repositories.json")["repositories"] if r.get("website")}
for work in read("registry/works.json")["works"]:
    urls.update(r["url"] for r in work["representations"] if r.get("url"))
catalog_url = "https://prostostone.github.io/Monophenomenalism/corpus.json"
try:
    with urlopen(Request(catalog_url, headers={"User-Agent":"workspace-audit"}), timeout=20) as response:
        corpus = json.load(response)
    for work in corpus["works"]:
        for edition in work["editions"]:
            urls.update(edition.get("htmlParts", []))
            if edition.get("fullHtml"):
                urls.add(edition["fullHtml"])
            if edition.get("doi"):
                urls.add("https://doi.org/" + edition["doi"])
        for archive in work["archiveLinks"]:
            urls.update(archive[k] for k in ("recordUrl", "fileUrl") if archive.get(k))
except (OSError, ValueError, KeyError) as exc:
    print(f"::warning::Publication catalog unavailable: {exc}")

def check(url):
    try:
        try:
            with urlopen(Request(url, method="HEAD", headers={"User-Agent":"workspace-audit"}), timeout=15) as response:
                return url, response.status
        except HTTPError as exc:
            if exc.code not in (403, 405, 501):
                return url, exc.code
        with urlopen(Request(url, headers={"User-Agent":"workspace-audit","Range":"bytes=0-1023"}), timeout=15) as response:
            return url, response.status
    except HTTPError as exc:
        return url, exc.code
    except (OSError, ValueError) as exc:
        return url, str(exc)

with ThreadPoolExecutor(max_workers=4) as pool:
    results = list(pool.map(check, sorted(urls)))
for url, status in results:
    if not isinstance(status, int) or not 200 <= status < 300:
        label = "Unavailable" if status in (404, 410) else "Unverified"
        print(f"::warning::{label}: {url} ({status})")
print(f"Checked {len(results)} registered public URLs; HTTP reachability only.")
