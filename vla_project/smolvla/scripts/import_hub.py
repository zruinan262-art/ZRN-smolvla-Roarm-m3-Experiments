"""Import pinned public snapshots directly to F without a second blob copy."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import shutil
import time
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path("/mnt/f/VLA_Resources/SmolVLA")
HUB = "https://huggingface.co"
ITEMS = (
    ("models", "polrolnik2/smolvla_roarm_m3_candy_pick_place", "e5c7ba30120e9607d23d64481b8ee7eee8fcf43a"),
    ("datasets", "rtrtwrw/roarm_m3_candy_pick_place", "b0f360f313dec836d91c4cdc6e825f6b14c29891"),
    ("models", "lerobot/smolvla_base", "5e8d12a6e2975b0e5e5fce7c8caf47c371d257b6"),
)


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def open_url(url):
    return urlopen(Request(url, headers={"User-Agent": "SmolVLA local archival verifier",
                                         "Cache-Control": "no-cache"}), timeout=75)


def download(item):
    kind, repo, revision, entry = item
    name = entry["rfilename"]
    path = ROOT / kind / repo.split("/")[-1] / revision / name
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".partial")
    scope = "datasets/" if kind == "datasets" else ""
    expected = entry["size"]
    upstream = (entry.get("lfs") or {}).get("sha256")
    for attempt in range(4):
        try:
            if not path.exists():
                url = f"{HUB}/{scope}{repo}/resolve/{revision}/{quote(name)}?download=true&verify={time.time_ns()}"
                with open_url(url) as response, partial.open("wb") as out:
                    shutil.copyfileobj(response, out, length=1024 * 1024)
                with partial.open("rb") as content:
                    digest = hashlib.file_digest(content, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else sha(content)
                if partial.stat().st_size != expected or (upstream and digest != upstream):
                    raise ValueError(f"bad size/hash for {name}")
                partial.rename(path)
            with path.open("rb") as content:
                digest = sha(content)
            if path.stat().st_size != expected or (upstream and digest != upstream):
                raise ValueError(f"existing destination needs independent review: {path}")
            print(f"OK {expected} {path.relative_to(ROOT)}", flush=True)
            return {"path": str(path.relative_to(ROOT)), "size": expected, "sha256": digest, "upstream_sha256": upstream}
        except (OSError, ValueError) as error:
            print(f"attempt {attempt + 1} {name}: {error}", flush=True)
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def sha(content):
    digest = hashlib.sha256()
    for block in iter(lambda: content.read(1024 * 1024), b""):
        digest.update(block)
    return digest.hexdigest()


def main():
    import os
    if not (ROOT / "manifests").is_dir() or not os.access(ROOT / "manifests", os.W_OK):
        raise RuntimeError("F drive is unavailable or read-only")
    tasks = []
    for kind, repo, revision in ITEMS:
        with open_url(f"{HUB}/api/{kind}/{repo}/revision/{revision}?blobs=true") as response:
            info = json.load(response)
        if info["sha"] != revision or info.get("private") or info.get("gated"):
            raise RuntimeError(f"unexpected access or revision: {repo}")
        save_json(ROOT / "manifests" / (repo.replace("/", "--") + ".json"), info)
        selected = info["siblings"] if len(tasks) == 0 or kind == "datasets" else [
            entry for entry in info["siblings"] if entry["rfilename"] in {"README.md", "config.json"}
        ]
        tasks.extend((kind, repo, revision, entry) for entry in selected)
    if shutil.disk_usage(ROOT).free < sum(t[-1]["size"] for t in tasks) + 2 * 1024**3:
        raise RuntimeError("Insufficient free space on F")
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(download, task) for task in tasks]
        results, errors = [], []
        for future in concurrent.futures.as_completed(futures):
            try:
                results.append(future.result())
            except (OSError, ValueError) as error:
                errors.append(str(error))
    results.sort(key=lambda record: record["path"])
    save_json(ROOT / "manifests" / "import-results.json", {"files": results, "errors": errors})
    (ROOT / "manifests" / "SHA256SUMS").write_text("".join(
        f'{r["sha256"]}  {r["path"]}\n' for r in results
    ))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
