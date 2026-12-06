import base64
import json
import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


base_url="https://api.infrai.cc/v1"


class InfraiError(RuntimeError):
    def __init__(self, error: Any, status: int):
        super().__init__(str(error))
        self.error = error
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str, opener=urlopen):
        self.api_key = api_key
        self.opener = opener

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        body = None if payload is None else json.dumps(payload).encode()
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        for attempt in range(4):
            request = Request(base_url + path.removeprefix("/v1"), data=body, headers=headers, method=method)
            try:
                with self.opener(request) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode())
            except HTTPError as exc:
                status = exc.code
                envelope = json.loads(exc.read().decode())
            except URLError as exc:
                raise RuntimeError(f"Infrai transport error: {exc.reason}") from exc
            if not envelope.get("ok"):
                if status == 429 and attempt < 3:
                    delay = float(response.headers.get("Retry-After", 2**attempt)) if "response" in locals() else 2**attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(envelope.get("error", "request rejected"), status)
            return envelope
        raise RuntimeError("request retry budget exhausted")

    def search(self, query: str) -> list[dict[str, Any]]:
        return self.request("POST", "/v1/web/search", {"query": query, "max_results": 8, "include_domains": [], "exclude_domains": []})["data"]["results"]

    def archive(self, bucket: str, key: str, content: str) -> dict[str, Any]:
        encoded = base64.b64encode(content.encode()).decode()
        return self.request("PUT", f"/v1/storage/object/put/{bucket}/{key}", {"data_base64": encoded, "content_type": "application/json", "idempotency_key": key})


@dataclass(frozen=True)
class Citation:
    title: str
    url: str
    note: str


def dedupe_citations(items: list[dict[str, Any]]) -> list[Citation]:
    seen: set[str] = set()
    result: list[Citation] = []
    for item in items:
        url = str(item["url"]).rstrip("/").lower()
        if url in seen:
            continue
        seen.add(url)
        result.append(Citation(str(item.get("title", "Untitled source")), url, str(item.get("snippet", ""))))
    return result


def collect_and_archive(client: InfraiClient, research_note: str, bucket: str = "marketplace-research") -> list[Citation]:
    citations = dedupe_citations(client.search(research_note))
    content = json.dumps([citation.__dict__ for citation in citations], indent=2)
    client.archive(bucket, "citations.json", content)
    return citations


def from_environment() -> InfraiClient:
    key = os.environ.get("INFRAI_API_KEY")
    if not key:
        raise RuntimeError("INFRAI_API_KEY is required")
    return InfraiClient(key)
