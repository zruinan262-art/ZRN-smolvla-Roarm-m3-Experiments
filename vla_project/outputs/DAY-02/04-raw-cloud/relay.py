import select
import socket
from concurrent.futures import ThreadPoolExecutor
import subprocess
import sys
import os

ssh = "/mnt/c/Windows/System32/OpenSSH/ssh.exe"

def handle(client):
    with client, subprocess.Popen(
        [ssh, "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
         "-o", "ConnectTimeout=10", "-W", "127.0.0.1:18765", "vla-gpu"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0
    ) as channel:
        try:
            while True:
                ready, _, _ = select.select([client, channel.stdout], [], [], 15)
                if not ready:
                    break
                for source in ready:
                    if source is client:
                        data = client.recv(65536)
                        if not data:
                            return
                        channel.stdin.write(data)
                    else:
                        data = os.read(channel.stdout.fileno(), 65536)
                        if not data:
                            return
                        client.sendall(data)
        except (BrokenPipeError, ConnectionError):
            pass
        finally:
            if channel.poll() is None:
                channel.terminate()
                try:
                    channel.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    channel.kill()

with socket.socket() as server, ThreadPoolExecutor(max_workers=4) as workers:
    server.bind(("127.0.0.1", 18766))
    server.listen(4)
    print("LOCAL_LISTENER", server.getsockname(), flush=True)
    while True:
        client, _ = server.accept()
        workers.submit(handle, client)
