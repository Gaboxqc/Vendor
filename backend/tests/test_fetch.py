import httpx
import pytest

from app.sources.fetch import AGENT, PAUSE_SECONDS, PoliteReader, Robots, SourceError

SITE = "https://shop.example"


class FakeTime:
    """A clock that only moves when the reader sleeps, or when a test says so."""

    def __init__(self) -> None:
        self.now = 100.0
        self.sleeps: list[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


def make_reader(
    robots: tuple[int, str] = (200, ""),
    pages: dict[str, httpx.Response] | None = None,
    time: FakeTime | None = None,
) -> tuple[PoliteReader, list[httpx.Request]]:
    asked: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        asked.append(request)
        path = request.url.raw_path.decode()
        if path == "/robots.txt":
            return httpx.Response(robots[0], text=robots[1])
        return (pages or {}).get(path, httpx.Response(200, text=f"page {path}"))

    time = time or FakeTime()
    client = httpx.Client(transport=httpx.MockTransport(answer), headers={"User-Agent": AGENT})
    reader = PoliteReader("Shop", SITE, client, sleep=time.sleep, clock=time.clock)
    return reader, asked


def test_robots_txt_is_read_once_before_the_first_page() -> None:
    reader, asked = make_reader()
    assert reader.get("/a") == "page /a"
    assert reader.get("/b") == "page /b"
    assert [r.url.path for r in asked] == ["/robots.txt", "/a", "/b"]
    assert asked[1].headers["User-Agent"] == AGENT


def test_every_request_waits_two_seconds_after_the_last_one() -> None:
    time = FakeTime()
    reader, _ = make_reader(time=time)
    reader.get("/a")
    reader.get("/b")
    time.now += 0.5  # half a second spent parsing
    reader.get("/c")
    assert time.sleeps == [PAUSE_SECONDS, PAUSE_SECONDS, PAUSE_SECONDS - 0.5]


def test_no_wait_when_two_seconds_already_passed() -> None:
    time = FakeTime()
    reader, _ = make_reader(time=time)
    reader.get("/a")
    time.sleeps.clear()
    time.now += 5
    reader.get("/b")
    assert time.sleeps == []


def test_a_page_robots_txt_refuses_is_not_requested() -> None:
    reader, asked = make_reader(robots=(200, "User-agent: *\nDisallow: /private/\n"))
    with pytest.raises(SourceError, match=r"Shop: robots.txt does not allow /private/x"):
        reader.get("/private/x")
    assert [r.url.path for r in asked] == ["/robots.txt"]


@pytest.mark.parametrize("status", [403, 500, 503])
def test_robots_txt_that_cannot_be_read_stops_the_site(status: int) -> None:
    reader, asked = make_reader(robots=(status, "blocked"))
    with pytest.raises(SourceError, match=f"robots.txt answered {status}"):
        reader.get("/a")
    assert len(asked) == 1


def test_no_robots_txt_means_no_rules() -> None:
    reader, _ = make_reader(robots=(404, "not found"))
    assert reader.get("/a") == "page /a"


@pytest.mark.parametrize("status", [403, 404, 429, 500])
def test_a_page_that_fails_gives_a_clear_error(status: int) -> None:
    reader, _ = make_reader(pages={"/a": httpx.Response(status, text="Access denied")})
    with pytest.raises(SourceError, match=f"Shop: /a answered {status}"):
        reader.get("/a")


def test_a_network_failure_gives_a_clear_error_and_still_counts_for_the_pause() -> None:
    time = FakeTime()

    def answer(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        raise httpx.ConnectTimeout("timed out", request=request)

    client = httpx.Client(transport=httpx.MockTransport(answer))
    reader = PoliteReader("Shop", SITE, client, sleep=time.sleep, clock=time.clock)
    with pytest.raises(SourceError, match="Shop: /a could not be read"):
        reader.get("/a")
    with pytest.raises(SourceError):
        reader.get("/b")
    assert time.sleeps == [PAUSE_SECONDS, PAUSE_SECONDS]


def test_a_redirect_to_another_site_is_refused() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        if request.url.host == "other.example":
            return httpx.Response(200, text="elsewhere")
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(302, headers={"Location": "https://other.example/a"})

    client = httpx.Client(transport=httpx.MockTransport(answer), follow_redirects=True)
    reader = PoliteReader("Shop", SITE, client, sleep=lambda _: None)
    with pytest.raises(SourceError, match=r"another site, other\.example"):
        reader.get("/a")


ROBOTS = """
User-agent: Googlebot
Disallow: /

User-agent: *
Disallow: /search
Allow: /search/deals
Disallow: /*.pdf$
Disallow: /cart # checkout pages
"""


@pytest.mark.parametrize(
    ("path", "allowed"),
    [
        ("/", True),
        ("/c142/Electronics/?rss=1", True),
        ("/search?q=jbl", False),
        ("/search/deals?q=jbl", True),  # the longer Allow wins
        ("/files/manual.pdf", False),
        ("/files/manual.pdf?x=1", True),  # $ anchors the end
        ("/cart", False),
    ],
)
def test_robots_rules_for_everyone_apply_to_us(path: str, allowed: bool) -> None:
    assert Robots(ROBOTS).allows(path) is allowed


def test_a_group_naming_us_replaces_the_rules_for_everyone() -> None:
    robots = Robots("User-agent: *\nDisallow: /\n\nUser-agent: VendorBot\nDisallow: /private\n")
    assert robots.allows("/deals")
    assert not robots.allows("/private/1")


def test_an_empty_disallow_allows_everything() -> None:
    assert Robots("User-agent: *\nDisallow:\n").allows("/anything")
