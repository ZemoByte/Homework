import sys

import requests

from common import API_URL, PER_PAGE, TIMEOUT


def main():
    date = sys.argv[1] if len(sys.argv) > 1 else "2026-11-03"
    counts = {}
    retry_after_values = []
    items_all = []
    page = 1
    last_payload = None
    while True:
        response = None
        for _ in range(20):
            response = requests.get(
                API_URL,
                params={"date": date, "page": page, "per_page": PER_PAGE},
                timeout=TIMEOUT,
            )
            counts[response.status_code] = counts.get(response.status_code, 0) + 1
            if response.status_code == 429:
                retry_after_values.append(response.headers.get("Retry-After", ""))
                continue
            if response.status_code == 503:
                continue
            response.raise_for_status()
            break
        payload = response.json()
        last_payload = payload
        items = payload["items"]
        items_all.extend(items)
        if len(items) < PER_PAGE:
            break
        page += 1

    extra = 0
    while not (429 in counts and 503 in counts) and extra < 80:
        response = requests.get(
            API_URL,
            params={"date": date, "page": 1, "per_page": 1},
            timeout=TIMEOUT,
        )
        counts[response.status_code] = counts.get(response.status_code, 0) + 1
        if response.status_code == 429:
            retry_after_values.append(response.headers.get("Retry-After", ""))
        extra += 1

    sensors = sorted({item["sensor"] for item in items_all})
    print(f"Date: {date}")
    print(f"City: {last_payload['city']}")
    print(f"Sensors: {len(sensors)} ({', '.join(sensors)})")
    print(f"Readings per day: {len(items_all)}")
    print(f"Pages at per_page={PER_PAGE}: {page}")
    print("Status codes seen: " + ", ".join(
        f"{key}={value}" for key, value in sorted(counts.items())
    ))
    if retry_after_values:
        print("Retry-After seen: " + ", ".join(sorted(set(retry_after_values))))
    print("Sample item:", items_all[0])


if __name__ == "__main__":
    main()
