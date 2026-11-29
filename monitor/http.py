"""A polite web client: waits between requests and retries when a site is busy."""

import time
from urllib.parse import urlparse

import requests

USER_AGENT = "job-postings-monitor/1.0 (personal daily job alert script)"


class PoliteSession:
    def __init__(self, delay_seconds: float = 1.5, timeout_seconds: float = 30):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
        self.delay = delay_seconds
        self.timeout = timeout_seconds
        self._last_request = {}  # host -> time of the last request

    def _wait_turn(self, url: str) -> None:
        """Waits so the same website never gets two requests too close together."""
        host = urlparse(url).netloc
        elapsed = time.monotonic() - self._last_request.get(host, 0)
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)
        self._last_request[host] = time.monotonic()

    def request(self, method: str, url: str, **kwargs) -> requests.Response:
        kwargs.setdefault("timeout", self.timeout)
        for attempt in range(3):
            self._wait_turn(url)
            response = self.session.request(method, url, **kwargs)
            # 429 = "too many requests", 5xx = temporary server problem: wait and retry
            if response.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                try:
                    pause = int(response.headers.get("Retry-After", ""))
                except ValueError:
                    pause = 0
                time.sleep(min(max(pause, 5 * (attempt + 1)), 60))
                continue
            response.raise_for_status()
            return response
        return response  # not reached, kept for clarity

    def get_json(self, url: str, **kwargs):
        return self.request("GET", url, **kwargs).json()

    def post_json(self, url: str, **kwargs):
        return self.request("POST", url, **kwargs).json()
