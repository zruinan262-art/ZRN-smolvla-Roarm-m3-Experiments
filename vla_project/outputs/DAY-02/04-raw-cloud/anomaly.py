import json
import socket
import struct
from threading import Thread
import time
import uuid

from app.transport import _encode, _receive
from scripts.raw_pi0_probe import REQUEST_LIMIT, client

ADDR = ("127.0.0.1", 18766)
def send(peer, session, seq, op):
    peer.sendall(_encode(dict(session=session, seq=seq, op=op)))

def start(peer, session):
    send(peer, session, 0, "ping")
    result = _receive(peer, time.monotonic() + 15)
    assert result["session"] == session and result["seq"] == 0
    return result

def rejected(peer):
    try:
        _receive(peer, time.monotonic() + 12)
    except (EOFError, ConnectionResetError):
        return
    raise AssertionError("非法请求获得响应")

previous = uuid.uuid4().hex
with socket.create_connection(ADDR, timeout=10) as peer:
    old = start(peer, previous)
    send(peer, previous, 0, "ping")
    rejected(peer)
print(json.dumps({"cloud": "replayed_seq_rejected"}), flush=True)
with socket.create_connection(ADDR, timeout=10) as peer:
    start(peer, uuid.uuid4().hex)
    send(peer, previous, 1, "sample")
    rejected(peer)
print(json.dumps({"cloud": "old_session_rejected"}), flush=True)
with socket.create_connection(ADDR, timeout=10) as peer:
    peer.sendall(struct.pack("!I", REQUEST_LIMIT + 1))
    rejected(peer)
print(json.dumps({"cloud": "oversize_rejected"}), flush=True)

with socket.socket() as listener:
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    def stale_response():
        peer, _ = listener.accept()
        with peer:
            _receive(peer, time.monotonic() + 2)
            peer.sendall(_encode(old))
    worker = Thread(target=stale_response)
    worker.start()
    try:
        client(listener.getsockname()[1], 1, 2)
    except ValueError as error:
        assert "会话或序号" in str(error)
    else:
        raise AssertionError("客户端接受了旧响应")
    finally:
        worker.join()
print(json.dumps({"client": "live_cloud_ping_replay_rejected_on_local_socket"}), flush=True)

with socket.create_connection(ADDR, timeout=10) as peer:
    session = uuid.uuid4().hex
    start(peer, session)
    send(peer, session, 1, "sample")
    try:
        _receive(peer, time.monotonic() + 0.03)
    except TimeoutError:
        print(json.dumps({"cloud": "client_deadline_after_real_sample_request", "deadline_seconds": 0.03}), flush=True)
    else:
        raise AssertionError("预期的超时未发生")
    # 关闭本地连接使该会话专用的 SSH stdio 转发随之退出。
print(json.dumps({"cloud": "tunneled_session_closed_after_timeout"}), flush=True)
report = client(ADDR[1], 1, 15)
assert report["samples"][0]["all_finite"]
print(json.dumps({"cloud": "new_session_recovered", "result": report}), flush=True)
