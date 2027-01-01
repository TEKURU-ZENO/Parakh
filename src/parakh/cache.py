"""Response cache keyed on a hash of the request.

The same prompt, model and parameters always map to the same key, so a run
can be replayed from the cache with no API calls and the numbers stay the same.
Repeat samples of one prompt get their own key; sample 0 keeps the plain key.
"""

from __future__ import annotations

import hashlib
import json
import threading
from pathlib import Path


def request_key(provider: str, model: str, messages: list[dict], params: dict, sample: int = 0) -> str:
    req = {"provider": provider, "model": model, "messages": messages, "params": params}
    if sample:
        req["sample"] = sample
    blob = json.dumps(req, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class ResponseCache:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._data: dict[str, dict] = {}
        if self.path.exists():
            with self.path.open(encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        rec = json.loads(line)
                        self._data[rec["key"]] = rec

    def get(self, key: str) -> dict | None:
        return self._data.get(key)

    def put(self, key: str, record: dict) -> None:
        rec = {"key": key, **record}
        with self._lock:
            self._data[key] = rec
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def __len__(self) -> int:
        return len(self._data)
