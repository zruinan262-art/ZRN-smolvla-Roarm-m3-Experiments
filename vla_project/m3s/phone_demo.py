"""M3S-PHONE-001：手机独占操控，电脑只收 CAM-001 与机械臂原厂推送。"""
import argparse
import asyncio
from collections import deque
from dataclasses import asdict
import hashlib
from ipaddress import IPv4Address
import json
import math
from pathlib import Path
import shutil
import signal
import sys
import tempfile
import time

import aiohttp
import cv2
import numpy as np
from .readonly_state import _parse_state, _parse_network, JOINT_NAMES
from .camera.roi import load_roi
from .camera.fast_track_002.jpeg_transport import read_packet, decode_jpeg
from .camera.fast_track_002.vision import detect
from .camera.fast_track_003.state_sync import ImageEvent, RobotState, synchronize

PROJECT = Path(__file__).resolve().parents[1]
ROOT = Path('/mnt/f/VLA_Resources')
CAM = ROOT/'Camera/CAM-001/Outputs/CAM-FAST-TRACK-003'
OUT = ROOT/'SmolVLA/outputs/M3S-PHONE-001'
TASK = 'Put the red ball into the left basket.'
LIMIT_NS = 50_000_000
LOCK = dict(action_adapter='LOCKED', actuator_commands=0, hardware_approved=False)
CLOCK = 'WSL_HOST_RECEIVE_MONOTONIC'
cv2.setNumThreads(2)


def write_doc(path, data):
    with path.open('x', encoding='utf-8') as file:
        json.dump(data, file, indent=2, ensure_ascii=False, allow_nan=False)


def append(file, data):
    file.write(json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',',':'))+'\n')
    file.flush()


def current_camera():
    # 仅消费已有文件邮箱，不开第二个摄像头，不改变发布参数。
    streams = [p for p in CAM.glob('live.*/latest-frame.jpgbox')
               if not (p.parent/'stop').exists() and abs(time.time()-p.stat().st_mtime)<3]
    if len(streams) != 1:
        raise RuntimeError('no unique active CAM-001 mailbox')
    mailbox, = streams
    setup = json.loads((mailbox.parent/'preview.start.json').read_text())
    driver = setup['driver']
    if ('vid_05a3&pid_9230' not in setup['identity'].lower() or driver['backend']!='DSHOW' or
            [driver[k] for k in ('width','height','fourcc')] != [1920,1080,'MJPG']):
        raise ValueError('camera identity or resolution changed')
    return mailbox, setup['stream_id']


class Vision:
    def __init__(self):
        self.roi = load_roi(CAM/'WORKSPACE-001.4.5/roi.json')
        formal = load_roi(CAM/'roi.json')
        if (self.roi.xywh != (416,4,1088,1055) or formal.xywh != (800,4,1088,1055)
                or self.roi.source_size != formal.source_size or formal.source_size != (1920,1080)):
            raise ValueError('unexpected ROI')
        self.formal = formal
        self.previous = None

    def analyze(self, jpeg):
        # 全帧原始 JPEG 留档，轻量分析使用解码器的半尺寸预览。
        if self.previous is None and decode_jpeg(jpeg).shape != (1080,1920,3):
            raise ValueError('not a native CAM-001 image')
        frame = cv2.imdecode(np.frombuffer(jpeg,np.uint8),cv2.IMREAD_REDUCED_COLOR_2)
        if frame is None or frame.shape != (540,960,3):
            raise ValueError('camera resolution changed')
        x,y,width,height = self.roi.xywh
        crop = frame[y//2:(y+height)//2,x//2:(x+width)//2]
        # 与当前 Vision 一致的红色阈值。仅给候选，不把遮挡或红线认作抓取成功。
        rows = detect(crop, {'red':[162,10,105,255,35,255]}, min_area=35)
        balls = []
        for row in rows:
            a,b,w,h = row['bbox']
            hull = cv2.convexHull(row['contour'])
            circ = 4*math.pi*cv2.contourArea(hull)/max(cv2.arcLength(hull,True)**2,1.)
            if (9<=min(w,h) and max(w,h)<=72 and .68<w/h<1.47
                    and circ>.82 and row['area']>.49*w*h):
                balls.append(dict(center_raw_px=np.round(2*row['center']+[x+.5,y+.5],2).tolist(),
                                  box_raw_xywh=[x+2*a,y+2*b,2*w,2*h],hull_circularity=round(circ,3)))
        gray = cv2.cvtColor(cv2.resize(crop,(272,264),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
        change = None if self.previous is None else float(np.mean(cv2.absdiff(gray,self.previous)>32))
        self.previous = gray
        return dict(red_candidates=balls,changed_fraction=change,brightness_median=float(np.median(gray)))


class Recorder:
    """图像、真实六轴和模型进程相互独立。单次只占用一个只读连接。"""
    def __init__(self, directory, with_arm, budget):
        self.folder = directory
        self.with_arm = with_arm
        self.vision = Vision()
        self.states, self.images = [], []
        self.recent = deque(maxlen=5)
        self.attempts, self.budget, self.completed = 0, budget, []
        self.last_job = None
        self.waiting = None
        self.worker_ready = False
        self.verified_sta = False
        self.last_sample = None
        self.last_camera_ns = None
        self.missed = self.extra = self.bad = 0
        self.worker_problem = None
        self.video = (directory/'frames.mjpg').open('xb')
        self.frames = (directory/'frames.jsonl').open('x')
        self.states_log = (directory/'states.jsonl').open('x')
        self.extra_log = (directory/'web-replies.jsonl').open('x')

    def push_frame(self, jpeg, meta, rx, wall, analysis):
        seq = meta['sample_sequence']
        if (self.last_sample is not None and
                (seq<=self.last_sample or meta['monotonic_ns']<=self.last_camera_ns)):
            raise ValueError('camera time or sample reversed')
        skipped = 0 if self.last_sample is None else seq-self.last_sample-1
        self.last_sample, self.last_camera_ns = seq, meta['monotonic_ns']
        self.missed += skipped
        row = dict(camera=meta,host_rx_ns=rx,host_wall_ns=wall,offset=self.video.tell(),
                   length=len(jpeg),sha256=hashlib.sha256(jpeg).hexdigest(),skipped_before=skipped,**analysis)
        self.video.write(jpeg)
        self.video.flush()
        append(self.frames,row)
        self.recent.append((row,jpeg))
        self.images.append(ImageEvent(seq,rx,CLOCK,'REAL_CAMERA'))

    def push_state(self, frame, rx, wall):
        state = _parse_state(frame,rx)
        entry = asdict(state)
        append(self.states_log,dict(host_wall_ns=wall,**entry))
        self.states.append(state)
        if state.overcurrent or state.overtemperature or state.voltage_alarm:
            raise RuntimeError('DEVICE_ALARM')

    def receive(self, payload, host, rx, wall):
        # 原厂附加回复可能含网络设置等私密数据，只保留数值类型和到达时间。
        try:
            data = json.loads(payload)
            if not isinstance(data,dict) or type(data.get('T')) is not int:
                self.bad += 1
                return
        except (ValueError,TypeError):
            self.bad += 1
            return
        if data['T']==50:
            if _parse_network(data).station_ipv4 != host:
                raise RuntimeError('unexpected STA identity')
            self.verified_sta = True
        elif data['T']==-15:
            self.push_state(data,rx,wall)
        else:
            self.extra += 1
            append(self.extra_log,dict(host_rx_ns=rx,host_wall_ns=wall,response_type=data['T']))

    def candidate(self):
        if not self.recent or self.waiting or self.attempts >= self.budget:
            return
        state = None
        if self.with_arm:
            if not self.verified_sta or not self.states:
                return
            state = self.states[-1]
            if state.overcurrent or state.overtemperature or state.voltage_alarm:
                return
            ms = state.received_monotonic_ns
            if self.last_job is not None and ms-self.last_job<12_000_000_000:
                return
            # 尽可能选用反馈前后的最近实拍，不将一份读数扩展成一秒的真值。
            if self.recent[-1][0]['host_rx_ns'] < ms:
                return
            row,jpeg = min(self.recent,key=lambda item:abs(item[0]['host_rx_ns']-ms))
            if abs(row['host_rx_ns']-ms) > LIMIT_NS:
                return
        else:
            if self.attempts:
                return
            row,jpeg = self.recent[-1]
        return row,jpeg,state

    def submit(self, proc):
        candidate = self.candidate() if self.worker_ready else None
        if not candidate:
            return
        row,jpeg,state = candidate
        rx = row['host_rx_ns']
        job = dict(source='PASSIVE_PAIR' if state else 'LIVE_CAMERA_ONLY',task=TASK,
                   image='raw.jpg',camera=row['camera'],image_resolution=[1920,1080],
                   sha256=row['sha256'],camera_mailbox_read_monotonic_ns=rx,wire_state=None,
                   clock_status='HOST_RECEIVE_PROXIMITY_ONLY_CAPTURE_SYNC_UNVERIFIED',**LOCK)
        if state:
            job.update(joint_names=JOINT_NAMES,wire_state=asdict(state),wire_state_unit='rad',
                       host_read_delta_ns=rx-state.received_monotonic_ns)
        self.attempts += 1
        self.last_job = state.received_monotonic_ns if state else rx
        key = f'{self.attempts:06d}'
        target = self.folder/key
        target.mkdir()
        (target/'raw.jpg').write_bytes(jpeg)
        write_doc(target/'observation.json',job)
        self.waiting = key
        proc.stdin.write((key+'\n').encode())

    def finish(self, reason):
        for stream in (self.video,self.frames,self.states_log,self.extra_log):
            stream.close()
        states = [RobotState(s.received_monotonic_ns,CLOCK,'REAL_ROBOT_STATE',s.positions_rad)
                  for s in self.states] if self.verified_sta else []
        pairs = synchronize(self.images,states,JOINT_NAMES,LIMIT_NS)
        # 每个状态最多选择一张最邻近的有效帧。不插值，不编造按键。
        best = {}
        for p in pairs:
            if p.state:
                key = p.state.timestamp_ns
                if key not in best or abs(p.delta_ns)<abs(best[key].delta_ns):
                    best[key] = p
        matches = [dict(state_ns=k,sample_sequence=v.image.sequence,
                        state_minus_frame_rx_ns=v.delta_ns) for k,v in best.items()]
        write_doc(self.folder/'matches.json',matches)
        states_ms = np.diff([s.received_monotonic_ns for s in self.states])/1e6
        result = dict(reason=reason,frames=len(self.images),camera_sample_gaps=self.missed,
                      states=len(self.states),sta_matched=self.verified_sta,matched_states=len(matches),
                      maximum_state_interval_ms=float(max(states_ms)) if len(states_ms) else None,
                      other_web_replies=self.extra,untyped_messages=self.bad,
                      button_log='NEEDS_PHONE_LOG' if self.with_arm else 'NO_PHONE_SESSION',
                      shadow_jobs=self.completed,model_problem=self.worker_problem,submitted=self.attempts,
                      capture_sync_verified=False,training_approved=False,**LOCK)
        write_doc(self.folder/'summary.json',result)
        return result


async def observe_arm(record, address):
    # 单向应用层接收。不打开原厂控制页，不发 JSON，不自动重连。
    async def reject_redirect(*args):
        raise ConnectionError('unexpected redirect')
    trace = aiohttp.TraceConfig()
    trace.on_request_redirect.append(reject_redirect)
    async with aiohttp.ClientSession(trust_env=False,trace_configs=[trace],
                                     timeout=aiohttp.ClientTimeout(total=6)) as client:
        async with client.ws_connect('http://'+address+'/ws',max_msg_size=16384) as socket:
            first = time.monotonic_ns()
            last_status = first
            while True:
                message = await asyncio.wait_for(socket.receive(),4)
                rx = time.monotonic_ns()
                if message.type == aiohttp.WSMsgType.TEXT:
                    record.receive(message.data,address,rx,time.time_ns())
                    if record.verified_sta and record.states and last_status==first:
                        last_status = rx
                        print('PASSIVE_FEEDBACK_READY',flush=True)
                elif message.type in (aiohttp.WSMsgType.CLOSE, aiohttp.WSMsgType.CLOSED,
                                      aiohttp.WSMsgType.ERROR):
                    raise ConnectionError('original stream closed')
                stamp = record.states[-1].received_monotonic_ns if record.states else first
                if rx-stamp>4_000_000_000 or (not record.verified_sta and rx-first>4_000_000_000):
                    raise TimeoutError('feedback lost')


async def consume_model(record,proc):
    while True:
        line = await proc.stdout.readline()
        if not line:
            return
        words = line.decode(errors='replace').split()
        if words == ['SHADOW_READY']:
            record.worker_ready = True
        elif len(words)==3 and words[0]=='SHADOW_RESULT' and words[1]==record.waiting:
            record.completed.append(dict(job=words[1],stage=words[2]))
            record.waiting = None
            if words[2].startswith('REJECTED'):
                record.worker_problem=words[2]


async def launch_model(record):
    scripts = PROJECT/'smolvla'
    with (record.folder/'shadow.log').open('xb') as log:
        # 采集端的 Python 3.10 系统包不得进入模型的 Python 3.12 环境。
        proc = await asyncio.create_subprocess_exec(
            str(scripts/'env/bin/python'),'-E','-B','-u',str(scripts/'scripts/m3s_shadow.py'),
            str(record.folder), stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=log)
    reader = asyncio.create_task(consume_model(record,proc))
    start = time.monotonic()
    while not record.worker_ready and not reader.done() and time.monotonic()-start < 120:
        await asyncio.sleep(.1)
    if not record.worker_ready:
        record.worker_problem='MODEL_LOAD_FAILED'
    return proc,reader


async def close_model(proc,reader):
    if not proc:
        return
    proc.stdin.close()
    try:
        await asyncio.wait_for(proc.wait(),45)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
    await reader


async def watch_camera(record, proc, seconds, stream, terminate=None):
    mailbox, identity = current_camera()
    _,initial = read_packet(mailbox)
    if initial['stream_id']!=identity:
        raise RuntimeError('camera changed at startup')
    previous = initial['sample_sequence']
    last_file = None
    start = last_change = time.monotonic()
    while time.monotonic()-start < seconds:
        if stream and stream.done():
            stream.result()
            raise ConnectionError('telemetry ended')
        if terminate is not None and terminate.is_set():
            return 'INTERRUPTED_SIGTERM'
        if (record.folder/'STOP').exists():
            return 'OPERATOR_END'
        if time.monotonic()-last_change>2.5:
            raise TimeoutError('camera stalled')
        info = mailbox.stat()
        key = (info.st_ino,info.st_mtime_ns,info.st_size)
        if key==last_file:
            await asyncio.sleep(.008)
            continue
        jpeg,meta = read_packet(mailbox)
        rx,wall = time.monotonic_ns(),time.time_ns()
        last_file = key
        if meta['stream_id']!=identity or abs(wall-meta['wall_ns'])>3_000_000_000:
            raise RuntimeError('camera stale or replaced')
        sample = meta['sample_sequence']
        if sample==previous:
            await asyncio.sleep(.005)
            continue
        if sample<previous:
            raise ValueError('sample reversed')
        previous,last_change = sample,time.monotonic()
        if len(record.images)%100==0 and shutil.disk_usage(record.folder).free < 2**30:
            raise OSError('camera storage low')
        analysis = await asyncio.to_thread(record.vision.analyze,jpeg)
        record.push_frame(jpeg,meta,rx,wall,analysis)
        if len(record.images)==1:
            print('CAMERA_RECORDING',flush=True)
        if stream and stream.done():
            stream.result()
        if proc and proc.returncode is None and not record.worker_problem:
            record.submit(proc)
        elif proc:
            record.worker_problem=record.worker_problem or 'MODEL_EXITED'
    if not record.images:
        raise RuntimeError('no fresh camera frames')
    return 'TIME_LIMIT'


async def observe(args):
    if not (1<=args.seconds<=900 and 0<=args.budget<=3):
        raise ValueError('invalid duration or diagnostic budget')
    host = None
    if args.observe_sta:
        ip = IPv4Address(args.observe_sta)
        if not ip.is_private or ip.is_loopback or ip.is_unspecified or ip.is_link_local or ip.is_reserved:
            raise ValueError('local STA address required')
        host = str(ip)
    current_camera()
    OUT.mkdir(parents=True,exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='phone-' if host else 'camera-check-',dir=OUT))
    print(folder,flush=True)
    record = Recorder(folder,bool(host),args.budget)
    write_doc(folder/'session.json',dict(kind='PHONE_OBSERVATION' if host else 'CAMERA_ONLY',
        camera='CAM-001',resolution=[1920,1080],vision_roi=record.vision.roi.descriptor(),
        policy_roi=record.vision.formal.descriptor(),clock=CLOCK,host_receive_tolerance_ns=LIMIT_NS,
        task=TASK,wire_joint_order=JOINT_NAMES,diagnostic_budget=args.budget,
        start_wall_ns=time.time_ns(),training_approved=False,**LOCK))
    stream = proc = reader = None
    reason = 'INTERRUPTED'
    loop = asyncio.get_running_loop()
    terminate = asyncio.Event()
    registered = False
    try:
        if args.budget:
            proc, reader = await launch_model(record)
            print('MODEL_READY' if record.worker_ready else 'MODEL_OFFLINE',flush=True)
        # 只在采集时接管默认终止信号。通过既有 finally 路径关掉只读连接、
        # 刷新索引并标明中断，绝不由此重连设备或下发任何动作。
        if signal.getsignal(signal.SIGTERM)==signal.SIG_DFL:
            try:
                loop.add_signal_handler(signal.SIGTERM,terminate.set)
                registered = True
            except (NotImplementedError,RuntimeError,ValueError):
                pass  # 非主线程或无 Unix 信号支持时保留原行为。
        if host:
            stream = asyncio.create_task(observe_arm(record,host))
        reason=await watch_camera(record,proc,args.seconds,stream,terminate)
    except Exception as exc:
        reason = 'DEVICE_ALARM' if str(exc)=='DEVICE_ALARM' else 'INTERRUPTED_'+type(exc).__name__
        raise
    finally:
        if registered:
            loop.remove_signal_handler(signal.SIGTERM)
        if stream:
            stream.cancel()
            await asyncio.gather(stream,return_exceptions=True)
        await close_model(proc,reader)
        if proc and (proc.returncode or record.waiting is not None):
            record.worker_problem='MODEL_INTERRUPTED'
        if host and not (record.states and record.verified_sta):
            reason='NO_VERIFIED_STATE'
        summary = record.finish(reason)
        print(json.dumps(summary,ensure_ascii=False),flush=True)
    if (reason in ('NO_VERIFIED_STATE','INTERRUPTED_SIGTERM') or record.worker_problem or
            (args.budget and not record.completed)):
        return 2
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--camera-only',action='store_true',help='只记录 CAM-001，无设备连接')
    modes.add_argument('--observe-sta',metavar='IP',help='经确认的本机地址，只接收原厂推送')
    parser.add_argument('--seconds',type=int,required=True,help='记录时长上限，单位秒')
    parser.add_argument('--budget',type=int,default=1,help='本次模型抽样次数，0 至 3')
    return asyncio.run(observe(parser.parse_args()))


if __name__=='__main__':
    raise SystemExit(main())
