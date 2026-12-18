"""只读 PnP、驱动、相机枚举。使用没有串口打开方法的 Metadata。"""
import sys, os, shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"rx06_fix_001"))
from device_status import Metadata,rx,camera,CAM_SHA,roi,inspect_driver
SITE=Path("F:/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/mvp-final-001-20261218T033807Z")
if __name__=="__main__":
    os.environ["TEMP"]=os.environ["TMP"]=str(SITE/"tmp")
    port=rx.Win.inventory(Metadata())
    idx,digest=camera.directshow()
    print("camera",idx,digest,"previous_path",digest==CAM_SHA,flush=True)
    info=dict(utc=rx.utc(),port=port,status=inspect_driver(),roi=roi(),serial_opens=0,tx=0,
              free=shutil.disk_usage(SITE).free,camera=dict(index=idx,sha=digest))
    rx.store(SITE/"checks"/("metadata.json" if digest==CAM_SHA else "changed.json"),info)
    print(port["com"],port["status"],info["roi"],info["status"])
