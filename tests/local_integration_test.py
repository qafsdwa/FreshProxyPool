#!/usr/bin/env python3
"""Local integration test. Uses a separate database and API port, then removes them."""
import json
import os
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = "freshproxypool_localtest"
TEST_API_PORT = int(os.environ.get("TEST_API_PORT", "22556"))

os.environ["MONGO_DB"] = TEST_DB
os.environ["API_HOST"] = "127.0.0.1"
os.environ["API_PORT"] = str(TEST_API_PORT)
os.environ["SLEEP_TIME"] = "0"
os.environ["LOG_DIR"] = str(ROOT / "logs" / "localtest")

import requests
import pymongo

from config import MONGO_HOST, MONGO_PORT


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/list":
            body = "".join("<tr><td>%s</td><td>%s</td></tr>" % tuple(p.split(":")) for p in (good, bad))
        elif self.path == "/target":
            body = json.dumps({"ok": True, "via": "direct"})
        elif self.path.startswith("http://"):
            parsed = urlsplit(self.path)
            if parsed.hostname != "127.0.0.1" or parsed.port != origin.server_port:
                self.send_error(403)
                return
            response = requests.get(self.path, timeout=5)
            body = json.dumps({"ok": response.status_code == 200, "via": "local-test-proxy"})
        else:
            self.send_error(404)
            return
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


origin = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
proxy = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
good = "127.0.0.1:%d" % proxy.server_port
sock = socket.socket()
sock.bind(("127.0.0.1", 0))
bad = "127.0.0.1:%d" % sock.getsockname()[1]
sock.close()
for server in (origin, proxy):
    threading.Thread(target=server.serve_forever, daemon=True).start()

client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT, serverSelectionTimeoutMS=5000)
client.drop_database(TEST_DB)
api = None
try:
    import proxy_basic_config as pc

    base = "http://127.0.0.1:%d" % origin.server_port
    target = base + "/target"
    pc.target_urls[:] = [target]
    pc.url_parse_dict.clear()
    pc.url_parse_dict["local_test"] = {
        "status": "active",
        "request_method": "get",
        "url": [base + "/list"],
        "parse_type": "re",
        "parse_method": {"_pattern": r"<tr><td>([\d.]*?)</td><td>(.*?)</td>"},
        "parse_func": "system",
    }

    from crawler import crawl
    crawl()
    col = client[TEST_DB]["proxy"]
    docs = list(col.find())
    print("LOCAL TEST candidates:", good, bad)
    print("MongoDB stored:", docs)
    assert len(docs) == 1 and docs[0]["ip"] == good

    env = os.environ.copy()
    api = subprocess.Popen(
        [sys.executable, str(ROOT / "proxy_api.py")],
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base_api = "http://127.0.0.1:%d" % TEST_API_PORT
    for _ in range(50):
        try:
            requests.get(base_api + "/", timeout=1)
            break
        except requests.RequestException:
            time.sleep(0.2)

    responses = {}
    for path in ("/", "/count/", "/get_one/", "/get_all/"):
        response = requests.get(base_api + path, timeout=5)
        print("API", path, response.status_code, response.text)
        responses[path] = response
    assert responses["/"].status_code == 200
    assert responses["/count/"].status_code == 200
    assert responses["/get_one/"].text == good
    assert responses["/get_all/"].json() == [good]

    chosen = responses["/get_one/"].text
    response = requests.get(target, proxies={"http": "http://" + chosen}, timeout=5)
    print("Request through API proxy:", response.status_code, response.text)
    assert response.json()["via"] == "local-test-proxy"

    import delete_not_update_ip as cleanup
    col.update_many({}, {"$set": {"insert_time": "2000-01-01 00:00:00"}})
    col.insert_one({
        "_id": bad + "_" + target,
        "ip": bad,
        "target_url": target,
        "insert_time": "2000-01-01 00:00:00",
        "source": "local_test",
    })
    cleanup.check(time.time)
    after = list(col.find())
    print("After revalidation:", after)
    assert len(after) == 1 and after[0]["ip"] == good
    assert after[0]["insert_time"] != "2000-01-01 00:00:00"

    response = requests.get(base_api + "/delete/", params={"ip": good, "target_url": target}, timeout=5)
    print("API delete:", response.status_code, response.text, "remaining:", col.count_documents({}))
    assert col.count_documents({}) == 0
    print("LOCAL INTEGRATION TEST PASSED")
finally:
    if api:
        api.terminate()
        try:
            api.wait(5)
        except subprocess.TimeoutExpired:
            api.kill()
    client.drop_database(TEST_DB)
    for server in (origin, proxy):
        server.shutdown()
