"""一次性安装。此文件和测试程序都不加入 allow；待安装字节固定到本轮审核值。"""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

USER = Path("/home/robotuser/.codex")
BASE = USER / "roarm-windows/v1"
WIN = Path("/mnt/c/Users/localuser/AppData/Local/RoArmCodex/WSL-INTEROP-FIX-003")
OUT = Path("/mnt/f/VLA_Resources/Toolchain/outputs/WSL-INTEROP-FIX-003")
SRC = Path("/home/robotuser/roarm_ws/vla_project/scripts/wsl_interop/fix003")
RULE = USER / "rules/roarm-windows.rules"
CLI = Path("/home/robotuser/.nvm/versions/node/v24.22.3/lib/node_modules/@openai/"
           "codex/node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/bin/codex")
MANIFEST = "eeb3dac92bd78d39b4192462d4753ac1edeed4fdfa85bfc6f7740c343c127357"
PROBE = "aae616d06137e471b33008f643fe155fdfd3919264499b22e7d496b195b8b582"
ORIGINALS = {
    USER/"config.toml":"ab56e0614b09f14dd3aeaaf7cd1d1ac7d6471e6a539907c9d20012956b2cd7a3",
    USER/"rules/default.rules":"df09c172e38bfa04413b360218ec2a655a306825dc9686518815520f460bc18f"}
NAMES = [f"WIN-{i:03}" for i in range(1,8)]

def check(ok,reason):
    if not ok: raise RuntimeError(str(reason))

def verified(path,expected):
    # 在同一份内存数据上校验并安装，避免读两次待发布路径。
    check(path.resolve(strict=True)==path and path.is_file() and path.stat().st_size<2000000,path)
    data=path.read_bytes()
    check(hashlib.sha256(data).hexdigest()==expected,path)
    return data

def create(path,data,mode=0o600):
    # 仅创建全新文件。拒绝覆盖任何同名对象。
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode),"wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    check(path.read_bytes()==data,path)

def install():
    check(len(sys.argv)==1 and os.getuid()==1000,"仅限当前用户，拒绝参数和 sudo")
    os.umask(0o077)
    for path in (USER,USER/"rules",USER/"backups",WIN.parent.parent):
        check(path.resolve(strict=True)==path and path.is_dir(),path)
        if not str(path).startswith("/mnt/"):
            check(path.stat().st_uid==os.getuid() and not stat.S_IMODE(path.stat().st_mode)&0o022,path)
    for path in (BASE.parent,WIN.parent,RULE):
        check(not os.path.lexists(path),"同名对象已存在，停止 "+str(path))
    check(Path("/mnt/c/Windows/System32/nvidia-smi.exe").is_file(),"缺少 GPU 系统工具")
    table=verified(OUT/"SHA256SUMS",MANIFEST)
    files={n:verified(OUT/n,h) for h,n in (row.split() for row in table.decode().splitlines())}
    check(set(files)==set(NAMES+[x+".exe" for x in NAMES if x!="WIN-003"]+[RULE.name]),"清单")
    probe=verified(SRC/"session_check.py",PROBE)
    prior={path:verified(path,h) for path,h in ORIGINALS.items()}
    # 备份留在受保护的用户目录，专用规则原先不存在。
    backup=USER/"backups"/("WSL-INTEROP-FIX-003-"+time.strftime("%Y%m%dT%H%M%S%z"))
    backup.mkdir(mode=0o700)
    (backup/"rules").mkdir(mode=0o700)
    for path,data in prior.items(): create(backup/path.relative_to(USER),data)
    create(backup/"SHA256SUMS","".join(f"{h}  {p.relative_to(USER)}\n"
           for p,h in ORIGINALS.items()).encode())
    create(backup/"roarm-windows.rules.ABSENT",b"Absent before install\n")
    create(backup/"session_check.py",probe)
    print("backup",backup,flush=True)
    BASE.parent.mkdir(mode=0o700)
    BASE.mkdir(mode=0o700)
    WIN.parent.mkdir()
    WIN.mkdir()
    for name in NAMES:
        if name!="WIN-003": create(WIN/(name+".exe"),files[name+".exe"],0o500)
        create(BASE/name,files[name],0o500)
    create(BASE/"SHA256SUMS",table,0o400)
    print("deployed",BASE,WIN,flush=True)
    # 先用唯一无硬件入口自检。若此处失败，规则不会发布。
    check_argv=[str(BASE/NAMES[0])]
    run=subprocess.run(check_argv,capture_output=True,timeout=20)
    print("pre-rule WIN-001",run.returncode,run.stdout[:100],run.stderr[:180],flush=True)
    check(run.returncode==0 and run.stdout.strip()==b"WINDOWS_OK","互操作自检未通过")
    # 先校验完整候选规则，再以同文件系统硬链接一次性发布，拒绝并发覆盖。
    candidate=backup/"approved-rules.txt"
    create(candidate,files[RULE.name],0o400)
    for name in NAMES:
        raw=subprocess.check_output([CLI,"execpolicy","check","-r",candidate,
            "-r",USER/"rules/default.rules","--",str(BASE/name)],timeout=15)
        result=json.loads(raw)
        check(result.get("decision")=="allow" and len(result["matchedRules"])==1,name)
    for path,data in prior.items(): check(path.read_bytes()==data,path)
    os.link(candidate,RULE)
    print("published",RULE,flush=True)
    # 两个全新会话。仅回环提供固定调用，验收代码既不批准请求也不改权限。
    subprocess.run(["/usr/bin/python3","-I","-B",backup/"session_check.py"],
                   check=True,timeout=150)
    for path,data in prior.items(): check(path.read_bytes()==data,path)
    print("verified two sessions, 4 real Windows outputs, old settings unchanged",flush=True)

if __name__=="__main__":
    install()
