import json
from pathlib import Path
root=Path("registry")
inventory=json.loads((root/"files.json").read_text())
works=json.loads((root/"works.json").read_text())
lookup={(f["repository"].lower(),f["path"]):f for f in inventory["files"]}
out=[]
for work in works["works"]:
    entries=[]
    for item in work["representations"]:
        f=lookup.get((item["repository"].lower(),item["path"]))
        entries.append({**item,"inventory_status":"found" if f else "not_found","file":f})
    out.append({**work,"representations":entries})
(root/"work-update-plans.json").write_text(json.dumps({"schema":1,"inventory_scanned_at":inventory["scanned_at"],"note":"Known catalog entries only; found means path exists, not version or content parity. Review references separately.", "works":out},ensure_ascii=False,indent=2)+"\n")
