"""Read only small public Hub metadata, cards and configs."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

HUB = "https://huggingface.co"
EXPLICIT = re.compile(r"\bRoArm[- _]?M3[- _]S\b",re.I)
MAX_BYTES = 256_000


def read(url):
    try:
        with urlopen(url, timeout=12) as response:
            payload=response.read(MAX_BYTES+1)
        if len(payload)>MAX_BYTES:
            return None, "TOO_LARGE"
        return payload.decode("utf-8"), "OK"
    except (HTTPError, URLError, TimeoutError, UnicodeError) as error:
        return None, f"{type(error).__name__}: {getattr(error,'code','unavailable')}"


def parse(content):
    return json.loads(content) if content is not None else {}


def inspect(item):
    kind, repo=item
    raw,status=read(f"{HUB}/api/{kind}/{repo}")
    api=parse(raw)
    revision=api.get("sha")
    result={"repo":repo,"kind":kind,"revision":revision,"api_status":status}
    if not revision:
        return result
    prefix="datasets/" if kind=="datasets" else ""
    base=f"{HUB}/{prefix}{repo}/resolve/{revision}"
    card,card_status=read(base+"/README.md")
    names=[f["rfilename"] for f in api.get("siblings",[])]
    fname="meta/info.json" if kind=="datasets" else "config.json"
    data,data_status=read(base+"/"+fname)
    info=parse(data)
    fields={k:{"shape":v.get("shape"),"dtype":v.get("dtype"),"names":v.get("names")}
            for k,v in info.get("features",{}).items()
            if k in ("observation.state","action") or k.startswith("observation.images.")}
    result.update({"card":base+"/README.md","card_status":card_status,"config_status":data_status,
                   "explicit_m3s_card_mentions":[line[:250] for line in (card or "").splitlines()
                                                 if EXPLICIT.search(line)][:12],
                   "robot_type":info.get("robot_type"),"episodes":info.get("total_episodes"),
                   "frames":info.get("total_frames"),"fields":fields,"model_type":info.get("type"),
                   "camera_count":sum(k.startswith("observation.images.") for k in fields) if fields else None,
                   "possible_calibration_paths":[n for n in names if "calib" in n.lower() or n.endswith(".py")],
                   "camera_metadata_fallback_paths":sorted({"/".join(n.split("/")[:2]) for n in names
                                                            if n.startswith("videos/")})[:12],
                   "weight_file_names":[n for n in names if n.endswith(".safetensors")] if kind=="models" else []})
    return result


def main(out):
    searches={}
    for kind in ("datasets","models"):
        for q in ("roarm_m3","RoArm-M3-S","roarm-m3"):
            data,status=read(f"{HUB}/api/{kind}?search={q}&limit=50")
            searches[f"{kind}:{q}"]={"status":status,"repos":[i["id"] for i in parse(data)]}
    jobs=sorted({(key.split(":")[0],r) for key,value in searches.items() for r in value["repos"]})
    with ThreadPoolExecutor(max_workers=8) as pool:
        resources=list(pool.map(inspect,jobs))
    out.joinpath("public-resource-audit.json").write_text(json.dumps(
        {"searches":searches,"resources":resources,"large_files_downloaded":0},ensure_ascii=False,indent=2)+"\n")
    print(len(jobs), "repositories inspected",
          [(r["repo"],r["explicit_m3s_card_mentions"]) for r in resources if r.get("explicit_m3s_card_mentions")])


if __name__=="__main__":
    main(Path(sys.argv[1]))
