"""Modular agent start: public source identity only, no estate recrawl."""
import datetime as dt
import hashlib
import html
import json
import os
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OWNER = "Ventusltd"
REPOS = {
    "gridatlas": ["tools/satnav/track/recorder.mjs", "tools/satnav/walk/gate/handoff.mjs"],
    "satnav": ["scope/index.html"],
    "spiders": ["AI_NEW_REPO_MEMORY_LOADER.md", "species/genome-spider/receipts/LATEST.json"],
    "vedic-": ["data/satnav-source-contracts.json", "docs/PAGED-COMMAND-REUSE.md"],
    "neural-link-between-agents": ["SESSIONS/2026-12-04-SATNAV-KUIPER-20/STATE.json"],
    "registry_of_all_content_in_repos_and_dependencies": ["registry/kernel.json", "registry/graph_latest.json"],
    "ventus-grid-engine": ["deeplink/contract.js"],
    "globalgrid2050": ["index.html"],
    "gemini": ["context/ACTIVE_TASKS.md"],
}
BASE = "https://ventusltd.github.io/kuiper-belt/agents/"
RAW = "https://raw.githubusercontent.com/Ventusltd/kuiper-belt/main/agents/"
SHA = re.compile(r"^[0-9a-f]{40}$")

def api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "kuiper-agent-start"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request("https://api.github.com/" + path, headers=headers)
    from urllib.error import HTTPError
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return json.load(response)
    except HTTPError as exc:
        if exc.code not in (403,404) or "Authorization" not in headers:
            raise
        headers.pop("Authorization")
        req=urllib.request.Request("https://api.github.com/" + path,headers=headers)
        with urllib.request.urlopen(req, timeout=15) as response:
            return json.load(response)

def collect(get=api):
    rows = []
    for name, paths in sorted(REPOS.items()):
        repo = get("repos/"+OWNER+"/"+name)
        if repo.get("private") is not False or repo.get("visibility") != "public" or repo.get("full_name","").lower() != (OWNER+"/"+name).lower():
            raise ValueError("source is not verified public: "+name)
        branch = repo["default_branch"]
        from urllib.parse import quote
        commit = get("repos/"+OWNER+"/"+name+"/commits/"+quote(branch,safe=""))
        key = commit["sha"]
        tree = commit["commit"]["tree"]["sha"]
        stamp = commit["commit"]["committer"]["date"]
        if not SHA.fullmatch(key) or not SHA.fullmatch(tree) or dt.datetime.fromisoformat(stamp.replace("Z","+00:00")).tzinfo is None:
            raise ValueError("invalid key or timestamp")
        # Verify selected paths at the exact revision before publishing their links.
        files = []
        for path in paths:
            f = get("repos/"+OWNER+"/"+name+"/contents/"+quote(path,safe="/")+"?ref="+key)
            if f.get("type") != "file" or f.get("path") != path or not SHA.fullmatch(f.get("sha","")):
                raise ValueError("invalid source file: "+path)
            files.append({"path":path,"blob":f["sha"],"url":"https://github.com/"+OWNER+"/"+name+"/blob/"+key+"/"+path,"raw_url":"https://raw.githubusercontent.com/"+OWNER+"/"+name+"/"+key+"/"+path})
        rows.append({"repository":OWNER+"/"+name,"branch":branch,"commit":key,"tree":tree,"commit_time":stamp,"files":files})
    return rows

def render(rows):
    if not rows or len(rows)!=len(REPOS):
        raise ValueError("incomplete observation")
    manifest={"schema":"kuiper.agent-start.v1","scope":"public default branch source identities; not deployment or acceptance","sources":rows}
    data=(json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode()
    digest=hashlib.sha256(data).hexdigest()
    lines=["# Kuiper — modular agent start","Evidence key before claim. Public default-branch identities, not candidate or production acceptance.","Resolve Kuiper > Vedic > Genome Spider > Spider > exact source. Read only the necessary file.","Canonical JSON SHA-256: "+digest]
    for r in rows:
        lines.append("## "+r["repository"]+" ("+r["branch"]+")\nCommit: "+r["commit"]+"\nTree: "+r["tree"]+"\nCommit time: "+r["commit_time"])
        for f in r["files"]:
            lines.append("- "+f["path"]+" | "+f["blob"]+" | "+f["url"]+" | raw: "+f["raw_url"])
    md="\n\n".join(lines)+"\n"
    h=html.escape
    body="".join("<section><h2>"+h(r["repository"])+"</h2><p>Branch: "+h(r["branch"])+" · Commit time: "+h(r["commit_time"])+"</p><p>Commit <code>"+h(r["commit"])+"</code><br>Tree <code>"+h(r["tree"])+"</code></p><ul>"+"".join('<li><a href="'+h(f["url"],quote=True)+'">'+h(f["path"])+'</a><br>Blob <code>'+h(f["blob"])+'</code><br><a href="'+h(f["raw_url"],quote=True)+'">Pinned raw source</a><br><code>'+h(f["raw_url"])+'</code></li>' for f in r["files"])+"</ul></section>" for r in rows)
    page='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Kuiper modular agent start</title><meta name="description" content="Canonical public engineering source keys for Gemini, Claude and ChatGPT"><link rel="canonical" href="https://ventusltd.github.io/kuiper-belt/agents/"><style>body{background:#000;color:#fff;font:16px/1.6 monospace;max-width:960px;margin:32px auto;padding:0 20px}a{color:#66ccff}code{overflow-wrap:anywhere}section{border-top:1px solid #333}li{margin:12px 0}h2{font-size:18px}</style></head><body><header><p style="color:#66ccff">GLOBALGRID2050 / KUIPER</p><h1>Modular agent start</h1><p>One source directory for Gemini, Claude and ChatGPT. Default-branch observations, not production acceptance. Pages may lag; use raw text for the most recent committed index.</p><p><a href="../">Kuiper</a> · <a href="START.json">JSON</a> · <a href="START.md">Markdown</a> · <a href="'+RAW+'START.md">Latest raw text</a></p><p>SHA-256: <code>'+digest+'</code></p></header><main>'+body+'</main></body></html>\n'
    return {"START.json":data,"START.md":md.encode(),"START.html":page.encode(),"index.html":page.encode()}

def main():
    from check_proof import leaks
    import agent_active
    rows=collect()
    outputs=render(rows)
    active=agent_active.render(agent_active.collect(rows,api))
    outputs.update(active)
    outputs["index.html"]=agent_active.inline(outputs["index.html"],active)
    if any(leaks(x.decode()) for x in outputs.values()):
        raise ValueError("privacy guard refused publication")
    target=ROOT/"agents"
    target.mkdir(exist_ok=True)
    for name,data in outputs.items():
        (target/name).write_bytes(data)
    print("Agent start: "+str(len(REPOS))+" public repositories; SHA-256 "+hashlib.sha256(outputs["START.json"]).hexdigest())

if __name__=="__main__":
    main()
