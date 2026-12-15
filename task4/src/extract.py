import random
import sys
import time

import requests

from common import (
    API_URL,
    BASE_DELAY,
    BRONZE,
    get_logger,
    MAX_ATTEMPTS,
    MAX_DELAY,
    PER_PAGE,
    TIMEOUT,
)

log = get_logger("extract")
stats = {
    "requests": 0,
    "statuses": {},
    "retries": 0,
    "max_wait": 0.0,
    "exceptions": 0,
}


def backoff_wait(attempt):
    delay = min(MAX_DELAY, BASE_DELAY * (2 ** (attempt - 1)))
    return round(delay + random.uniform(0, delay * 0.5), 3)


def sleep_and_log(attempt, date, page, status, wait, retry_after=None):
    if attempt >= MAX_ATTEMPTS:
        log.error(
            "extract_failed date=%s page=%s attempt=%s status=%s",
            date, page, attempt, status,
        )
        raise RuntimeError(f"page {page} failed after {attempt} attempts, status {status}")
    stats["retries"] += 1
    stats["max_wait"] = max(stats["max_wait"], wait)
    if retry_after is not None:
        log.warning(
            "extract_retry date=%s page=%s attempt=%s status=%s retry_after=%s wait=%.3f",
            date, page, attempt, status, retry_after, wait,
        )
    else:
        log.warning(
            "extract_retry date=%s page=%s attempt=%s status=%s wait=%.3f",
            date, page, attempt, status, wait,
        )
    time.sleep(wait)


def request_page(date, page):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        stats["requests"] += 1
        try:
            response = requests.get(
                API_URL,
                params={"date": date, "page": page, "per_page": PER_PAGE},
                timeout=TIMEOUT,
            )
        except requests.RequestException as error:
            stats["exceptions"] += 1
            wait = backoff_wait(attempt)
            log.warning(
                "extract_retry date=%s page=%s attempt=%s error=%s wait=%.3f",
                date, page, attempt, type(error).__name__, wait,
            )
            if attempt >= MAX_ATTEMPTS:
                raise RuntimeError(f"page {page} request failed after {attempt} attempts") from error
            stats["retries"] += 1
            stats["max_wait"] = max(stats["max_wait"], wait)
            time.sleep(wait)
            continue

        status = response.status_code
        stats["statuses"][status] = stats["statuses"].get(status, 0) + 1
        if status == 200:
            log.info("extract_request date=%s page=%s attempt=%s status=200", date, page, attempt)
            return response
        if status == 429:
            retry_after = response.headers.get("Retry-After", "2")
            try:
                wait = float(retry_after)
            except ValueError:
                wait = 2.0
            sleep_and_log(attempt, date, page, status, wait, retry_after=retry_after)
            continue
        if status >= 500:
            wait = backoff_wait(attempt)
            sleep_and_log(attempt, date, page, status, wait)
            continue
        log.error("extract_client_error date=%s page=%s status=%s", date, page, status)
        raise RuntimeError(f"page {page} returned status {status}")
    raise RuntimeError(f"page {page} failed")


def iter_pages(date, folder):
    page = 1
    while True:
        response = request_page(date, page)
        payload = response.json()
        items = payload.get("items", [])
        (folder / f"page_{page}.json").write_bytes(response.content)
        yield page, payload, items
        if len(items) < PER_PAGE:
            break
        page += 1


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python task4/src/extract.py <YYYY-MM-DD>")
    date = sys.argv[1]
    folder = BRONZE / date
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("page_*.json"):
        old.unlink()

    log.info("extract_start date=%s", date)
    pages = 0
    rows = 0
    for page, payload, items in iter_pages(date, folder):
        pages = page
        rows += len(items)

    statuses = stats["statuses"]
    status_200 = statuses.get(200, 0)
    status_429 = statuses.get(429, 0)
    status_503 = statuses.get(503, 0)
    status_other = sum(v for k, v in statuses.items() if k not in (200, 429, 503))
    log.info(
        "extract_summary date=%s pages=%s rows=%s requests=%s status_200=%s "
        "status_429=%s status_503=%s status_other=%s retries=%s max_wait=%.3f",
        date, pages, rows, stats["requests"], status_200, status_429, status_503,
        status_other, stats["retries"], stats["max_wait"],
    )
    print(
        f"Extract {date}: pages={pages} rows={rows} requests={stats['requests']} "
        f"429={status_429} 503={status_503} retries={stats['retries']} "
        f"max_wait={stats['max_wait']:.3f}s"
    )


if __name__ == "__main__":
    main()
