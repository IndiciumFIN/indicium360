"""Read-only GitHub state discovery, with pagination and explicit project scope."""
import json
import os
import sys
from urllib.request import Request, urlopen

def collect(repo, token):
    if repo != "IndiciumFIN/indicium360":
        raise ValueError("unexpected repository")
    def pages(endpoint):
        result = []
        for page in range(1, 101):
            url = "https://api.github.com/repos/" + repo + "/" + endpoint + ("&" if "?" in endpoint else "?") + "per_page=100&page=" + str(page)
            req = Request(url, headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"})
            with urlopen(req, timeout=30) as response:
                batch = json.load(response)
            if not isinstance(batch,list):
                raise ValueError("unexpected API response")
            result.extend(batch)
            if len(batch)<100:
                return result
        raise ValueError("pagination limit exceeded")
    def scoped(name):
        return name == "efx" or name.startswith(("auto/efx/","plano/efx-","revert-3-plano/efx-"))
    branches = [{"name":b["name"],"head_sha":b["commit"]["sha"]} for b in pages("branches") if scoped(b["name"]) or b["name"]=="main"]
    prs = [{"number":p["number"],"head":p["head"]["ref"],"head_sha":p["head"]["sha"],"base":p["base"]["ref"],"state":p["state"],"draft":p["draft"],"merged_at":p["merged_at"]} for p in pages("pulls?state=all") if scoped(p["head"]["ref"]) and p["head"]["repo"] and p["head"]["repo"]["full_name"]==repo and (scoped(p["base"]["ref"]) or p["base"]["ref"]=="main")]
    issues = [{"number":i["number"],"state":i["state"],"title":i["title"]} for i in pages("issues?state=all") if "pull_request" not in i and (i["number"] in (5,6,8) or any(l["name"].lower()=="efx" for l in i["labels"]))]
    return {"project":"EFX","authority":"main","branches":branches,"prs":prs,"issues":issues,"scope":"EFX branch prefixes, issues 5/6/8 or EFX label; unknown items require classification"}

if __name__=="__main__":
    print(json.dumps(collect(os.environ["GITHUB_REPOSITORY"],os.environ["GITHUB_TOKEN"]),indent=2))

def reconcile(persisted, live):
    """Use live identity and lifecycle, retaining declared activity bindings only."""
    declared = {b["name"]: b for b in persisted["branches"]}
    result = dict(persisted)
    result["branches"] = []
    for b in live["branches"]:
        name = b["name"]
        record = dict(declared.get(name, {}), name=name, sha=b["head_sha"])
        record["prs"] = [p["number"] for p in live["prs"] if p["head"] == name and p["head_sha"] == b["head_sha"]]
        result["branches"].append(record)
    result["prs"] = live["prs"]
    result["issues"] = live["issues"]
    return result
