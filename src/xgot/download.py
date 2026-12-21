"""StatsBomb açık verisini sabit commit'ten indirir. Kaldığı yerden devam eder.

Kullanım: uv run python -m xgot.download
"""
import gzip
import json
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import orjson

from .config import BASE_URL, COMMIT, RAW

WORKERS = 12


def fetch(path: str, tries: int = 5) -> bytes:
    """Dosyayı indirir ve açılmış JSON baytlarını döndürür."""
    request = urllib.request.Request(BASE_URL + path, headers={"Accept-Encoding": "gzip"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                body = response.read()
                if response.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
            orjson.loads(body)  # yarım kalmış yanıtı burada yakala
            return body
        except urllib.error.HTTPError as error:
            if error.code == 404:
                raise
            last = error
        except (OSError, EOFError, ValueError) as error:
            last = error
        time.sleep(2**attempt)
    raise RuntimeError(f"{path} indirilemedi") from last


def save(path: str, root: Path = RAW) -> Path:
    """Dosya yoksa indirir; yarım dosya kalmaması için önce .part yazar."""
    target = root / f"{path}.gz"
    if not target.exists():
        body = fetch(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        part = target.with_name(target.name + ".part")
        part.write_bytes(gzip.compress(body, compresslevel=6, mtime=0))
        part.replace(target)
    return target


def read(path: str, root: Path = RAW):
    return orjson.loads(gzip.decompress((root / f"{path}.gz").read_bytes()))


def main() -> None:
    manifest_path = RAW / "manifest.json"
    if manifest_path.exists() and json.loads(manifest_path.read_text("utf-8"))["commit"] != COMMIT:
        raise SystemExit("data/raw başka bir commit'e ait. Önce o klasörü taşıyın.")
    RAW.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps({"commit": COMMIT, "complete": False}), "utf-8")

    save("competitions.json")
    competitions = read("competitions.json")
    lists = [f"matches/{c['competition_id']}/{c['season_id']}.json" for c in competitions]
    with ThreadPoolExecutor(WORKERS) as pool:
        list(pool.map(save, lists))
        ids = sorted({m["match_id"] for path in lists for m in read(path)})
        print(f"{len(ids)} maç indirilecek", flush=True)
        size = 0
        for n, target in enumerate(pool.map(save, (f"events/{i}.json" for i in ids)), 1):
            size += target.stat().st_size
            if n % 500 == 0 or n == len(ids):
                print(f"{n}/{len(ids)} maç, {size / 1e9:.2f} GB", flush=True)
    manifest = {"commit": COMMIT, "complete": True, "matches": len(ids), "event_bytes": size}
    manifest_path.write_text(json.dumps(manifest, indent=2), "utf-8")


if __name__ == "__main__":
    main()
