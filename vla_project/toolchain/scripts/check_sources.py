import concurrent.futures
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen


def public_json(url):
    with urlopen(url, timeout=15) as stream:
        return json.load(stream)


def wheel(path):
    distribution,version,*_ = path.name.split("-")
    url=f"https://pypi.org/pypi/{distribution.replace('_','-')}/{version}/json"
    meta=public_json(url)
    found=next(f for f in meta["urls"] if f["filename"]==path.name)
    with path.open("rb") as stream:
        digest=hashlib.file_digest(stream,"sha256").hexdigest() if hasattr(hashlib,"file_digest") else None
        if digest is None:
            hasher=hashlib.sha256()
            for chunk in iter(lambda:stream.read(1024*1024),b""):
                hasher.update(chunk)
            digest=hasher.hexdigest()
    assert digest==found["digests"]["sha256"] and path.stat().st_size==found["size"]
    info=meta["info"]
    return dict(name=info["name"],version=version,file=path.name,bytes=found["size"],sha256=digest,
                license=info.get("license_expression") or info.get("license") or
                [x for x in info.get("classifiers",[]) if x.startswith("License")],
                source=found["url"],metadata=url)


def hf(group,repo):
    meta=public_json(f"https://huggingface.co/api/{group}/{repo}")
    assert meta["id"]==repo and not meta["private"]
    return dict(repo=repo,revision=meta["sha"],license=(meta.get("cardData") or {}).get("license"),
                license_tags=[t for t in meta.get("tags",[]) if t.startswith("license:")],
                files=[f["rfilename"] for f in meta.get("siblings",[])],
                source="https://huggingface.co/"+("datasets/" if group=="datasets" else "")+repo)


if __name__ == "__main__":
    f_drive=Path("/mnt/f/VLA_Resources/Toolchain")
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        wheels=list(pool.map(wheel,sorted((f_drive/"downloads/wheels").glob("*.whl"))))
    print(json.dumps({"wheels":wheels,"public_hub_metadata":[
        hf("models","lerobot/smolvla_base"),
        hf("models","polrolnik2/smolvla_roarm_m3_candy_pick_place"),
        hf("datasets","rtrtwrw/roarm_m3_candy_pick_place")]},indent=2))
