"""Linux 离线编译本次相机取帧动态库。无安装、启动、串口或权限操作。"""
import sys
from pathlib import Path
import tempfile
import subprocess

HERE=Path(__file__).resolve().parent
src=HERE.parents[2]/'scripts/wsl_interop/fix003'
sys.path.insert(0,str(src))
from build import toolchain, ENV
from setup_mvp import CHECK,e
create=e.create
# 只复用已有采集图及散列函数，未编译原应用程序或受保护的专用入口。
cam=(src/'camera.h').read_text().split('#if WIN_ID == 6')[0]
cam=cam.replace(', image[sizeof latest]','').replace('arrived=GetTickCount64();','arrived=qpc();')
old='11f07053c12437278bc904e8070c43af8be0eb19a683aff728495607b54ff8d7'
new='0883a3cbb335995df07ef56470432501904e00b284361e5f989e879082cbb60d'
assert cam.count(old)==1 and e.read(CHECK/'changed.json')['camera']['sha']==new
cam=cam.replace(old,new)
assert 'arrived=qpc()' in cam and 'task(' not in cam and 'main(' not in cam
hash_code=(src/'windows.c').read_text().split('static BOOL same_sha(')[1].split('#if WIN_ID != 5')[0]
with tempfile.TemporaryDirectory(prefix="rx08-camera-") as td:
    tmp=Path(td)
    (tmp/'directshow_source.h').write_text('static BOOL same_sha('+hash_code+cam)
    usr=toolchain(tmp)
    llvm=usr/'lib/llvm-14'
    cross=usr/'x86_64-w64-mingw32'
    env={**ENV,'LD_LIBRARY_PATH':str(llvm/'lib')}
    subprocess.run([llvm/'bin/clang','--target=x86_64-w64-windows-gnu','-isystem',cross/'include',
                  '-I',tmp,'-ffreestanding','-std=c11','-Os','-Wall','-Wextra','-Werror','-fno-ident',
                  '-c',e.LEGACY/'source.c','-o','capture.o'],env=env,cwd=tmp,check=True)
    subprocess.run([llvm/'bin/ld.lld','-m','i386pep','-shared','-e','entry','--no-insert-timestamp',
                    '--dynamicbase','--nxcompat','--high-entropy-va','-s','-o','rx08-camera.dll',
                    'capture.o','-L',cross/'lib','-lkernel32','-lole32','-loleaut32','-luuid',
                    '-lstrmiids','-lbcrypt','-lmsvcrt'],env=env,cwd=tmp,check=True)
    create(CHECK/'rx08-camera.dll',(tmp/'rx08-camera.dll').read_bytes())
print('RX08 DirectShow MJPG library built offline')
