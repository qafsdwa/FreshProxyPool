#!/usr/bin/env python3
"""Fetch proxy sources, validate candidates, and store working proxies."""
import time

from custom_get_ip.get_ip_from_text import reset_seen
from engine.downloader import downloader
from engine.log import get_logger
from engine.parser import regex, xpath
from engine.pool import run_tasks
from proxy_basic_config import collection_name, target_urls, url_parse_dict
from storage import save_proxy
from validator import valid

logger = get_logger("crawler")


def parse_system(value, html_content, parse_type, website_name):
    ips = []
    if parse_type == "xpath":
        if value.get("ip_port_together"):
            ips.extend(xpath(html_content, value["parse_method"]["ip_address_and_port"]))
        else:
            addresses = xpath(html_content, value["parse_method"]["ip_address"])
            ports = xpath(html_content, value["parse_method"]["ip_port"])
            for index, address in enumerate(addresses):
                if index < len(ports):
                    ips.append(f"{address}:{ports[index]}")
    elif parse_type == "re":
        matches = regex(html_content, value["parse_method"]["_pattern"])
        for item in matches:
            if isinstance(item, tuple):
                ips.append(":".join(item))
            else:
                ips.append(item)
    return [ip.strip() for ip in ips if isinstance(ip, str) and ip.strip()]


def source_jobs():
    jobs = []
    for name, value in url_parse_dict.items():
        if value.get("status") != "active":
            continue
        parser = value.get("parse_func", "system")
        if parser == "system":
            parser = parse_system
        method = value.get("request_method", "get")
        headers = value.get("header")
        posts = value.get("submit_data") or [None]
        for url in value.get("url", []):
            for post in posts:
                jobs.append({
                    "name": name,
                    "url": url,
                    "method": method,
                    "data": post,
                    "headers": headers,
                    "parser": parser,
                    "value": value,
                })
    return jobs


def fetch_source(job):
    content = downloader.fetch(
        job["url"],
        method=job["method"],
        data=job["data"],
        headers=job["headers"],
    )
    if content is None:
        logger.error("source %s returned no content: %s", job["name"], job["url"])
        return job["name"], []
    try:
        ips = job["parser"](
            value=job["value"],
            html_content=content,
            parse_type=job["value"].get("parse_type"),
            website_name=job["name"],
        ) or []
    except Exception as exc:
        logger.error("parse failed for %s: %s", job["name"], exc)
        ips = []
    logger.info("source %s parsed %s candidates from %s", job["name"], len(ips), job["url"])
    return job["name"], list(ips)


def check_one(item):
    proxy, target, source = item
    elapsed, _ = valid({"url": target, "ip": proxy, "time_out": 5})
    return proxy, target, source, elapsed


def crawl():
    reset_seen()
    stats = {}
    fetched = run_tasks(fetch_source, source_jobs(), workers=8)
    checks = []
    seen_pairs = set()
    for name, ips in fetched:
        entry = stats.setdefault(name, {"fetched": 0, "unique": set(), "checks": 0, "valid": 0})
        entry["fetched"] += len(ips)
        entry["unique"].update(ips)
        for proxy in ips:
            for target in target_urls:
                key = (proxy, target)
                if key in seen_pairs:
                    continue
                seen_pairs.add(key)
                checks.append((proxy, target, name))

    results = run_tasks(check_one, checks)
    saved = 0
    valid_proxies = set()
    for proxy, target, source, elapsed in results:
        stats[source]["checks"] += 1
        if elapsed is None:
            continue
        stats[source]["valid"] += 1
        valid_proxies.add(proxy)
        save_proxy({
            "_id": f"{proxy}_{target}",
            "ip": proxy,
            "source": source,
            "response_time": elapsed,
            "target_url": target,
            "insert_time": time.strftime("%Y-%m-%d %H:%M:%S"),
        }, collection_name)
        saved += 1
        logger.info("[%s] can visit [%s], source [%s]", proxy, target, source)

    summary = {
        name: {
            "fetched": item["fetched"],
            "unique": len(item["unique"]),
            "checks": item["checks"],
            "valid_checks": item["valid"],
        }
        for name, item in stats.items()
    }
    logger.info("crawl finished: %s", summary)
    logger.info("saved records: %s, unique valid proxies: %s", saved, len(valid_proxies))
    return {"sources": summary, "saved": saved, "valid_proxies": len(valid_proxies), "checks": len(checks)}


if __name__ == "__main__":
    crawl()
