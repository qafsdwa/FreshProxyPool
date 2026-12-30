#!/usr/bin/env python3
"""Run a crawl and expired-proxy cleanup every hour."""
import os
import signal
import subprocess
import sys
import time

from config import PROJECT_ROOT

child = None


def terminate(*_):
    if child and child.poll() is None:
        child.terminate()
    sys.exit(0)


signal.signal(signal.SIGTERM, terminate)

first = True
while True:
    if not first or os.environ.get("SCHEDULER_RUN_IMMEDIATELY") == "1":
        for script in ("crawler.py", "delete_not_update_ip.py"):
            child = subprocess.Popen(
                [sys.executable, "-u", str(PROJECT_ROOT / script)],
                cwd=PROJECT_ROOT,
            )
            rc = child.wait()
            print(time.strftime("%Y-%m-%d %H:%M:%S"), script, "exit", rc, flush=True)
    first = False
    time.sleep(int(os.environ.get("SCHEDULER_INTERVAL", "3600")))
