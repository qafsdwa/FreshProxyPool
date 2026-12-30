# -*- coding: utf-8 -*-
"""Parse public HTTP proxy lists: one ip:port or http://ip:port per line, or GeoNode JSON."""
import ipaddress
import json
import random
import re
import threading

_seen = set()
_lock = threading.Lock()
_pattern = re.compile(r"(?:https?://)?(\d{1,3}(?:\.\d{1,3}){3}):(\d{1,5})(?::.*)?")


def reset_seen():
    with _lock:
        _seen.clear()


def parse_proxy_list(content, fmt="text"):
    if isinstance(content, bytes):
        content = content.decode("utf-8", errors="replace")
    if fmt == "geonode":
        lines = ["%s:%s" % (item.get("ip"), item.get("port")) for item in json.loads(content).get("data", [])]
    else:
        lines = content.splitlines()
    result = []
    seen = set()
    for line in lines:
        match = _pattern.fullmatch(line.strip())
        if not match:
            continue
        try:
            ip = ipaddress.ip_address(match.group(1))
            port = int(match.group(2))
        except ValueError:
            continue
        if not ip.is_global or not 1 <= port <= 65535:
            continue
        proxy = "%s:%s" % (ip, port)
        if proxy not in seen:
            seen.add(proxy)
            result.append(proxy)
    return result


def text_proxy_parser(value, html_content, parse_type, website_name):
    proxies = parse_proxy_list(html_content, value.get("format", "text"))
    limit = value.get("max_proxies", 200)
    if limit and len(proxies) > limit:
        head = limit // 2
        proxies = proxies[:head] + random.sample(proxies[head:], limit - head)
    selected = []
    with _lock:
        for proxy in proxies:
            if proxy not in _seen:
                _seen.add(proxy)
                selected.append(proxy)
    return selected
