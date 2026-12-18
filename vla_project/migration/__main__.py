"""VLA-DEV-010 的本地迁移入口。"""
import argparse
from contextlib import contextmanager
import errno
import fcntl
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time

from app.checkpoint import sha256
from app.policy import verify_source
from scripts.fetch_pi0 import WEIGHT, verify_weight

PROJECT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads(Path(__file__).with_name("manifest.json").read_text())
LOCK = Path(__file__).with_name(MANIFEST["python"]["lock"])
BUILD_LOCK = LOCK.with_name(MANIFEST["python"]["build_lock"])
OFFLINE = dict(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_DATASETS_OFFLINE="1",
               WANDB_MODE="disabled", HF_HUB_DISABLE_IMPLICIT_TOKEN="1",
               HF_HUB_DISABLE_TELEMETRY="1")


def status(step, result, **details):
    print(json.dumps(dict(step=step, status=result, **details), ensure_ascii=False), flush=True)


def run(*command, env, capture=False):
    # 子进程以项目目录为模块根，捕获的预检诊断仍保留在异常中。
    result = subprocess.run(command, cwd=PROJECT, env=env, check=False,
                            text=True, capture_output=capture)
    if result.returncode:
        raise RuntimeError(f"{command[0]} exit={result.returncode} {result.stderr or ''}".strip())
    return result.stdout.strip() if capture else None


def verify_file(path, entry):
    if path.stat().st_size != entry["bytes"] or sha256(path) != entry["sha256"]:
        raise ValueError(f"大小或 SHA256 不匹配：{path}")


def verify_tokenizer(cache):
    entry = MANIFEST["tokenizer"]
    repo = cache / ("models--" + entry["repo"].replace("/", "--"))
    if (repo / "refs/main").read_text().strip() != entry["revision"]:
        raise ValueError("Tokenizer main 缓存 revision 不匹配")
    for name, expected in entry["files"].items():
        verify_file(repo / "snapshots" / entry["revision"] / name, expected)


def restore_tokenizer(cache, archive):
    if sha256(archive) != MANIFEST["tokenizer"]["archive_sha256"]:
        raise ValueError("Tokenizer 归档 SHA256 不匹配")
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".tokenizer-", dir=cache) as work:
        folder = Path(work)
        entry = MANIFEST["tokenizer"]
        repo = folder / ("models--" + entry["repo"].replace("/", "--"))
        members = [repo / "refs/main", *(repo / "snapshots" / entry["revision"] / name
                                        for name in entry["files"])]
        # 只读归档白名单。将归档内部 blob 链接还原成普通文件，避免 tar 链接兼容问题。
        with tarfile.open(archive, "r:gz") as package:
            for path in members:
                relative = path.relative_to(folder).as_posix()
                path.parent.mkdir(parents=True, exist_ok=True)
                stream = package.extractfile(relative)
                if stream is None:
                    raise ValueError(f"Tokenizer 归档缺少普通文件：{relative}")
                with stream, path.open("xb") as target:
                    shutil.copyfileobj(stream, target)
        verify_tokenizer(folder)
        target = cache / repo.name
        # 用户已有缓存用原路径校验。若其中有其他 revision，保留供人工处置。
        if os.path.lexists(target):
            raise ValueError(f"请使用独立 --cache 或人工检查已有缓存：{target}")
        repo.rename(target)


def quarantine(path):
    directory = Path(tempfile.mkdtemp(prefix=".quarantine-", dir=path.parent))
    path.rename(directory / path.name)
    status(path.name, "QUARANTINED", path=str(directory / path.name))


def recover_model(folder, repair):
    complete = True
    for name, expected in MANIFEST["models"]["files"].items():
        path = folder / name
        if not os.path.lexists(path):
            complete = False
            continue
        try:
            verify_file(path, expected)
        except (ValueError, FileNotFoundError):
            if not repair:
                raise
            quarantine(path)
            complete = False
    # 旧 SCP partial 与 Hub 固定 revision 缓存分开。
    partial = folder / (WEIGHT + ".partial")
    if repair and not complete and os.path.lexists(partial):
        quarantine(partial)
    return complete


def subprocess_env(args):
    env = os.environ.copy()
    for key in ("PYTHONHOME", "PYTHONPATH"):
        env.pop(key, None)
    env["PIP_CONFIG_FILE"] = os.devnull
    env.update(OFFLINE, HF_HOME=str(args.cache.parent), HF_HUB_CACHE=str(args.cache),
               VLA_FFMPEG_BIN_DIR=str(args.ffmpeg), GIT_OPTIONAL_LOCKS="0")
    return env


def restore_source(source, env):
    entry = MANIFEST["code"]
    work = source.with_name(source.name + ".migration-checkout")
    env = dict(env, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
    if not (work / ".git").is_dir():
        work.mkdir(parents=True, exist_ok=True)
        if any(work.iterdir()):
            raise ValueError(f"源码临时目录非空：{work}")
        run("git", "init", str(work), env=env)
    try:
        run("git", "-C", str(work), "cat-file", "-e", entry["revision"] + "^{commit}",
            env=env, capture=True)
    except RuntimeError:
        run("git", "-C", str(work), "fetch", "--depth", "1", entry["url"], entry["revision"], env=env)
    run("git", "-C", str(work), "checkout", "--detach", entry["revision"], env=env)
    verify_source(work)
    work.rename(source)


def verify_dependencies(python, env):
    run(python, "-I", "-c", "import sys; assert sys.prefix != sys.base_prefix and sys.version_info[:2] == (3, 10)", env=env)
    run(python, "-I", "-m", "pip", "check", env=env)
    versions = run(python, "-I", "-m", "pip", "list", "--format=freeze", env=env, capture=True)
    expected = {row.lower() for row in LOCK.read_text().splitlines()}
    actual = {row.lower() for row in versions.splitlines()}
    if actual != expected:
        raise ValueError(f"固定依赖不一致，缺失或版本差异：{sorted(expected - actual)}；额外：{sorted(actual - expected)}")


def install_environment(args, env):
    folder = args.python.parent.parent
    if args.python != folder / "bin/python":
        raise ValueError("安装目标必须是独立 venv 的 bin/python")
    marker = folder.with_name(folder.name + ".migration-owned")
    if folder.resolve() in {Path.home() / "vla_envs" / name for name in ("waveshare", "smolvla")}:
        raise ValueError("已有本地 VLA 环境受保护")
    if not marker.exists():
        if os.path.lexists(folder):
            raise ValueError("已有环境版本不符。请选择新的 --python 路径")
        folder.parent.mkdir(parents=True, exist_ok=True)
        with marker.open("x") as file:
            file.write(MANIFEST["python"]["sha256"] + "\n")
    if (marker.is_symlink() or marker.read_text().strip() != MANIFEST["python"]["sha256"]
            or folder.is_symlink() or (folder.exists() and not folder.is_dir())):
        raise ValueError("迁移环境归属校验失败")
    try:
        run(args.python, "-I", "-m", "pip", "--version", env=env, capture=True)
    except (FileNotFoundError, RuntimeError):
        run(sys.executable, "-I", "-m", "venv", str(folder), env=env)
    with tempfile.TemporaryDirectory(prefix="locked-install-", dir=args.root) as work:
        run("bash", "scripts/install_cloud.sh", str(args.python), str(args.source),
            str(Path(work) / "install"), "--apply", str(LOCK), str(BUILD_LOCK), env=env)


def gpu_visible(env):
    # 先检查驱动是否暴露设备。实际 CUDA/BF16 核验另由 PyTorch 完成。
    if not shutil.which("nvidia-smi"):
        return False
    try:
        devices = run("nvidia-smi", "--query-gpu=name,compute_cap,memory.free,driver_version",
                      "--format=csv,noheader,nounits", env=env, capture=True)
    except RuntimeError as error:
        status("gpu_probe", "UNAVAILABLE", reason=str(error))
        return False
    if not devices:
        return False
    name, capability, memory, driver = devices.splitlines()[0].split(", ")
    system = MANIFEST["system"]
    if (tuple(map(int, capability.split("."))) < tuple(system["gpu_min_compute"])
            or int(memory) < system["gpu_min_free_gib"] * 1024):
        raise ValueError(f"首张 GPU 未达到原生 BF16/空闲显存门槛：{devices}")
    status("gpu_probe", "DRIVER_VISIBLE", gpu=name, compute=capability, free_mib=int(memory), driver=driver)
    return True


def loopback(policy_config=None, source=None):
    from app.observation import Frame, Observation
    from app.policy import MockPolicy
    from app.transport import PolicyClient, PolicyServer
    from scripts._pi0 import adapter, load_config
    from scripts.load_model import smoke_observation

    session = "migration"
    if policy_config is None:
        policy = MockPolicy(6)

        def observation():
            return Observation((0.0,) * 6, {"observation.images.synthetic": Frame(1, 1, b"\0\0\0")},
                               "Pick up the red block.", time.time(), session, 0)
    else:
        config = load_config(Path(policy_config))
        if config["device"] != "cuda" or Path(config["source"]).expanduser().resolve() != Path(source).resolve():
            raise ValueError("策略配置必须使用本轮固定源码与 CUDA")
        policy = adapter(config)
        policy.load()

        def observation():
            return smoke_observation(policy, session)

    with PolicyServer(lambda: policy, policy.width, max_sessions=1).start() as server:
        host, port = server.server_address
        if host != "127.0.0.1":
            raise ValueError("测试策略服务必须绑定回环")
        client = PolicyClient(port, policy.width, timeout=10)
        try:
            client.reset(session)
            values = client.predict(observation()).values
            if policy_config is None and values != (0.01,) * 6:
                raise ValueError("回环动作响应与预期不一致")
        finally:
            client.close()


@contextmanager
def apply_lock(root):
    root.mkdir(parents=True, exist_ok=True)
    # 同一存储根只允许一次迁移。进程退出后内核释放锁，残留锁文件可复用。
    with (root / ".migration.lock").open("a") as file:
        fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def check(step, action):
    try:
        action()
    except FileNotFoundError as error:
        status(step, "MISSING", reason=str(error))
        return False
    except (OSError, RuntimeError, ValueError) as error:
        status(step, "FAILED", reason=str(error))
        return False
    status(step, "VERIFIED")
    return True


def verify_model(folder):
    verify_file(folder / "config.json", MANIFEST["models"]["files"]["config.json"])
    verify_weight(folder / WEIGHT)


def runtime(args, env, module, *options):
    run("bash", "scripts/with_ffmpeg.sh", "cloud", "env", f"PYTHONPATH={args.source}",
        str(args.python), "-B", "-m", module, *options, env=env)


def bootstrap(args, env):
    steps = ["system", "gpu", "source", "dependencies", "tokenizer", "model"]
    release = platform.freedesktop_os_release()
    detected = dict(os=release.get("ID"), release=release.get("VERSION_ID"),
                    architecture=platform.machine(), python=platform.python_version())
    if not args.apply:
        ancestor = next(path for path in (args.root, *args.root.parents) if path.is_dir())
        status("bootstrap", "DRY_RUN", steps=steps, disk_free=shutil.disk_usage(ancestor).free,
               paths={name: str(getattr(args, name)) for name in
                      ("root", "source", "python", "model", "cache", "tokenizer_archive", "ffmpeg")},
               system=detected, network=args.allow_network)
        return 0
    if not gpu_visible(env):
        status("gpu", "PENDING_GPU_VERIFICATION")
        return 3
    system = MANIFEST["system"]
    if any(value != system[key] for key, value in detected.items()):
        raise ValueError("系统或 Python 与本轮固定环境不符")
    if not (args.ffmpeg / "ffmpeg").is_file():
        raise ValueError("先提供含 libsvtav1 的 FFmpeg bin 目录")
    run("bash", "scripts/with_ffmpeg.sh", "cloud", "true", env=env)
    status("system", "VERIFIED", **detected)
    with apply_lock(args.root):
        if not args.source.exists():
            if not args.allow_network:
                raise ValueError("源码缺失，需提供固定 checkout 或启用网络恢复")
            restore_source(args.source, env)
        verify_source(args.source)
        status("source", "VERIFIED")
        try:
            verify_dependencies(str(args.python), env)
        except (OSError, ValueError, RuntimeError):
            if not args.allow_network:
                raise
            install_environment(args, env)
            verify_dependencies(str(args.python), env)
        status("dependencies", "VERIFIED")
        runtime(args, env, "scripts.check_runtime", "--profile", "cloud-cuda")
        try:
            verify_tokenizer(args.cache)
        except FileNotFoundError:
            restore_tokenizer(args.cache, args.tokenizer_archive)
        run(args.python, "-B", "-m", "scripts.check_tokenizer", args.cache,
            env=dict(env, PYTHONPATH=str(args.source)))
        status("tokenizer", "VERIFIED")
        if not recover_model(args.model, args.allow_network):
            if not args.allow_network:
                raise ValueError("模型资源缺失，需提供固定完整模型或启用网络恢复")
            download_env = dict(env, HF_HUB_OFFLINE="0", HF_ENDPOINT="https://huggingface.co")
            run(args.python, "-B", "-m", "scripts.fetch_pi0", args.model,
                "--download-weights", env=download_env)
            verify_file(args.model / "config.json", MANIFEST["models"]["files"]["config.json"])
        status("model", "VERIFIED")
    return 0


def verify(args, env):
    results = [
        check("source", lambda: verify_source(args.source)),
        check("dependencies", lambda: verify_dependencies(str(args.python), env)),
        check("tokenizer_files", lambda: verify_tokenizer(args.cache)),
        check("model", lambda: verify_model(args.model)),
    ]
    try:
        loopback()
    except OSError as error:
        if error.errno not in (errno.EACCES, errno.EPERM):
            raise
        status("communication", "PENDING_LOOPBACK_VERIFICATION", reason=str(error))
    else:
        status("communication", "VERIFIED_MOCK_TCP_ONLY")
    visible = gpu_visible(env)
    if not visible or not args.real_gpu:
        for step in ("cuda", "bf16", "strict_load", "real_inference", "real_policy_communication"):
            status(step, "PENDING_GPU_VERIFICATION")
        return 3 if all(results) else 2
    if not all(results):
        return 2
    runtime(args, env, "scripts.check_runtime", "--profile", "cloud-cuda")
    status("cuda_bf16", "VERIFIED")
    run(args.python, "-B", "-m", "scripts.check_tokenizer", args.cache,
        env=dict(env, PYTHONPATH=str(args.source)))
    runtime(args, env, "scripts.load_model", "--base-checkpoint", str(args.model),
            "--source", str(args.source), "--base-repeats", "5")
    status("strict_load", "VERIFIED")
    status("real_inference", "VERIFIED_SYNTHETIC_INPUT")
    if args.policy_config is None:
        status("real_policy_communication", "PENDING_TRAINED_CHECKPOINT")
        return 3
    run(args.python, "-B", "-c",
        "from migration.__main__ import loopback; import sys; loopback(*sys.argv[1:])",
        args.policy_config.resolve(), args.source, env=dict(env, PYTHONPATH=str(args.source)))
    status("real_policy_communication", "VERIFIED_SYNTHETIC_INPUT")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("bootstrap", "verify"))
    parser.add_argument("--root", type=Path, required=True)
    for name in ("source", "python", "model", "cache", "tokenizer-archive", "ffmpeg"):
        parser.add_argument("--" + name, type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    parser.add_argument("--allow-network", action="store_true")
    parser.add_argument("--real-gpu", action="store_true")
    parser.add_argument("--policy-config", type=Path)
    args = parser.parse_args()
    if ((args.action == "verify" and (args.apply or args.dry_run or args.allow_network))
            or (args.action == "bootstrap" and args.real_gpu)
            or (args.policy_config and not args.real_gpu)):
        parser.error("bootstrap 与 verify 参数不可混用")
    args.root = args.root.resolve()
    for name, default in {
        "source": MANIFEST["code"]["path"], "python": MANIFEST["python"]["path"] + "/bin/python",
        "model": MANIFEST["models"]["path"], "cache": MANIFEST["tokenizer"]["path"],
        "tokenizer_archive": MANIFEST["tokenizer"]["archive"], "ffmpeg": "ffmpeg-bin",
    }.items():
        # 保留 venv bin/python 的符号链接语义，避免 resolve 后落到系统解释器。
        setattr(args, name, Path(os.path.abspath(getattr(args, name) or args.root / default)))
    try:
        if (sha256(LOCK) != MANIFEST["python"]["sha256"]
                or sha256(BUILD_LOCK) != MANIFEST["python"]["build_sha256"]):
            raise ValueError("依赖锁 SHA256 不匹配")
        if args.action == "bootstrap":
            return bootstrap(args, subprocess_env(args))
        return verify(args, subprocess_env(args))
    except (OSError, ValueError, RuntimeError, KeyError, tarfile.TarError) as error:
        status(args.action, "FAILED", reason=str(error))
        return 2


if __name__ == "__main__":
    sys.exit(main())
