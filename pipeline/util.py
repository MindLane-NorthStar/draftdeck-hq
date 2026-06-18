"""Shared utilities: name/school normalization, numeric coercion, a CFBD key
reader, and a disk-cached HTTP GET. Kept dependency-light (pandas + requests).
"""
from __future__ import annotations
import os, re, json, time, unicodedata
import pandas as pd
import requests

from . import config
from .aliases import SCHOOL_ALIASES


# ---------------------------------------------------------------- normalize ---
def norm_name(s) -> str:
    if not isinstance(s, str):
        return ""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = s.lower()
    s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", s)
    s = re.sub(r"[^a-z ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def norm_school(s) -> str:
    if not isinstance(s, str):
        return ""
    s = re.sub(r"\s*\([^)]*\)", "", s)               # strip "(WV)", "(FL)" etc.
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z& ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return SCHOOL_ALIASES.get(s, s)


def to_num(series) -> pd.Series:
    """CFBD returns stat values as strings ('0', '4', '12.3'); coerce safely."""
    return pd.to_numeric(series, errors="coerce")


# --------------------------------------------------------------- CFBD key -----
def read_cfbd_key() -> str:
    """Prefer the environment; fall back to the gitignored .env in the root."""
    key = os.environ.get("CFBD_API_KEY", "").strip()
    if key:
        return key
    if os.path.exists(config.ENV_FILE):
        for line in open(config.ENV_FILE, encoding="utf-8"):
            line = line.strip()
            if line.startswith("CFBD_API_KEY="):
                return line.split("=", 1)[1].strip()
    return ""


# ---------------------------------------------------- disk-cached HTTP GET -----
def cfbd_get(path: str, params: dict, key: str, *, label: str,
             cache_path: str, retries: int = 4) -> list:
    """GET a CFBD endpoint with on-disk JSON caching.

    Once a (endpoint, year) JSON is cached it is never re-fetched, which makes
    re-runs cheap and keeps the pull point-in-time reproducible. Returns a list
    of records (possibly empty). A cached empty list is a legitimate result
    (e.g. a season CFBD simply has no data for) and is honoured, not re-pulled.
    """
    if os.path.exists(cache_path):
        with open(cache_path, encoding="utf-8") as fh:
            return json.load(fh)

    hdr = {"Authorization": f"Bearer {key}"}
    last_err = None
    for attempt in range(retries):
        try:
            r = requests.get(config.CFBD_BASE + path, params=params,
                             headers=hdr, timeout=90)
            if r.status_code == 200:
                data = r.json()
                with open(cache_path, "w", encoding="utf-8") as fh:
                    json.dump(data, fh)
                return data
            if r.status_code in (429, 500, 502, 503):     # transient -> back off
                time.sleep(2 * (attempt + 1))
                last_err = f"HTTP {r.status_code}"
                continue
            # 4xx other than 429: permanent for this request
            print(f"    [{label}] HTTP {r.status_code}: {r.text[:120]}")
            return []
        except requests.RequestException as e:
            last_err = str(e)
            time.sleep(2 * (attempt + 1))
    print(f"    [{label}] giving up after {retries} tries: {last_err}")
    return []


def download_file(url: str, dest: str) -> None:
    """Download a binary/text file to dest once; skip if already present."""
    if os.path.exists(dest):
        return
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    with open(dest, "wb") as fh:
        fh.write(r.content)
