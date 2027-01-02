import json, math, time, urllib.request, urllib.parse, urllib.error
from pathlib import Path
from datetime import datetime, timezone

OWNER = "ProstoStone"
ROOT = Path("registry")
MAX_RATE_LIMIT_WAIT = 60

def rate_limit_delay(error):
    """Return a safe retry delay, or None if GitHub supplied no usable timing."""
    if error.code not in (403, 429):
        return None
    headers = error.headers or {}
    delays = []
    try:
        retry_after = int(headers.get("Retry-After", ""))
        if retry_after >= 0:
            delays.append(retry_after)
    except (TypeError, ValueError):
        pass
    if headers.get("X-RateLimit-Remaining") == "0":
        try:
            reset = int(headers.get("X-RateLimit-Reset", ""))
            delays.append(math.ceil(reset - time.time()) + 1)
        except (TypeError, ValueError):
            pass
    return max(1, *delays) if delays else None

def get(path):
    req = urllib.request.Request("https://api.github.com"+path, headers={"Accept":"application/vnd.github+json","User-Agent":"workspace-inventory","X-GitHub-Api-Version":"2022-11-28"})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as error:
            delay = rate_limit_delay(error)
            if delay is None:
                raise
            if attempt or delay > MAX_RATE_LIMIT_WAIT:
                retry_at = datetime.fromtimestamp(time.time() + delay, timezone.utc).isoformat()
                raise RuntimeError(f"GitHub API rate limit: retry no earlier than {retry_at}; "
                                   "previous published snapshot retained") from error
            print(f"GitHub API rate limit: waiting {delay}s before one retry", flush=True)
            time.sleep(delay)

def tree(repo, ref, prefix=""):
    base="/repos/"+repo+"/git/trees/"
    data=get(base+urllib.parse.quote(ref,safe="")+"?recursive=1")
    if not data.get("truncated"):
        return [{**x,"path":prefix+x["path"]} for x in data["tree"] if x["type"]=="blob"]
    # Pin the fallback to the returned immutable tree, not the moving branch.
    try:
        data=get(base+data["sha"])
        if data.get("truncated"):
            raise RuntimeError("Truncated nonrecursive tree: "+repo)
        result=[]
        for x in data["tree"]:
            if x["type"]=="blob": result.append({**x,"path":prefix+x["path"]})
            elif x["type"]=="tree": result.extend(tree(repo,x["sha"],prefix+x["path"]+"/"))
        return result
    except urllib.error.HTTPError as error:
        raise RuntimeError("Incomplete tree scan: "+repo) from error

def main():
    ROOT.mkdir(exist_ok=True)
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
            entries=tree(name,branch)
        except urllib.error.HTTPError as e:
            if e.code in (404,409) and r["size"]==0: continue
            raise
        for x in entries:
            p=x["path"]
            if name.lower()==OWNER.lower()+"/workspace" and p in ("registry/health.json","registry/files.json","registry/inventory-changes.json","registry/work-update-plans.json","llms-full.txt","registry/materials.json","registry/dependencies.json"): continue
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


if __name__ == "__main__":
    main()
