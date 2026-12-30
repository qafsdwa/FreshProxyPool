#!/usr/bin/env python3
"""Recheck proxies whose insert time is older than the configured threshold."""
import time
from urllib.parse import urlparse

from config import USER_AGENT
from engine.log import get_logger
from proxy_basic_config import over_time
from storage import get_collection
from validator import valid

logger = get_logger("cleanup")


def parse_insert_time(value):
    return time.mktime(time.strptime(value, "%Y-%m-%d %H:%M:%S"))


def check(when=time.time):
    collection = get_collection()
    deleted = 0
    updated = 0
    for data in collection.find():
        ip = data.get("ip")
        target_url = data.get("target_url")
        try:
            age = int(when() - parse_insert_time(data.get("insert_time")))
        except (TypeError, ValueError):
            age = over_time + 1
        if age <= over_time:
            continue
        headers = {"User-Agent": USER_AGENT, "Host": urlparse(target_url).netloc}
        elapsed, _ = valid({"url": target_url, "diy_header": headers, "time_out": 5, "ip": ip})
        record_id = ip + "_" + target_url
        if elapsed is None:
            collection.delete_one({"_id": record_id})
            deleted += 1
            logger.info("delete ip: [%s], target_url is [%s]", ip, target_url)
        else:
            collection.update_one(
                {"_id": record_id},
                {"$set": {"insert_time": time.strftime("%Y-%m-%d %H:%M:%S")}},
            )
            updated += 1
            logger.info("update ip: [%s], target_url is [%s]", ip, target_url)
    logger.info("cleanup finished: deleted %s, updated %s", deleted, updated)
    return deleted, updated


if __name__ == "__main__":
    check()
