"""Minimal DNS-over-HTTPS client with an on-disk response cache.

The project has no runtime dependencies: ``urllib`` from the standard library
is enough to query a DoH resolver. Every response is cached on disk, which
makes a snapshot reproducible and lets the test suite run without a network.
"""

from __future__ import annotations

import hashlib
import json
import os
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_ENDPOINT = "https://cloudflare-dns.com/dns-query"

#: JSON type codes used by the DoH responses we read.
TYPE_CODES = {"TXT": 16, "MX": 15}

USER_AGENT = "internet-observatory/0.1"


@dataclass(frozen=True)
class Answer:
    """One DNS answer, reduced to what the checks need."""

    name: str
    rtype: str
    status: int
    data: tuple[str, ...] = ()
    error: str | None = None

    @property
    def ok(self) -> bool:
        """True only for a NOERROR answer with no transport error."""
        return self.status == 0 and self.error is None

    @property
    def missing(self) -> bool:
        """True for NXDOMAIN."""
        return self.status == 3

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "type": self.rtype,
            "status": self.status,
            "data": list(self.data),
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> Answer:
        return cls(
            name=str(payload["name"]),
            rtype=str(payload["type"]),
            status=int(payload["status"]),
            data=tuple(str(item) for item in payload.get("data", [])),
            error=payload.get("error"),
        )


class DohError(RuntimeError):
    """Raised when a resolver cannot be reached after all retries."""


class DohClient:
    """Query a DoH JSON endpoint and cache every response on disk."""

    def __init__(
        self,
        endpoint: str = DEFAULT_ENDPOINT,
        cache_dir: Path | str | None = None,
        *,
        offline: bool = False,
        timeout: float = 15.0,
        retries: int = 3,
        ca_bundle: Path | str | None = None,
    ) -> None:
        self.endpoint = endpoint
        self.cache_dir = Path(cache_dir) if cache_dir is not None else None
        self.offline = offline
        self.timeout = timeout
        self.retries = retries
        self.context = ssl.create_default_context(cafile=str(ca_bundle)) if ca_bundle else None

    def query(self, name: str, rtype: str) -> Answer:
        """Return the answer for ``name``/``rtype``.

        Transport failures are converted into an ``Answer`` with ``status=-1``
        so one dead lookup cannot abort a whole snapshot.
        """
        name = name.lower().rstrip(".")
        key = self._key(name, rtype)
        cached = self._read_cache(key)
        if cached is not None:
            return cached
        if self.offline:
            return Answer(name, rtype, -1, (), "offline: no cached response")
        try:
            payload = self._fetch(name, rtype)
        except DohError as exc:
            return Answer(name, rtype, -1, (), str(exc))
        answer = self._parse(name, rtype, payload)
        self._write_cache(key, answer)
        return answer

    # -- internals ---------------------------------------------------------
    def _key(self, name: str, rtype: str) -> str:
        raw = f"{self.endpoint}|{rtype}|{name}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]

    def _cache_path(self, key: str) -> Path | None:
        if self.cache_dir is None:
            return None
        return self.cache_dir / f"{key}.json"

    def _read_cache(self, key: str) -> Answer | None:
        path = self._cache_path(key)
        if path is None or not path.exists():
            return None
        try:
            return Answer.from_dict(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError, KeyError):
            return None

    def _write_cache(self, key: str, answer: Answer) -> None:
        path = self._cache_path(key)
        if path is None:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(answer.to_dict(), indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, path)

    def _fetch(self, name: str, rtype: str) -> dict[str, Any]:
        query = urllib.parse.urlencode({"name": name, "type": rtype})
        url = f"{self.endpoint}?{query}"
        request = urllib.request.Request(
            url,
            headers={"accept": "application/dns-json", "user-agent": USER_AGENT},
        )
        delay = 0.5
        last_error: Exception | None = None
        for attempt in range(self.retries):
            try:
                with urllib.request.urlopen(
                    request, timeout=self.timeout, context=self.context
                ) as response:
                    return json.loads(response.read().decode("utf-8"))
            except (urllib.error.URLError, TimeoutError, ValueError) as exc:
                last_error = exc
                if attempt < self.retries - 1:
                    time.sleep(delay)
                    delay *= 2
        raise DohError(str(last_error) if last_error else "unknown transport error")

    @staticmethod
    def _parse(name: str, rtype: str, payload: dict[str, Any]) -> Answer:
        status = int(payload.get("Status", 0))
        wanted = TYPE_CODES.get(rtype)
        records: list[str] = []
        for item in payload.get("Answer", []):
            if wanted is not None and item.get("type") != wanted:
                continue
            data = item.get("data")
            if isinstance(data, str):
                records.append(data)
        return Answer(name=name, rtype=rtype, status=status, data=tuple(records))
