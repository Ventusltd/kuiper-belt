"""Bounded ACTIVE index. No deployment or acceptance inferred."""
import base64
import datetime as dt
import html
import json
import re
from urllib.parse import quote
from urllib.error import HTTPError

RAW="https://raw.githubusercontent.com/Ventusltd/kuiper-belt/main/agents/ACTIVE.md"
APPS={"gridatlas","satnav","ventus-grid-engine","globalgrid2050"}
def sha(s):
    return isinstance(s,str) and bool(re.fullmatch("[a-f0-9]{40}",s))
def safe(get,p):
    try: return get(p)
    except (OSError,ValueError): return None
def stamp(s):
    return dt.datetime.fromisoformat(s.replace("Z","+00:00"))
def ci(runs,key):
    m=[r for r in runs if r.get("head_sha")==key]
    r=max(m,key=lambda x:(x.get("created_at",""),x.get("id",0))) if m else {}
    return {"ci_status":r.get("conclusion") or r.get("status") or "unknown","ci_run_url":r.get("html_url")}
def production(s,get):
    unknown={"status":"unverified","version_tag":None,"commit_sha":None,"pinned_raw_url":None,"rollback_command":None}
    if not s["repository"].endswith("/gridatlas"): return unknown
    p="repos/"+s["repository"]
    path="atlas/current.json"
    history=safe(get,p+"/commits?path=atlas%2Fcurrent.json&sha="+s["commit"]+"&per_page=1")
    if not history or not sha(history[0].get("sha")): return unknown
    key=history[0]["sha"]
    f=safe(get,p+"/contents/"+path+"?ref="+key)
    current=safe(get,p+"/contents/"+path+"?ref="+s["commit"])
    if not f or not current or not sha(f.get("sha")) or f["sha"]!=current.get("sha"): return unknown
    try:
        data=json.loads(base64.b64decode(f["content"]))
        v=data["composition_version"]
        if not re.fullmatch("v[0-9.]+",v,re.I): return unknown
    except (ValueError,KeyError,TypeError): return unknown
    return {"status":"repository_pointer_verified_not_live_deployment","version_tag":v.upper(),"generation":data.get("generation"),"commit_sha":key,"pointer_blob":f["sha"],"pinned_raw_url":"https://raw.githubusercontent.com/"+s["repository"]+"/"+key+"/"+path,"rollback_command":"git switch --detach "+key,"rollback_note":"Inspection only; owner-approved restoration requires composition validation."}
def collect(rows,get,now=None):
    now=now or dt.datetime.now(dt.timezone.utc)
    cutoff=now-dt.timedelta(hours=72)
    d={"schema_version":"005","generated_at_utc":now.strftime("%Y-%m-%dT%H:%M:%SZ"),"scope":"Bounded public observations; CI is not acceptance; deployment not inferred.","production_vs_dev":{},"active_branches_and_prs":[],"neural_link_pointer":None,"defects_and_blockers":[],"discovery":{},"omitted_records":0}
    for s in sorted(rows,key=lambda s:(not s["repository"].endswith("/gridatlas"),s["repository"])):
        repo=s["repository"]; name=repo.split("/")[-1]; p="repos/"+repo
        prs=safe(get,p+"/pulls?state=open&sort=updated&direction=desc&per_page=5")
        rd=safe(get,p+"/actions/runs?per_page=10")
        rel=safe(get,p+"/releases/latest")
        runs=(rd or {}).get("workflow_runs",[])
        d["discovery"][repo]={"prs":"ok" if prs is not None else "unavailable","runs":"ok" if rd is not None else "unavailable","release_tag":(rel or {}).get("tag_name"),"release_is_not_deployment":True}
        selected=[]
        for pr in prs or []:
            h=pr["head"]
            if (h.get("repo") or {}).get("full_name","").lower()!=repo.lower() or not sha(h.get("sha")) or stamp(pr["updated_at"])<cutoff or any(a["branch"]==h["ref"] for a in selected): continue
            selected.append({"repository":repo,"branch":h["ref"],"pr_number":pr["number"],"head_commit_sha":h["sha"],"updated_at":pr["updated_at"],"labels":[l["name"][:60] for l in pr.get("labels",[])[:4]]})
            if len(selected)==3: break
        # Branch-only discovery is limited to recent Actions evidence, not a crawl.
        for r in runs[:10]:
            if len(selected)==3: break
            b=r.get("head_branch"); key=r.get("head_sha")
            if not b or b==s["branch"] or not sha(key) or stamp(r["updated_at"])<cutoff or any(a["branch"]==b for a in selected): continue
            ref=safe(get,p+"/branches/"+quote(b,safe=""))
            if not ref or ref.get("commit",{}).get("sha")!=key: continue
            selected.append({"repository":repo,"branch":b,"pr_number":None,"head_commit_sha":key,"updated_at":r["updated_at"],"labels":[]})
        for a in selected:
            key=a["head_commit_sha"]
            c=safe(get,p+"/git/commits/"+key)
            tree=(c or {}).get("tree",{}).get("sha")
            a["head_tree_sha"]=tree if sha(tree) else None
            a["changed_file_paths"]=None
            if a["pr_number"] is not None:
                url=p+"/pulls/"+str(a["pr_number"])
                fs=safe(get,url+"/files?per_page=5")
                check=safe(get,url)
                if fs is not None and check and check.get("head",{}).get("sha")==key:
                    a["changed_file_paths"]=[f["filename"][:240] for f in fs]
            a.update(ci(runs,key))
            if a["ci_status"]=="unknown":
                rd2=safe(get,p+"/actions/runs?head_sha="+key+"&per_page=3")
                a.update(ci((rd2 or {}).get("workflow_runs",[]),key))
            for l in a["labels"]+([a["ci_status"]] if a["ci_status"] in {"failure","timed_out","action_required"} else []):
                if re.search("bug|defect|block|failure|timed_out|action_required",l,re.I):
                    d["defects_and_blockers"].append({"repository":repo,"pr_number":a["pr_number"],"head_commit_sha":key,"label":l})
        d["active_branches_and_prs"].extend(selected)
        if name in APPS:
            d["production_vs_dev"][repo]={"production":production(s,get),"development":[{"branch":a["branch"],"pr_number":a["pr_number"],"head_commit_sha":a["head_commit_sha"]} for a in selected]}
        if name=="neural-link-between-agents":
            f=s["files"][0]
            d["neural_link_pointer"]={"commit_sha":s["commit"],"blob_sha":f["blob"],"raw_url":f["raw_url"],"note":"Canonical state can lag open PRs."}
    return d
def md(d):
    l=["# Kuiper ACTIVE — Increment 005","Observed: "+d["generated_at_utc"],d["scope"],"Maximum 3 lanes/repo; 72h; bounded evidence, not exhaustive.","Omitted records: "+str(d["omitted_records"])]
    for repo,v in d["production_vs_dev"].items():
        p=v["production"];l.append(repo+" production: "+str(p.get("version_tag") or "unverified")+" | "+str(p.get("commit_sha") or "unknown"))
        if p.get("pinned_raw_url"): l.extend([p["pinned_raw_url"],p["rollback_command"]+" (inspection only)"])
    for a in d["active_branches_and_prs"]:
        l.extend(["",a["repository"]+" "+str(a["pr_number"] or "branch-only")+" "+a["branch"],"Head "+a["head_commit_sha"]+" | tree "+str(a["head_tree_sha"] or "unknown"),"CI "+a["ci_status"]+" "+str(a["ci_run_url"] or "no exact-head run found"),"Paths (sample): "+(", ".join(a["changed_file_paths"] or []) or "unverified")])
    n=d["neural_link_pointer"]
    if n: l.extend(["","Neural Link (state may lag): "+n["raw_url"]])
    l.extend(["","Defect labels / CI blockers: "+str(len(d["defects_and_blockers"])),"Full details: "+RAW.replace(".md",".json"),"Sequence: Kuiper > Vedic > Genome Spider > Spider > Neural Link."])
    return "\n".join(l)+"\n"
def compact(d):
    return json.dumps(d,ensure_ascii=False,separators=(",",":"),sort_keys=True)+"\n"
def render(d):
    while len(compact(d).encode())>12000 or len(md(d).encode())>6000:
        a=next((a for a in reversed(d["active_branches_and_prs"]) if a["changed_file_paths"]),None)
        if a: a["changed_file_paths"].pop(); continue
        if not d["active_branches_and_prs"]: raise ValueError("fixed metadata exceeds budget")
        a=d["active_branches_and_prs"].pop()
        for v in d["production_vs_dev"].values(): v["development"]=[x for x in v["development"] if x["head_commit_sha"]!=a["head_commit_sha"]]
        d["defects_and_blockers"]=[x for x in d["defects_and_blockers"] if x["head_commit_sha"]!=a["head_commit_sha"]]
        d["omitted_records"]+=1
    return {"ACTIVE.json":compact(d).encode(),"ACTIVE.md":md(d).encode()}
def inline(page,outputs):
    h=html.escape
    d=json.loads(outputs["ACTIVE.json"])
    rows="".join("<tr><td>"+h(a["repository"])+"</td><td>"+h(str(a["pr_number"] or "branch"))+"</td><td><code>"+h(a["head_commit_sha"])+"</code></td><td>"+h(a["ci_status"])+"</td></tr>" for a in d["active_branches_and_prs"])
    clip='(Invoke-WebRequest "'+RAW+'" -UseBasicParsing).Content | Set-Clipboard'
    section='<section><h2>ACTIVE — engineering observations</h2><p><a href="ACTIVE.json">JSON</a> · <a href="ACTIVE.md">Markdown</a> · <a href="'+RAW+'">Latest raw packet</a></p><p>PowerShell: <code>'+h(clip)+'</code></p><table><thead><tr><th>Repository</th><th>PR</th><th>Exact head</th><th>CI</th></tr></thead><tbody>'+rows+'</tbody></table><pre style="white-space:pre-wrap;overflow-wrap:anywhere">'+h(outputs["ACTIVE.md"].decode())+'</pre></section>'
    return page.decode().replace("</main>",section+"</main>").encode()
