import json, os, urllib.request, urllib.parse, urllib.error
from pathlib import Path
from datetime import datetime, timezone

OWNER = "ProstoStone"
ROOT = Path("registry")
ROOT.mkdir(exist_ok=True)
def get(path):
    req = urllib.request.Request("https://api.github.com"+path, headers={"Accept":"application/vnd.github+json","User-Agent":"workspace-inventory","X-GitHub-Api-Version":"2022-11-28"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)
def tree(repo, sha, prefix=""):
    base="/repos/"+repo+"/git/trees/"
    data=get(base+sha+"?recursive=1")
    if not data.get("truncated"):
        return [{**x,"path":prefix+x["path"]} for x in data["tree"] if x["type"]=="blob"]
    data=get(base+sha)
    if data.get("truncated"): raise RuntimeError("Truncated nonrecursive tree: "+repo)
    result=[]
    for x in data["tree"]:
        if x["type"]=="blob": result.append({**x,"path":prefix+x["path"]})
        elif x["type"]=="tree": result.extend(tree(repo,x["sha"],prefix+x["path"]+"/"))
    return result
repos=[]
page=1
while True:
    batch=get(f"/users/{OWNER}/repos?type=owner&per_page=100&page={page}")
    repos.extend(x for x in batch if not x["private"])
    if len(batch)<100: break
    page+=1
known=json.loads((ROOT/"repositories.json").read_text())["repositories"]
scope={x["repository"].rstrip("/").split("/")[-1].lower() for x in known}
scope.add("workspace")
files=[]
projects=[]
for r in sorted(repos,key=lambda x:x["name"].lower()):
    name=r["full_name"]
    branch=r["default_branch"]
    project={"repository":name,"branch":branch,"scope":"registered" if r["name"].lower() in scope else "pending_review"}
    projects.append(project)
    try:
        head=get("/repos/"+name+"/branches/"+urllib.parse.quote(branch,safe=""))
    except urllib.error.HTTPError as e:
        if e.code in (404,409) and r["size"]==0: continue
        raise
    for x in tree(name,head["commit"]["sha"]):
        p=x["path"]
        if name.lower()==OWNER.lower()+"/workspace" and p in ("registry/files.json","registry/inventory-changes.json","registry/work-update-plans.json","llms-full.txt","registry/materials.json","registry/dependencies.json"): continue
        files.append({"repository":name,"branch":branch,"path":p,"sha":x["sha"],"size":x.get("size"),"github_url":"https://github.com/"+name+"/blob/"+urllib.parse.quote(branch,safe="")+"/"+urllib.parse.quote(p,safe="/"),"public_url":None})
target=ROOT/"files.json"
old=json.loads(target.read_text()) if target.exists() else {"files":[],"projects":[]}
key=lambda x:(x["repository"],x["path"])
a={key(x):x for x in old["files"]}
b={key(x):x for x in files}
changes={"added":[b[k] for k in sorted(b.keys()-a.keys())],"removed":[a[k] for k in sorted(a.keys()-b.keys())],"modified":[b[k] for k in sorted(a.keys()&b.keys()) if a[k]!=b[k]]}
if old["files"]!=files or old["projects"]!=projects:
    stamp=datetime.now(timezone.utc).isoformat()
    target.write_text(json.dumps({"schema":1,"scanned_at":stamp,"projects":projects,"files":files},ensure_ascii=False,indent=2)+"\n")
    (ROOT/"inventory-changes.json").write_text(json.dumps({"scanned_at":stamp,**changes},ensure_ascii=False,indent=2)+"\n")
print(f"Scanned {len(projects)} repositories, {len(files)} files")
