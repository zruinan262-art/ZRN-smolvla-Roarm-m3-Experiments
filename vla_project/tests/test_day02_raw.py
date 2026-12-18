"""DAY-02.03 协议测试。只用本地 TCP 与合成浮点夹具。"""
from contextlib import contextmanager, redirect_stdout
import io
import socket
import struct
from threading import Thread
import time
from unittest import TestCase

from app.transport import _encode, _receive
from scripts.raw_pi0_probe import FLOATS, KIND, REQUEST_LIMIT, RawServer, client, decode_action


DATA = FLOATS.pack(*([0.25] * 1600))
SESSION = "12" * 16


@contextmanager
def server(sample=lambda seed: (DATA, 0.001, {})):
    with RawServer(0, sample, timeout_s=0.15, lifetime=3) as service:
        thread = Thread(target=service.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield service.server_address
        finally:
            service.shutdown()
            thread.join()


class RawProbeTests(TestCase):
    def test_five_samples_and_metadata(self):
        calls = []
        with server(lambda seed: (calls.append(seed) or DATA, 0.001, {})) as (host, port):
            self.assertEqual(host, "127.0.0.1")
            report = client(port, 5, 1)
        self.assertEqual(calls, list(range(5)))
        self.assertEqual(len(report["samples"]), 5)
        for sample in report["samples"]:
            self.assertEqual((sample["kind"], sample["shape"], sample["payload_bytes"]),
                             (KIND, [1, 50, 32], 6400))

    def test_sequence_session_and_request_size_rejected(self):
        with redirect_stdout(io.StringIO()), server() as address:
            for invalid in (
                {"session": SESSION, "seq": 0, "op": "sample"},
                {"session": "34" * 16, "seq": 1, "op": "sample"},
                {"session": SESSION, "seq": True, "op": "sample"},
                {"session": SESSION, "seq": 1, "op": "sample", "frame": "rejected"},
            ):
                with self.subTest(invalid=invalid), socket.create_connection(address) as peer:
                    peer.sendall(_encode({"session": SESSION, "seq": 0, "op": "ping"}))
                    self.assertEqual(_receive(peer, time.monotonic() + 1)["kind"], "PING")
                    peer.sendall(_encode(invalid))
                    with self.assertRaises(EOFError):
                        _receive(peer, time.monotonic() + 1)
            with socket.create_connection(address) as peer:
                peer.sendall(struct.pack("!I", REQUEST_LIMIT + 1))
                with self.assertRaises(EOFError):
                    _receive(peer, time.monotonic() + 1)

    def test_oversize_invalid_float_and_recovery_after_disconnect(self):
        import base64
        reply = dict(kind=KIND, shape=[1, 50, 32], dtype="float32-le", inference_seconds=0.1)
        for payload in (DATA + b"0", struct.pack("<f", float("nan")) + DATA[4:]):
            with self.assertRaises(ValueError):
                decode_action(dict(reply, data=base64.b64encode(payload)))
        with redirect_stdout(io.StringIO()), server() as address:
            with socket.create_connection(address) as peer:
                peer.sendall(b"\0")
            with socket.create_connection(address) as idle:
                with self.assertRaises(EOFError):
                    _receive(idle, time.monotonic() + 1)
            self.assertEqual(len(client(address[1], 1, 1)["samples"]), 1)

    def test_client_timeout_does_not_return_partial_action(self):
        def slow(seed):
            time.sleep(0.2)
            return DATA, 0.2, {}

        with redirect_stdout(io.StringIO()), server(slow) as (_, port):
            with self.assertRaises(TimeoutError):
                client(port, 1, 0.08)

    def test_failed_sample_expires_server_lifetime(self):
        def failed(seed):
            raise RuntimeError("GPU fixture fault")

        with redirect_stdout(io.StringIO()), RawServer(0, failed, timeout_s=1, lifetime=3) as service:
            thread = Thread(target=service.run)
            thread.start()
            try:
                with self.assertRaises(EOFError):
                    client(service.server_address[1], 1, 1)
                thread.join(timeout=1)
                self.assertFalse(thread.is_alive())
            finally:
                service.deadline = time.monotonic()
                thread.join()
