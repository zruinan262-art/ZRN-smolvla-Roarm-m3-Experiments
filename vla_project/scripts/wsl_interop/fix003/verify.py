"""离线验收。只运行非相机的 Linux 参数拒绝路径，不运行任何 Windows 设备程序。"""
import argparse
import ast
import hashlib
import io
import json
import base64
import os
from pathlib import Path
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

ROOT = Path("/home/robotuser/.codex")
BASE = ROOT/"roarm-windows/v1"
WIN = Path("/mnt/c/Users/localuser/AppData/Local/RoArmCodex/WSL-INTEROP-FIX-003")
OUT = Path("/mnt/f/VLA_Resources/Toolchain/outputs/WSL-INTEROP-FIX-003")
RULE = "roarm-windows.rules"
CLI = Path("/home/robotuser/.nvm/versions/node/v24.22.3/lib/node_modules/@openai/"
           "codex/node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/bin/codex")
NAMES = [f"WIN-{i:03}" for i in range(1,8)]

def require(value,msg):
    if not value: raise ValueError(str(msg))

def sha(data):
    return hashlib.sha256(data).hexdigest()

def check_rules(rule):
    # 固定语法检查可发现额外放行，即使它不在下方的反例集合内。
    body = ast.parse(rule.read_text()).body
    require(len(body)==7,"规则数量")
    for name,node in zip(NAMES,body):
        call=node.value
        require(isinstance(node,ast.Expr) and isinstance(call,ast.Call)
                and isinstance(call.func,ast.Name) and call.func.id=="prefix_rule"
                and not call.args,"不是 prefix_rule")
        keys={k.arg:ast.literal_eval(k.value) for k in call.keywords}
        require(set(keys)=={"match","not_match","pattern","decision"} and
                keys["pattern"]==[str(BASE/name)] and keys["decision"]=="allow",name)
    # 同时检查独立规则和包含历史规则的组合，避免把既有白名单误报为本次新增。
    examples=[]
    for name in NAMES:
        examples += [([str(BASE/name)],True),([str(BASE/name),"--extra"],True),
                     ([name],False),(["/tmp/"+name],False),([str(OUT/name)],False),
                     ([str(BASE/name)+".bak"],False),([str(WIN/(name+".exe"))],False)]
    examples.extend((cmd,False) for cmd in [
        ["powershell.exe"],["cmd.exe"],["python.exe"],["bash"],["sh"],
        ["/mnt/c/Windows/System32/cmd.exe","/d","/c","echo WINDOWS_OK"],
        ["/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe","-NoProfile",
         "-NonInteractive","-Command","Write-Output WINDOWS_OK"],
        ["/mnt/c/Windows/System32/nvidia-smi.exe"],["/bin/bash",str(BASE/NAMES[0])],
        ["/bin/sh","-c",str(BASE/NAMES[0])],["/usr/bin/env",str(BASE/NAMES[0])],
        [str(BASE/"WIN-008")],["/mnt/f/Robot_Experiments/M1-Static.cmd"],
        ["/mnt/f/Robot_Experiments/M1-RX2.cmd"],[str(BASE/"WIN-001")+";echo NO"]])
    def check(case):
        rules, (args,want)=case
        p=subprocess.run([CLI,"execpolicy","check",*rules,"--",*args],
                         capture_output=True,timeout=20,check=True)
        j=json.loads(p.stdout)
        require((j.get("decision")=="allow" and len(j["matchedRules"])==1) if want
                else not j["matchedRules"],args)
    configs=[["-r",rule],["-r",ROOT/"rules/default.rules","-r",rule]]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(check,[(cfg,e) for cfg in configs for e in examples]))
    return {"normal_allow":7,"suffix_still_matches_prefix":7,"no_match":len(examples)-14,
            "sets":["new","existing+new"],"checks":len(examples)*2}

def check_archive():
    from PIL import Image
    # 整份文件先验摘要；这里只按数据读取固定范围，不解释任何 JS。
    data=Path("/mnt/f/Robot_Experiments/M1.html").read_bytes()
    require(sha(data)=="3380526bc11b565c16c39d03eebc90c18fffe5ee508c3e073286b467d313a6c3",
            "M1 归档变动")
    obj=json.loads(data[232634:24050411])
    records=[(t["stat"]["requested_hz"],len(t["frames"])) for t in obj["trials"]]
    require(records==[(20,96),(10,50),(20,100),(10,50)],"M1 时间轴")
    frames=re.findall(br'data:image/jpeg;base64,([^"]+)"',data[232634:24050411])
    require(len(frames)==296,"M1 预览数量")
    for frame in frames:
        require(len(frame)<131072,"图片过大")
        with Image.open(io.BytesIO(base64.b64decode(frame,validate=True))) as im:
            require(im.format=="JPEG" and im.size==(960,540),"图像规格")
            im.load()
    return len(frames)

def main(installed):
    base,win,rule,index=(BASE,WIN,ROOT/"rules"/RULE,BASE/"SHA256SUMS") if installed else (
        OUT,OUT,OUT/RULE,OUT/"SHA256SUMS")
    digests={n:h for h,n in (s.split() for s in index.read_text().splitlines())}
    require(set(digests)==set(NAMES+[n+".exe" for n in NAMES if n!="WIN-003"]+[RULE]),"文件列表")
    require(sha(rule.read_bytes())==digests[RULE],"规则校验")
    report={"installed":installed,"manifest":sha(index.read_bytes()),"rules":check_rules(rule)}
    # 忽略参数、污染 PATH、空参数、带 shell 元字符的字符串都不能启动子进程。
    attacks=["","--help","--command","-c","; echo UNEXPECTED","$(echo UNEXPECTED)",
             "& calc.exe","a\nb","--","--output=C:\\temp","/tmp/substitute.sh"]
    rejected=0
    for name in NAMES:
        path=base/name
        binary=path.read_bytes()
        require(sha(binary)==digests[name] and str(BASE/name).encode() in binary,name)
        readelf=subprocess.check_output(["/usr/bin/readelf","-lW",path],text=True)
        require("INTERP" not in readelf and "DYNAMIC" not in readelf,name+" 需要动态库")
        require(b"REJECT_ARGUMENTS" in binary and b"REJECT_PATH" in binary,name)
        if name not in ("WIN-005","WIN-006"):
            for attack in attacks:
                p=subprocess.run([path,attack],capture_output=True,timeout=4,
                    env={"PATH":"/tmp","BASH_ENV":"/tmp/unknown","WSLENV":"unknown"})
                require(p.returncode==64 and b"REJECT_ARGUMENTS" in p.stderr,name)
                rejected+=1
        if name=="WIN-003":
            require(b"/mnt/c/Windows/System32/nvidia-smi.exe" in binary and
                    b"--query-gpu=" in binary and
                    Path("/mnt/c/Windows/System32/nvidia-smi.exe").is_file(),name)
            continue
        exe=win/(name+".exe")
        b=exe.read_bytes()
        require(sha(b)==digests[exe.name] and b in binary and str(WIN/exe.name).encode() in binary,name)
        imports=subprocess.check_output(["/usr/bin/objdump","-p",exe],text=True)
        dlls={d.lower() for d in re.findall(r"DLL Name: (\S+)",imports)}
        require(dlls and dlls<={"kernel32.dll","gdi32.dll","user32.dll","advapi32.dll",
            "msvcrt.dll","bcrypt.dll","crypt32.dll","ole32.dll","oleaut32.dll"},dlls)
        require("NX_COMPAT" in imports and "DYNAMIC_BASE" in imports,name+" Windows 保护")
        require(not re.search(r"CreateProcess|WinExec|ShellExecute|LoadLibrary|RegSet|"
                              r"(?:Set|Get)Comm[A-Z]|WSAStartup|WinHttp|URLDownload|_popen|\bsystem\b",
                              imports),name+" 非授权导入")
        for bad in ("cmd.exe","powershell.exe","python.exe",".ps1",".cmd","COM4","M1-RX"):
            require(all(bad.encode(e) not in b for e in ("ascii","utf-16-le")),name+" 禁用字符串")
        if name in ("WIN-001","WIN-002","WIN-004","WIN-005"):
            require("CreateFileW" not in imports and "CreateDirectoryW" not in imports,name)
        if name=="WIN-002":
            require("RegEnumValueW" in imports and "RegOpenKeyExW" in imports,name)
        if name in ("WIN-005","WIN-006"):
            require(b"vid_05a3&pid_9230" in b and "MessageBoxW" in imports and
              b"11f07053c12437278bc904e8070c43af8be0eb19a683aff728495607b54ff8d7" in b,name)
        if name=="WIN-006":
            require("CreateDirectoryW" in imports and
                    "F:\\VLA_Resources\\Camera\\CAM-001\\Outputs".encode("utf-16-le") in b,name)
        if name=="WIN-007":
            require("CreateDirectoryW" not in imports and "MessageBoxW" not in imports,name)
    report.update(static_ELF=7,static_PE=6,guard_rejections=rejected,
                  camera="static only",offline_jpeg=check_archive())
    if installed:
        targets=[ROOT/"config.toml",rule,BASE,WIN,Path("/mnt/c/Windows/System32")]
        for p in targets:
            require(not os.access(p,os.W_OK),str(p)+" 在当前沙箱中可写")
        report["read_only_from_sandbox"]=len(targets)
    print(json.dumps(report,ensure_ascii=False))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed",action="store_true",help="只读检查正式安装目录")
    main(parser.parse_args().installed)
