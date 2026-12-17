"""Reads pages from one site politely: robots.txt first, then 2 seconds between pages.

Every site reader goes through `PoliteReader`, so the rules in AGENTS.md live in one place:
respect robots.txt, pause between pages, and never work around a block. Anything that goes wrong
becomes a `SourceError` that names the site, so the search can report it and keep old prices.
"""

import re
import time
from collections.abc import Callable
from urllib.parse import urlsplit

import httpx

AGENT = "VendorBot/0.1 (personal price checker)"
ROBOTS_NAME = "vendorbot"
PAUSE_SECONDS = 2.0
TIMEOUT_SECONDS = 40.0
GOOD_STATUS = (200, 206)


class SourceError(Exception):
    """A site could not be read. The message says which site and what went wrong."""

    def __init__(self, site: str, message: str) -> None:
        super().__init__(f"{site}: {message}")
        self.site = site
        self.message = message


class Robots:
    """The robots.txt rules that apply to us: our own group if the file has one, else `*`.

    The longest matching rule wins, and Allow wins a tie, with `*` and `$` understood.
    """

    def __init__(self, text: str) -> None:
        groups: dict[str, list[tuple[bool, str]]] = {}
        names: list[str] = []
        in_names = False
        for line in text.splitlines():
            key, _, value = line.split("#", 1)[0].partition(":")
            key, value = key.strip().lower(), value.strip()
            if key == "user-agent":
                names = [*names, value.lower()] if in_names else [value.lower()]
                in_names = True
                for name in names:
                    groups.setdefault(name, [])
            elif key in ("allow", "disallow"):
                in_names = False
                if value:
                    for name in names:
                        groups.setdefault(name, []).append((key == "allow", value))
        self.rules = groups.get(ROBOTS_NAME, groups.get("*", []))

    def allows(self, path: str) -> bool:
        best = (0, True)
        for allow, rule in self.rules:
            anchored = rule.endswith("$")
            pattern = re.escape(rule.rstrip("$")).replace(r"\*", ".*") + ("$" if anchored else "")
            if re.match(pattern, path) and (len(rule), allow) > best:
                best = (len(rule), allow)
        return best[1]


class PoliteReader:
    """Reads pages of one site. Create one per site and per search."""

    def __init__(
        self,
        site: str,
        base_url: str,
        client: httpx.Client | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.site = site
        self.base_url = base_url.rstrip("/")
        self.host = urlsplit(self.base_url).hostname
        self.client = client or httpx.Client(
            headers={"User-Agent": AGENT, "Accept-Language": "es-NI,es;q=0.9,en;q=0.8"},
            timeout=TIMEOUT_SECONDS,
            follow_redirects=True,
        )
        self.sleep = sleep
        self.clock = clock
        self.last_request: float | None = None
        self.robots: Robots | None = None

    def get(self, path: str) -> str:
        """The text of one page of this site, or a SourceError. `path` starts with `/`."""
        if self.robots is None:
            self.robots = self._read_robots()
        if not self.robots.allows(path):
            raise SourceError(self.site, f"robots.txt does not allow {path}")
        status, text = self._request(path)
        if status not in GOOD_STATUS:
            raise SourceError(self.site, f"{path} answered {status}")
        return text

    def _read_robots(self) -> Robots:
        status, text = self._request("/robots.txt")
        if status in (404, 410):
            return Robots("")  # no file means no rules
        if status != 200:
            raise SourceError(self.site, f"robots.txt answered {status}, so we do not read")
        return Robots(text)

    def _request(self, path: str) -> tuple[int, str]:
        if self.last_request is not None:
            wait = PAUSE_SECONDS - (self.clock() - self.last_request)
            if wait > 0:
                self.sleep(wait)
        try:
            response = self.client.get(self.base_url + path)
        except httpx.HTTPError as error:
            raise SourceError(self.site, f"{path} could not be read: {error!r}") from error
        finally:
            self.last_request = self.clock()
        if response.url.host != self.host:
            raise SourceError(self.site, f"{path} sent us to another site, {response.url.host}")
        return response.status_code, response.text
