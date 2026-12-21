import json
import math
from collections.abc import Callable
from pathlib import Path
from time import time


class PixabaySearchCache:
    TTL = 24 * 60 * 60

    def __init__(self, path: Path, clock: Callable[[], float] = time) -> None:
        self._path = path
        self._clock = clock

    def _read(self) -> list[dict]:
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                return []
            now = self._clock()
            entries = [
                entry for entry in data
                if isinstance(entry, dict)
                and set(entry) == {"parameters", "timestamp", "image_url"}
                and isinstance(entry["parameters"], dict)
                and isinstance(entry["timestamp"], (int, float))
                and math.isfinite(entry["timestamp"])
                and 0 <= now - entry["timestamp"] < self.TTL
                and (entry["image_url"] is None or isinstance(entry["image_url"], str))
            ]
            if entries != data:
                self._write(entries)
            return entries
        except (OSError, ValueError, TypeError):
            return []

    def _write(self, entries: list[dict]) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self._path.with_suffix(".tmp")
            temporary.write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
            temporary.replace(self._path)
        except (OSError, ValueError, TypeError):
            pass

    def get(self, parameters: dict[str, str | int]) -> tuple[bool, str | None]:
        for entry in self._read():
            if entry["parameters"] == parameters:
                return True, entry["image_url"]
        return False, None

    def put(self, parameters: dict[str, str | int], image_url: str | None, timestamp: float) -> None:
        entries = [entry for entry in self._read() if entry["parameters"] != parameters]
        entries.append({"parameters": parameters, "timestamp": timestamp, "image_url": image_url})
        self._write(entries)
