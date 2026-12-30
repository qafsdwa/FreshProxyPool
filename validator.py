"""Check whether a proxy can reach a target URL."""
from urllib.parse import urlparse

import requests

from config import TIME_OUT, USER_AGENT

HEADER = {"User-Agent": USER_AGENT}


def valid(args, dont_filter=False):
    url = args.get("url")
    timeout = args.get("time_out", TIME_OUT)
    proxy = args.get("ip")
    headers = dict(args.get("diy_header") or HEADER)
    headers["Host"] = urlparse(url).netloc
    proxies = {"http": f"http://{proxy}", "https": f"http://{proxy}"}
    try:
        # Do not chain through HTTP_PROXY/HTTPS_PROXY from the environment.
        with requests.Session() as session:
            session.trust_env = False
            response = session.get(url, headers=headers, proxies=proxies, timeout=timeout)
    except Exception:
        return None, None
    if response.status_code == 200:
        return response.elapsed.total_seconds(), proxy
    return None, None
