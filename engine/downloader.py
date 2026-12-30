"""HTTP downloader with retries and headers."""
import time

import requests

from config import RETRY_TIMES, SLEEP_TIME, TIME_OUT, USER_AGENT
from engine.log import get_logger

logger = get_logger("downloader")


class Downloader:
    def __init__(self):
        self.session = requests.Session()
        self.seen = set()

    def fetch(self, url, method="get", data=None, headers=None, timeout=None, retries=None, dedup=True):
        key = url if not data else (url, repr(data))
        if dedup and key in self.seen:
            logger.info("skip already fetched url: %s", url)
            return None
        timeout = TIME_OUT if timeout is None else timeout
        retries = RETRY_TIMES if retries is None else retries
        request_headers = {"User-Agent": USER_AGENT}
        if headers:
            request_headers.update(headers)

        last_error = None
        for attempt in range(1, max(1, retries) + 1):
            try:
                if method.lower() == "post":
                    response = self.session.post(
                        url, headers=request_headers, data=data, timeout=timeout
                    )
                else:
                    response = self.session.get(url, headers=request_headers, timeout=timeout)
                if response.status_code != 200:
                    raise RuntimeError(f"status {response.status_code}")
                if dedup:
                    self.seen.add(key)
                if SLEEP_TIME:
                    time.sleep(SLEEP_TIME)
                return response.content
            except Exception as exc:
                last_error = exc
                logger.warning("request failed (%s/%s) %s: %s", attempt, retries, url, exc)
        logger.error("give up %s: %s", url, last_error)
        return None


downloader = Downloader()
