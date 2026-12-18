import argparse
import json
import math
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

from tensorboard.backend.event_processing.event_accumulator import EventAccumulator
from tensorboard.compat.proto.event_pb2 import Event
from tensorboard.compat.proto.summary_pb2 import Summary
from tensorboard.summary.writer.event_file_writer import EventFileWriter


def run(output):
    logs = output / "SYNTHETIC_TEST"
    if logs.exists():
        raise FileExistsError(logs)
    writer = EventFileWriter(str(logs))
    series = {}
    try:
        for step in range(16):
            series = dict(training_loss=math.exp(-step/5), validation_loss=0.1+math.exp(-step/6),
                          learning_rate=0.001/(1+step), step_time_s=0.04+step*0.001,
                          simulated_vram_mib=512+step*3)
            value = [Summary.Value(tag=key, simple_value=v) for key, v in series.items()]
            writer.add_event(Event(wall_time=time.time(), step=step, summary=Summary(value=value)))
    finally:
        writer.close()
    acc = EventAccumulator(str(logs)).Reload()
    assert all(len(acc.Scalars(name)) == 16 for name in series)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    with (output / "tensorboard-service.log").open("w") as log:
        proc = subprocess.Popen([str(Path(sys.executable).with_name("tensorboard")),
                                 "--host", "127.0.0.1", "--port", str(port),
                                 "--logdir", str(logs), "--load_fast=false"],
                                stdout=log, stderr=subprocess.STDOUT,
                                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        try:
            for _ in range(50):
                if proc.poll() is not None:
                    raise RuntimeError("TensorBoard exited")
                try:
                    with urlopen(url, timeout=2) as response:
                        assert response.status == 200 and b"TensorBoard" in response.read()
                    break
                except OSError:
                    time.sleep(0.2)
            else:
                raise TimeoutError("TensorBoard loopback startup")
            with urlopen(url+"/data/plugin/scalars/tags", timeout=3) as response:
                tags = json.load(response)
            for name in series:
                with urlopen(url+f"/data/plugin/scalars/scalars?run=.&tag={name}", timeout=3) as response:
                    values = json.load(response)
                assert len(values)==16 and values[-1][1]==15
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
    (output/"tensorboard.json").write_text(json.dumps({
        "label":"SYNTHETIC_TEST","url":url,"tags":tags,"steps_per_scalar":16,
        "http_status":200,"service_stopped":proc.poll() is not None}, indent=2))


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    run(parser.parse_args().output)
