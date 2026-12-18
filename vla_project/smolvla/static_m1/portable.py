"""Bundle the two verified M1 camera runs for direct use from Windows. Read-only source data."""
import base64,hashlib,json,os,re
from pathlib import Path
from datetime import datetime,timezone
from static_read import BASE, OUT, read,check,sha
dest=Path('/mnt/f/Robot_Experiments')
def encode(b,mt):
    return 'data:image/'+mt+';base64,'+base64.b64encode(b).decode('ascii')
def write(path,data):
    if path.exists() and path.read_bytes()!=data:
        if path.name!='M1.html' or b'M1_STATIC_STANDALONE_V1' not in path.read_bytes()[:220]:raise FileExistsError(path)
    tmp=path.with_suffix(path.suffix+'.part')
    tmp.write_bytes(data);os.replace(tmp,path)
def pack():
    source=(OUT/'index.html').read_text()
    data=json.loads(re.search(r'<script id="input" type="application/json">(.*?)</script>',source,flags=re.S)[1])
    check(data['proof']['episode']=='win-u098kiam','WRONG_CURRENT_EPISODE')
    data['trials']=[]
    for ix,name in enumerate(['win-u098kiam','win-as30ef9s']):
        parent=OUT/name;acceptance=read(parent/'acceptance.json')
        check(acceptance['kind']=='CAMERA_ONLY' and not acceptance['errors'] and not acceptance['serial_opens'],'SOURCE')
        for stat in reversed(acceptance['tests']):
            hz=stat['requested_hz']
            folder=parent/str(hz)
            check(sha(folder/'frames.jsonl')==stat['hashes']['frames.jsonl'],'INDEX')
            rows=[json.loads(line) for line in (folder/'frames.jsonl').read_text().splitlines()]
            start=read(BASE/'observations'/name/str(hz)/'reads.json')['start_ns']
            frames=[]
            for row in rows:
                slot=row['slot']
                img=(folder/f'{slot:04d}.jpg').read_bytes()
                check(img.startswith(b'\xff\xd8') and img.endswith(b'\xff\xd9'),'BAD_PREVIEW')
                if not data['trials'] and not frames:
                    with (folder/'frames.mjpg').open('rb') as src:
                        src.seek(row['offset']); native=src.read(row['length'])
                    check(hashlib.sha256(native).hexdigest()==row['sha256'],'NATIVE_IMAGE')
                    write(dest/'M1.jpg',native)
                frames.append(dict(slot=slot,ms=round((row['monotonic_ns']-start)/1e6,3),seq=row['sequence'],
                   read_ms=round((row['monotonic_ns']-row['begin_ns'])/1e6,3),
                   utc=datetime.fromtimestamp(row['wall_ns']/1e9,timezone.utc).isoformat(timespec="milliseconds"),
                   img=encode(img,"jpeg"),angle=None,sync_ms=None))
            check(stat['readback']==len(frames),'COUNT')
            data['trials'].append(dict(label=('第一轮' if ix==1 else '第二轮'),episode=name,stat=stat,frames=frames))
    check(sum(len(r['frames']) for r in data['trials'])==296,'FRAMES')
    page=source.replace('<!doctype html>','<!doctype html><!-- M1_STATIC_STANDALONE_V1 -->',1)
    page=page.replace("img-src 'self' file: data:","img-src data:")
    page=page.replace('静态观测 · RoArm M3-S','M1 实拍与验收报告 · RoArm M3-S')
    page=page.replace('<a href="../../../reports/mock-20261217T113539Z/index.html">合成示例 ↗</a>','<a href="#report">查看验收报告 ↓</a>')
    page=page.replace('<body>','<body id="top">',1)
    page=page.replace('单臂示教台','CAM-001 实拍回看').replace('本页不提供控制、卸力或重放功能。','此页只播放保存的相机画面。')
    page=page.replace('stop();trial=test[n];i=0;',"""stop();trial=test[n];i=0;
 write("context",trial.label+"　"+trial.episode+"　·　5 秒　·　2026-12-17");""")
    page=page.replace('btn.textContent=t.stat.requested_hz+" Hz · 5 秒"', 'btn.textContent=t.label+" · "+t.stat.requested_hz+" Hz"')
    page=page.replace('src="../checks/circuit.png"','src="'+encode((BASE/'checks/circuit.png').read_bytes(),'png')+'"')
    page=page.replace('等待 CAM-001 采集','正在载入本地实拍').replace('没有新图像，未载入历史帧','共 296 帧')
    page=page.replace('>CAM-001 · 05A3:9230<','>CAM-001 · 05A3:9230<')
    page=page.replace('CAM-001 · 1920 × 1080 · MJPG','原图 1920 × 1080 · 预览 960 × 540')
    page=page.replace('write("stamp",r.utc.replace("T"," ").replace("Z"," UTC"))','write("stamp",r.utc.replace("T"," ").replace("+00:00"," UTC"))')
    page=page.replace('<nav><a id="audit" href="status.json">本次证据</a><a href="../checks/preflight.json">串口风险核查</a></nav>','<nav><a href="#report">查看验收报告 ↓</a></nav>')
    doc=(OUT/'验收报告.html').read_text().split('<main>',1)[1].split('</main>',1)[0]
    doc=re.sub(r'<p><a href="index.html">.*?</p>','',doc,flags=re.S)
    doc=re.sub(r'<a href="(?!https://)[^"]+">(.+?)</a>',r'\1',doc)
    doc=doc.replace('<h1>','<h2>').replace('</h1>','</h2>')
    page=page.replace('</main>','<article id="report" class="card pad"><a href="#top">↑ 回到实拍画面</a>'+doc+'<a href="#top">↑ 回到实拍画面</a></article></main>')
    css="""#report{margin:12px 0 25px;line-height:1.8;overflow-wrap:anywhere}#report p,#report h2{margin:12px 0}#report .scroll{overflow-x:auto}#report table{width:100%;border-collapse:collapse;white-space:nowrap}#report td,#report th{padding:8px 10px;border-bottom:1px solid var(--line)}#report th{background:#edf6f5}.lead{flex-wrap:wrap}#rates{display:grid;grid-template-columns:repeat(4,auto)}@media(max-width:740px){#rates{grid-template-columns:1fr 1fr;width:100%}.trial{min-width:0}.row.muted{flex-wrap:wrap}}"""
    page=page.replace('</style>',css+'</style>')
    page=page.replace('<main>','<main><noscript><p>当前浏览器关闭了 JavaScript。你可以查看下方的首帧与验收报告。</p><img style="max-width:100%" alt="CAM-001 首帧" src="'+data['trials'][0]['frames'][0]['img']+'"></noscript>')
    segment=re.search(r'<script id="input" type="application/json">(.*?)</script>',page,flags=re.S)
    page=page[:segment.start(1)]+json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')+page[segment.end(1):]
    check('fetch(' not in page and 'navigator.serial' not in page and 'SYNTHETIC_TEST' not in page and '../checks' not in page,'ISOLATION')
    write(dest/'M1.html',page.encode())
    print(dest/'M1.html',len(page),sha(dest/'M1.html'))
if __name__=='__main__':pack()
