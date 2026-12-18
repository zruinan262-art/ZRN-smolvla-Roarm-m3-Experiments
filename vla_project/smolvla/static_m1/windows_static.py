"""M3S-SMOL-TRAIN-002.7-M1. PnP metadata and CAM-001 only. No COM handle or robot link."""
import hashlib,json,os,re,sys,time,tempfile,subprocess,shutil
from pathlib import Path
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from collections import deque

ROOT=Path(__file__).resolve().parent
SITE=ROOT.parent
PRIOR=Path(r'F:\VLA_Resources\RoArm-M3-S\Offline\M3S-USB-001\05-acceptance.json')
FLAGS=dict(phase="M3S-SMOL-TRAIN-002.7-M1",kind="REAL_STATIC_CAMERA",serial_opens=0,
           bytes_to_arm=0,action_adapter="LOCKED",training_eligible=False,
           arm_power="NOT_VERIFIED",joint_samples=0)
def write(file,d):
    tmp=file.with_suffix(".part")
    with tmp.open("x",encoding="utf8") as f:
        json.dump(d,f,ensure_ascii=False,indent=2,allow_nan=False)
    tmp.rename(file)
def ps(code):
    exe=Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
    r=subprocess.run([str(exe),"-NonInteractive","-NoProfile","-Command",
        "$ErrorActionPreference='Stop';[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);\n"+code],
        cwd=ROOT,timeout=24,capture_output=True)
    if r.returncode:
        raise RuntimeError("Windows PnP or DirectShow enumeration failed "+str(r.returncode))
    return json.loads(r.stdout.decode('utf-8-sig'))
def inventory(path):
    import winreg
    prev=json.loads(PRIOR.read_text(encoding="utf-8-sig"))
    ports={}
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"HARDWARE\DEVICEMAP\SERIALCOMM",0,winreg.KEY_READ) as key:
            for n in range(winreg.QueryInfoKey(key)[1]):
                name,port,_=winreg.EnumValue(key,n)
                if "silabser" in name.lower():
                    ports[port.upper()]=True
    except FileNotFoundError:
        pass
    rows=ps(r"""
$rows=@(Get-CimInstance -ClassName Win32_PnPEntity -Filter "PNPClass='Ports' OR PNPClass='Camera' OR PNPClass='Image' OR Name LIKE '%CP210%' OR DeviceID LIKE '%VID_10C4%' " |
Where-Object {$_.Present -and $_.PNPDeviceID -match 'VID_10C4&PID_EA60|VID_05A3&PID_9230' } |
Select-Object PNPDeviceID,Name,Service,Status,ConfigManagerErrorCode)
ConvertTo-Json -InputObject $rows -Compress
""")
    out=[]
    for row in rows:
        id=row['PNPDeviceID'].upper()
        found=re.search(r'\((COM[0-9]+)\)',row.get("Name") or "",re.I)
        port=found[1].upper() if found else None
        ok=id==prev["InstanceId"].upper()
        out.append(dict(vid_pid='10C4:EA60' if 'VID_10C4' in id else '05A3:9230',matches_previous_cp210x=ok,
            service=row['Service'],code=row['ConfigManagerErrorCode'],status=row["Status"],
            com=port,silabser_map=port in ports,verified=bool(ok and port in ports and row['ConfigManagerErrorCode']==0 and
            row["Status"]=="OK" and (row["Service"] or "").lower()=="silabser")))
    doc=dict(**FLAGS,time=datetime.now(timezone.utc).isoformat(),present=out,previous_com=prev["PortName"],
             verified_cp210x_count=sum(d["verified"] for d in out))
    write(path/"pnp.json",doc)
    print("Windows PnP", [(d["vid_pid"],d["com"],d["status"],d["verified"]) for d in out],flush=True)
def directshow():
    code=(ROOT/"camera_enum.ps1").read_text(encoding="utf-8-sig")
    rows=ps(code)
    if len(rows)!=1 or not re.search('vid_05a3&pid_9230(?:[&#]|$)',rows[0]['Path'],re.I):
        raise RuntimeError("CAM-001 is missing or not unique")
    return int(rows[0]["Index"]),hashlib.sha256(rows[0]["Path"].lower().encode()).hexdigest()
def capture(folder):
    sys.path[:0]=[str(ROOT),r'F:\VLA_Resources\Camera\CAM-001\Software\tools']
    import cv2, jpeg_transport
    from capture_core import read_frame,negotiated
    cv2.setNumThreads(2)
    camidx,identity=directshow()
    cap=cv2.VideoCapture(camidx,cv2.CAP_DSHOW)
    try:
        if not cap.isOpened():raise RuntimeError("CAM-001 busy or unavailable")
        for key,val in ((cv2.CAP_PROP_FRAME_WIDTH,1920),(cv2.CAP_PROP_FRAME_HEIGHT,1080),
                        (cv2.CAP_PROP_FPS,30),(cv2.CAP_PROP_FOURCC,cv2.VideoWriter_fourcc(*"MJPG"))):
            cap.set(key,val)
        info=negotiated(cap)
        if (info['width'],info['height'],info['backend'],info['fourcc'])!=(1920,1080,'DSHOW','MJPG') or directshow()!=(camidx,identity):
            raise RuntimeError("CAM-001 identity or format changed")
        print("CAM-001 verified",info,flush=True)
        for i in range(8):read_frame(cap)
        write(folder/'camera.json',dict(**FLAGS,device="CAM-001",vid_pid="05A3:9230",index=camidx,identity_hash=identity,
                driver=info,clock="WINDOWS_MONOTONIC_READ_RETURN",utc=datetime.now(timezone.utc).isoformat()))
        for hz in (10,20):
            print("CAM-001",hz,"Hz for 5 seconds",flush=True)
            out=folder/str(hz)
            out.mkdir()
            reads=[]
            pending=deque()
            with ThreadPoolExecutor(max_workers=2) as pool:
                period=10**9//hz
                start=time.monotonic_ns()
                end=start+5*10**9
                used=set()
                while time.monotonic_ns()<end:
                    before=time.monotonic_ns()
                    frame,t=read_frame(cap)
                    wall=time.time_ns()
                    if frame.shape!=(1080,1920,3):raise RuntimeError("camera shape changed")
                    if t>=end:break
                    slot=(t-start)//period
                    sequence=len(reads)
                    sample=slot not in used
                    reads.append([sequence,before,t,wall,slot,sample])
                    if not sample:continue
                    if len(pending)>=8:pending.popleft().result()
                    used.add(slot)
                    pending.append(pool.submit(jpeg_transport.publish,out/f"{slot:04d}.jpgbox",frame.copy(),
                        stream_id=folder.name,sequence=sequence,monotonic_ns=t,wall_ns=wall,sample_sequence=slot,
                        read_start_ns=before,hz=hz,kind=FLAGS["kind"]))
                for job in pending:job.result()
            write(out/'reads.json',dict(**FLAGS,hz=hz,start_ns=start,end_ns=end,reads=reads,slots=len(used)))
            if not used:raise RuntimeError("no complete frames")
            print("Recorded",len(used),"of",5*hz,flush=True)
    finally:
        cap.release()
def main():
    if os.name!="nt" or ROOT.drive.upper()!="F:" or SITE.name!="static-20261217T123105Z":
        raise SystemExit("Windows F: only")
    if shutil.disk_usage(SITE).free<1024**3:raise SystemExit("F: free space too low")
    folder=Path(tempfile.mkdtemp(dir=SITE/'observations',prefix="win-"))
    print("Read-only Windows inventory + CAM-001. No serial open. No robot connection.",folder,flush=True)
    errors={}
    for part,fn in (("inventory",inventory),("camera",capture)):
        try:fn(folder)
        except Exception as ex:
            errors[part]=type(ex).__name__+" "+str(ex)[:210]
            print(part,errors[part],flush=True)
    write(folder/'finished.json',dict(**FLAGS,ended_utc=datetime.now(timezone.utc).isoformat(),errors=errors))
    sys.path.insert(0,str(ROOT))
    try:
        from assemble import render
        render(folder)
    except Exception as ex:
        errors["readback"]=type(ex).__name__+" "+str(ex)[:210]
        print(errors['readback'],flush=True)
        write(folder/'readback-error.json',errors)
    print("Finished. No unplugging or power change required.",flush=True)
    return int(bool(errors))
if __name__=='__main__':sys.exit(main())
