"""Derive material pairs from verified repository naming conventions."""
import json
import re
from pathlib import Path
from urllib.parse import quote

root = Path("registry")
inventory = json.loads((root / "files.json").read_text())
groups = {}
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
        url = None
        kind = "content"
    else:
        continue
    ident = repo + ":" + key
    group = groups.setdefault(ident, {"id":ident,"project":repo,"kind":kind,"editions":{}})
    group["editions"][lang] = {"path":path,"sha":f["sha"],"github_url":f["github_url"],"public_url":url}
for group in groups.values():
    group["missing_languages"] = sorted({"ru","en"} - group["editions"].keys())
    if group["missing_languages"]:
        print("::warning::Missing language counterpart: " + group["id"])
data = {"schema":1,"scope":"Filename-derived pairs; titles, generated URLs and semantic parity are not verified.","materials":[groups[k] for k in sorted(groups)]}
(root / "materials.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(f"Catalogued {len(groups)} material groups")
