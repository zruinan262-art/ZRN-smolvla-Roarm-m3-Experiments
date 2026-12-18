"""WSL-INTEROP-FIX-003 的离线构建。只编译，不安装、不运行 Windows 程序。"""
from pathlib import Path
import hashlib
import os
import subprocess
import tempfile

SRC = Path(__file__).resolve().parent
CACHE = Path("/mnt/f/VLA_Resources/Toolchain/downloads/wsl-interop-002")
OUT = Path("/mnt/f/VLA_Resources/Toolchain/outputs/WSL-INTEROP-FIX-003")
BASE = Path("/home/robotuser/.codex/roarm-windows/v1")
WIN = Path("/mnt/c/Users/localuser/AppData/Local/RoArmCodex/WSL-INTEROP-FIX-003")
RULE = "roarm-windows.rules"
PACKAGES = ("clang-14", "libclang-common-14-dev", "libclang-cpp14", "lld-14",
            "mingw-w64-common", "mingw-w64-x86-64-dev")
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "SOURCE_DATE_EPOCH": "0"}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def toolchain(folder):
    """复用 F 盘原始包，不写入 /usr，不使用工作区提供的可执行工具或共享库。"""
    for package in PACKAGES:
        source, = CACHE.glob(package + "_*.deb")
        metadata = subprocess.check_output(["/usr/bin/apt-cache", "show", package],
                                           env=ENV, text=True)
        data = source.read_bytes()
        if "SHA256: " + digest(data) not in metadata.splitlines():
            raise ValueError("Ubuntu 包摘要不匹配 " + package)
        subprocess.run(["/usr/bin/dpkg-deb", "-x", "-", folder], env=ENV, input=data, check=True)
    return folder / "usr"

def compile_one(i, usr, tmp):
    """每个 ELF 使用独立的编译期常量。只有 WIN-003 使用已安装的 NVIDIA 系统工具。"""
    name = f"WIN-{i:03}"
    exe = name + ".exe"
    dest = WIN / exe
    header = [f'#define NAME "{name}"', f'#define LAUNCHER "{BASE/name}"']
    files = {}
    if i == 3:
        dest = Path("/mnt/c/Windows/System32/nvidia-smi.exe")
    else:
        llvm = usr / "lib/llvm-14"
        cross = usr / "x86_64-w64-mingw32"
        env = {**ENV, "LD_LIBRARY_PATH": str(llvm/"lib")}
        # 不链接第三方运行库。只导入 Windows 系统 DLL，禁用时间戳以便复现。
        subprocess.run([llvm/"bin/clang", "--target=x86_64-w64-windows-gnu",
            "-isystem", cross/"include", "-ffreestanding", "-std=c11", "-Os", "-Wall",
            "-Wextra", "-Werror", "-fno-ident", f"-DWIN_ID={i}", "-c", SRC/"windows.c",
            "-o", "native.o"], env=env, cwd=tmp, check=True)
        libs = ["kernel32", "advapi32", "user32", "gdi32", "ole32", "oleaut32", "uuid",
                "strmiids", "windowscodecs", "crypt32", "bcrypt", "msvcrt"]
        subprocess.run([llvm/"bin/ld.lld", "-m", "i386pep", "-e", "entry",
            "--subsystem", "console", "--no-insert-timestamp", "--dynamicbase", "--nxcompat",
            "--high-entropy-va", "-s", "-o", exe, "native.o", "-L", cross/"lib",
            *["-l"+lib for lib in libs]], env=env, cwd=tmp, check=True)
        files[exe] = (tmp/exe).read_bytes()
        # 比较完整 PE，比从运行时读取可写的散列清单更直接。
        header.append("static const unsigned char expected[] = {" +
                      ",".join(str(x) for x in files[exe]) + "};")
    header.append(f'#define PROGRAM "{dest}"')
    (tmp/"target.h").write_text("\n".join(header)+"\n")
    subprocess.run(["/usr/bin/gcc", "-std=c11", "-static", "-Os", "-s", "-Wall", "-Wextra",
        "-Werror", "-fstack-protector-strong", "-ffunction-sections", "-fdata-sections",
        "-Wl,--gc-sections,-z,noexecstack", "-I", tmp, f"-DWIN_ID={i}",
        SRC/"guard.c", "-o", name], env=ENV, check=True, cwd=tmp)
    files[name] = (tmp/name).read_bytes()
    return files

def rules():
    lines = ["# WSL-INTEROP-FIX-003. Absolute paths only. Extra arguments fail in each ELF."]
    for i in range(1,8):
        name = f"WIN-{i:03}"
        lines.append(f'prefix_rule(pattern=["{BASE/name}"], decision="allow", '
                     f'match=[["{BASE/name}"]], not_match=[["{name}"], ["/tmp/{name}"]])')
    return ("\n".join(lines)+"\n").encode()

def main():
    with tempfile.TemporaryDirectory(prefix="roarm-build-003-") as folder:
        tmp = Path(folder)
        usr = toolchain(tmp)
        files = {RULE: rules()}
        for i in range(1,8):
            files.update(compile_one(i,usr,tmp))
        # 构建结果在 F 盘，仅作待核验材料。授权规则绝不指向此处。
        OUT.mkdir(parents=True,exist_ok=True)
        if OUT.resolve()!=OUT:
            raise ValueError("构建目录有链接")
        for name, data in files.items():
            dest = OUT/name
            if dest.is_symlink(): raise ValueError("拒绝符号链接")
            dest.write_bytes(data)
        index = "".join(f"{digest(files[n])}  {n}\n" for n in sorted(files))
        (OUT/"SHA256SUMS").write_text(index)
        print(OUT, len(files), "files", digest(index.encode()))

if __name__ == "__main__":
    main()
