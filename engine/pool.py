"""Run tasks concurrently. ThreadPoolExecutor workers wait on a queue."""
from concurrent.futures import ThreadPoolExecutor, as_completed

from config import THREAD_NUM


def run_tasks(func, items, workers=None):
    items = list(items)
    if not items:
        return []
    workers = max(1, min(workers or THREAD_NUM, len(items)))
    results = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(func, item) for item in items]
        for future in as_completed(futures):
            results.append(future.result())
    return results
