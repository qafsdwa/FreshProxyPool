#!/usr/bin/env python3
"""Start, stop, and inspect MongoDB, the API, and the optional scheduler."""
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

from config import API_HOST, API_PORT, LOG_DIR, MONGO_DATA_DIR, MONGO_HOST, MONGO_PORT, PROJECT_ROOT, RUN_DIR

PY = sys.executable


def find_mongod():
    env_bin = os.environ.get("MONGOD_BIN")
    if env_bin:
        return env_bin
    found = shutil.which("mongod")
    if found:
        return found
    for candidate in (
        PROJECT_ROOT / "mongodb" / "bin" / "mongod",
        PROJECT_ROOT / "mongodb7" / "bin" / "mongod",
    ):
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def pid_path(name):
    return RUN_DIR / f"{name}.pid"


def alive(name):
    path = pid_path(name)
    if not path.exists():
        return None
    try:
        pid = int(path.read_text().strip())
        cmdline = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
        state = Path(f"/proc/{pid}/stat").read_text().split(") ", 1)[1][0]
        if state == "Z":
            return None
        marker = {"mongo": "mongod", "api": "proxy_api.py", "scheduler": "scheduler.py"}[name]
        return pid if marker in cmdline else None
    except (OSError, ValueError, IndexError):
        return None


def port_open(host, port):
    with socket.socket() as sock:
        sock.settimeout(0.3)
        return sock.connect_ex((host, port)) == 0


def wait_port(host, port):
    for _ in range(100):
        if port_open(host, port):
            return True
        time.sleep(0.2)
    return False


def start_process(name, cmd):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    with open(LOG_DIR / f"{name}.log", "ab") as log:
        proc = subprocess.Popen(
            cmd,
            cwd=PROJECT_ROOT,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    pid_path(name).write_text(str(proc.pid))
    return proc.pid


def start(with_scheduler=False):
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    MONGO_DATA_DIR.mkdir(parents=True, exist_ok=True)

    if alive("mongo"):
        print(f"mongo: already running ({alive('mongo')})")
    elif port_open(MONGO_HOST, MONGO_PORT):
        print(f"mongo: {MONGO_HOST}:{MONGO_PORT} is already in use; leaving it as is")
    else:
        mongod = find_mongod()
        if not mongod:
            sys.exit("mongod not found. Set MONGOD_BIN, put mongod on PATH, or place it in ./mongodb/bin/mongod")
        pid = start_process("mongo", [
            mongod,
            "--dbpath", str(MONGO_DATA_DIR),
            "--bind_ip", MONGO_HOST,
            "--port", str(MONGO_PORT),
            "--wiredTigerCacheSizeGB", "0.25",
        ])
        print(f"mongo: started ({pid})")
        if not wait_port(MONGO_HOST, MONGO_PORT):
            sys.exit("mongo: failed to listen; see logs/mongo.log")

    if alive("api"):
        print(f"api: already running ({alive('api')})")
    elif port_open(API_HOST, API_PORT):
        sys.exit(f"api: port {API_PORT} is already in use")
    else:
        pid = start_process("api", [PY, "-u", str(PROJECT_ROOT / "proxy_api.py")])
        print(f"api: started ({pid})")
        if not wait_port(API_HOST, API_PORT):
            sys.exit("api: failed to listen; see logs/api.log")

    if with_scheduler:
        if alive("scheduler"):
            print(f"scheduler: already running ({alive('scheduler')})")
        else:
            pid = start_process("scheduler", [PY, "-u", str(PROJECT_ROOT / "scheduler.py")])
            print(f"scheduler: started ({pid})")


def stop():
    for name in ("scheduler", "api", "mongo"):
        pid = alive(name)
        if pid:
            try:
                os.killpg(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            for _ in range(100):
                if not alive(name):
                    break
                time.sleep(0.1)
            if alive(name):
                try:
                    os.killpg(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            print(f"{name}: stopped")
        else:
            print(f"{name}: not running")
        pid_path(name).unlink(missing_ok=True)


def status():
    for name in ("mongo", "api", "scheduler"):
        pid = alive(name)
        print(f"{name}: " + (f"running ({pid})" if pid else "stopped"))
    print(f"mongodb port {MONGO_HOST}:{MONGO_PORT}: " + ("open" if port_open(MONGO_HOST, MONGO_PORT) else "closed"))
    print(f"api port {API_HOST}:{API_PORT}: " + ("open" if port_open(API_HOST, API_PORT) else "closed"))


def crawl():
    return subprocess.call([PY, "-u", str(PROJECT_ROOT / "crawler.py")], cwd=PROJECT_ROOT)


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "status"
    if action == "start":
        start(False)
    elif action == "start-scheduler":
        start(True)
    elif action == "stop":
        stop()
    elif action == "status":
        status()
    elif action == "crawl":
        sys.exit(crawl())
    else:
        sys.exit("usage: service.py start|start-scheduler|stop|status|crawl")
