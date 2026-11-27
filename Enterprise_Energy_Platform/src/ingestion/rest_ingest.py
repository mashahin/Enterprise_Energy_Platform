import json
import os
from datetime import datetime, timezone
from pathlib import Path
import requests

def fetch_json_records(url, token=None, timeout=30):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    response = requests.get(url, headers=headers, timeout=timeout)
    response.raise_for_status()
    payload = response.json()
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict) and isinstance(payload.get("results"), list):
        return payload["results"]
    raise ValueError("Expected a JSON array or an object containing a 'results' array.")

def main():
    url = os.getenv("SOURCE_API_URL")
    if not url:
        raise SystemExit("Set SOURCE_API_URL to an approved JSON API endpoint.")
    token = os.getenv("SOURCE_API_TOKEN")
    records = fetch_json_records(url, token)
    out_dir = Path(__file__).resolve().parents[2] / "data" / "raw" / "api"
    out_dir.mkdir(parents=True, exist_ok=True)
    filename = f"api_extract_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json"
    (out_dir / filename).write_text(json.dumps(records, indent=2), encoding="utf-8")
    print(f"Retrieved {len(records)} records into {out_dir / filename}")

if __name__ == "__main__":
    main()
