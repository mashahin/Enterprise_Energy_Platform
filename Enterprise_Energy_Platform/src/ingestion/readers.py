"""Source readers for CSV, JSON, XML and REST JSON endpoints."""
from __future__ import annotations
import json
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any
import pandas as pd
import requests

def read_csv(path: str | Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype="string")

def read_json(path: str | Path) -> pd.DataFrame:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        payload = payload.get("results", [payload])
    if not isinstance(payload, list):
        raise ValueError("JSON source must contain an array or an object with a 'results' array.")
    return pd.DataFrame(payload)

def read_xml(path: str | Path, record_tag: str) -> pd.DataFrame:
    """Read repeated XML record elements; child elements become columns."""
    tree = ET.parse(path)
    records = tree.getroot().findall(f".//{record_tag}")
    if not records:
        raise ValueError(f"No XML elements named '{record_tag}' were found.")
    return pd.DataFrame([{child.tag: child.text for child in row} for row in records])

def read_rest_json(url: str, token: str | None = None, timeout: int = 30,
                   retries: int = 3, session: requests.Session | None = None) -> pd.DataFrame:
    """Fetch a JSON array or {results: [...]} with bounded retries."""
    client = session or requests.Session()
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    last_error = None
    for attempt in range(retries):
        try:
            response = client.get(url, headers=headers, timeout=timeout)
            response.raise_for_status()
            payload: Any = response.json()
            if isinstance(payload, dict):
                payload = payload.get("results", [payload])
            if not isinstance(payload, list):
                raise ValueError("REST response must be an array or contain a 'results' array.")
            return pd.DataFrame(payload)
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            if attempt < retries - 1:
                time.sleep(min(2 ** attempt, 4))
    raise RuntimeError(f"REST extraction failed after {retries} attempts: {last_error}") from last_error
