"""带长度限制的 JSON/TCP 回环协议。采用请求应答，并隔离每个会话。"""
import base64
from dataclasses import asdict
import json
import socket
import socketserver
import struct
from queue import Empty, Queue
from threading import Lock, Thread
import time

from .control import Action, ActionChunk
from .observation import Frame, Observation, vector
from .policy import PolicyBase
from .route_c import ObservationContext

VERSION = 1
MAX_MESSAGE = 16 * 1024 * 1024


class TransportError(RuntimeError):
    """协议、网络或服务失败。"""


def _read(sock, size: int, deadline: float) -> bytes:
    data = bytearray()
    while len(data) < size:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("回环读取超时")
        sock.settimeout(remaining)
        part = sock.recv(size - len(data))
        if not part:
            raise EOFError("连接提前关闭")
        data.extend(part)
    return bytes(data)


def _receive(sock, deadline: float, limit: int = MAX_MESSAGE) -> dict:
    size = struct.unpack("!I", _read(sock, 4, deadline))[0]
    if not 0 < size <= limit:
        raise ValueError("消息大小超限")
    return _decode(_read(sock, size, deadline))


def _decode(payload: bytes) -> dict:
    message = json.loads(payload)
    if not isinstance(message, dict) or type(message.get("version")) is not int or message["version"] != VERSION:
        raise ValueError("协议版本错误")
    return message


def _encode(message: dict, limit: int = MAX_MESSAGE) -> bytes:
    payload = json.dumps({"version": VERSION, **message}, allow_nan=False).encode()
    if len(payload) > limit:
        raise ValueError("消息大小超限")
    return struct.pack("!I", len(payload)) + payload


class PolicyService:
    """与传输独立的会话和推理处理。"""
    def __init__(self, factory, width: int, max_age: float = 1.0,
                 max_sessions: int = 16, *, require_real: bool = False) -> None:
        self.factory, self.width, self.max_age = factory, width, max_age
        self.max_sessions, self.require_real = max_sessions, require_real
        self.sessions: dict = {}
        self.lock = Lock()

    def reply(self, request: dict) -> dict:
        try:
            return self.dispatch(request)
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def dispatch(self, request: dict) -> dict:
        session = request["session"]
        if not isinstance(session, str) or not 0 < len(session) <= 128:
            raise ValueError("无效会话")
        op = request["op"]
        if op == "reset":
            with self.lock:
                if session in self.sessions or len(self.sessions) >= self.max_sessions:
                    raise ValueError("会话重复或容量已满")
                policy = self.factory()
                policy.reset(session)
                self.sessions[session] = [policy, -1, Lock()]
            return {"ok": True, "session": session}
        if op == "close":
            with self.lock:
                entry = self.sessions.get(session)
            if entry is not None:
                with entry[2], self.lock:
                    if self.sessions.get(session) is entry:
                        del self.sessions[session]
            return {"ok": True, "session": session}
        if op == "health":
            with self.lock:
                if session not in self.sessions:
                    raise ValueError("会话未注册")
            return {"ok": True, "session": session}
        if op not in ("predict", "predict_chunk"):
            raise ValueError("未知操作")
        metadata = request.get("observation.context")
        context = ObservationContext(**metadata) if metadata is not None else None
        obs = Observation(tuple(request["observation.state"]), {
            key: Frame(frame["height"], frame["width"], base64.b64decode(frame["rgb"], validate=True))
            for key, frame in request["observation.images"].items()}, request["task"],
            request["timestamp"], session, request["seq"], context)
        obs.validate(self.width)
        if self.require_real and (context is None or context.source != "REAL_DATA" or context.unit != "degree"):
            raise ValueError("正式服务要求 REAL_DATA degree 观测")
        with self.lock:
            entry = self.sessions.get(session)
        if entry is None:
            raise ValueError("会话未注册")
        with entry[2]:
            with self.lock:
                if self.sessions.get(session) is not entry:
                    raise ValueError("会话已关闭")
            if obs.seq <= entry[1] or not 0 <= time.time() - obs.timestamp < self.max_age:
                raise ValueError("请求重放或过期")
            entry[1] = obs.seq
            if op == "predict_chunk":
                return {"ok": True, "chunk": asdict(entry[0].predict_chunk(obs))}
            action = entry[0].predict(obs)
        return {"ok": True, "action": asdict(action)}


class PolicyServer(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, factory, width: int, port: int = 0, max_age: float = 1.0,
                 max_sessions: int = 16) -> None:
        self.service = PolicyService(factory, width, max_age, max_sessions)
        super().__init__(("127.0.0.1", port), _Handler)
        self.thread: Thread | None = None

    def start(self) -> "PolicyServer":
        self.thread = Thread(target=self.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *args) -> None:
        if self.thread:
            self.shutdown()
            self.thread.join()
        super().__exit__(*args)


class MemoryLoopback:
    """经过相同 JSON 编解码和服务分派的进程内回环，无套接字。"""
    def __init__(self, service: PolicyService) -> None:
        self.service = service
        self.connected = True

    def close(self) -> None:
        self.connected = False

    def exchange(self, request: dict, timeout: float) -> dict:
        if not self.connected:
            raise EOFError("进程内回环已断开")
        packet = _encode(request)
        result: Queue = Queue(maxsize=1)

        def work() -> None:
            try:
                reply = self.service.reply(_decode(packet[4:]))
                result.put(_decode(_encode(reply)[4:]))
            except Exception as exc:
                result.put(exc)

        Thread(target=work, daemon=True).start()
        try:
            response = result.get(timeout=timeout)
        except Empty as exc:
            raise TimeoutError("进程内回环超时") from exc
        if isinstance(response, Exception):
            raise response
        return response


class _Handler(socketserver.BaseRequestHandler):
    def handle(self) -> None:
        try:
            request = _receive(self.request, time.monotonic() + 2.0)
            response = self.server.service.reply(request)
        except Exception as exc:
            response = {"ok": False, "error": str(exc)}
        try:
            self.request.settimeout(1.0)
            self.request.sendall(_encode(response))
        except (OSError, ValueError):
            pass  # 对端已超时或关闭，无后续发送


class PolicyClient(PolicyBase):
    def __init__(self, port: int, width: int, timeout: float = 0.5,
                 loopback: MemoryLoopback | None = None) -> None:
        if not 0 < timeout <= 60:
            raise ValueError("通信超时必须在 (0, 60] 秒")
        self.port, self.width, self.timeout = port, width, timeout
        self.loopback = loopback
        self.session: str | None = None

    def _exchange(self, **request) -> dict:
        deadline = time.monotonic() + self.timeout
        try:
            if self.loopback is not None:
                response = self.loopback.exchange(request, self.timeout)
            else:
                with socket.create_connection(("127.0.0.1", self.port), timeout=self.timeout) as sock:
                    sock.sendall(_encode(request))
                    response = _receive(sock, deadline)
            if response.get("ok") is not True:
                raise TransportError(str(response.get("error", "无效服务响应")))
            return response
        except (OSError, EOFError, ValueError) as exc:
            raise TransportError(f"回环请求失败：{exc}") from exc

    def reset(self, session: str) -> None:
        self.close()
        if self._exchange(op="reset", session=session).get("session") != session:
            raise TransportError("服务会话不匹配")
        self.session = session

    def close(self) -> None:
        if self.session is not None:
            session, self.session = self.session, None
            self._exchange(op="close", session=session)

    def check_connection(self) -> None:
        if self.session is None or self._exchange(op="health", session=self.session).get("session") != self.session:
            raise TransportError("远端会话不可用")

    def _predict(self, obs: Observation, op: str) -> dict:
        obs.validate(self.width)
        if self.session != obs.session:
            raise TransportError("客户端会话不匹配")
        context = {"observation.context": asdict(obs.context)} if obs.context else {}
        return self._exchange(op=op, session=obs.session, seq=obs.seq,
                                  timestamp=obs.timestamp, task=obs.task,
                                  **{"observation.state": obs.state, "observation.images": {
                                      key: {"height": frame.height, "width": frame.width,
                                            "rgb": base64.b64encode(frame.rgb).decode("ascii")}
                                      for key, frame in obs.images.items()}}, **context)

    def predict(self, obs: Observation) -> Action:
        response = self._predict(obs, "predict")
        try:
            action = Action(**response["action"])
            values = vector(action.values, self.width)
            timestamp, ttl = vector([action.timestamp, action.ttl], 2)
            if ((action.session, action.seq, timestamp) != (obs.session, obs.seq, obs.timestamp)
                    or type(action.seq) is not int or not 0 <= time.time() - timestamp < ttl):
                raise ValueError("响应不匹配或已过期")
            return Action(values, action.source, action.unit, action.semantics,
                          action.session, action.seq, timestamp, ttl)
        except (KeyError, TypeError, ValueError) as exc:
            raise TransportError(f"拒绝响应：{exc}") from exc


    def predict_chunk(self, obs: Observation) -> ActionChunk:
        response = self._predict(obs, "predict_chunk")
        try:
            value = response["chunk"]
            chunk = ActionChunk(value["chunk_id"], value["task"], value["generated_at"],
                                tuple(Action(**item) for item in value["actions"]))
            chunk.validate(obs, self.width, time.time())
            return chunk
        except (KeyError, TypeError, ValueError, RuntimeError) as exc:
            raise TransportError(f"拒绝 chunk：{exc}") from exc
