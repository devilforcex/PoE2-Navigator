"""Resolve user-selected public PoB share links, never arbitrary URLs."""
from dataclasses import dataclass
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .builds import MAX_INPUT, parse_build

ID = r"[A-Za-z0-9_-]{1,100}"
AGENT = "PoE2-Navigator/0.2 (+https://github.com/devilforcex/PoE2-Navigator)"


@dataclass(frozen=True)
class ShareLink:
    provider: str
    page: str
    endpoint: str


def share_link(value):
    """Map only documented/user-facing PoB share links to fixed HTTPS hosts."""
    if not isinstance(value, str) or len(value) > 2048:
        raise ValueError("Use a complete HTTPS PoB share link.")
    try:
        u = urlsplit(value.strip())
        if (u.scheme != "https" or not u.hostname or u.username or u.password
                or u.port is not None or u.netloc.lower() != u.hostname.lower()):
            raise ValueError
    except ValueError as exc:
        raise ValueError("Use a complete HTTPS PoB share link.") from exc
    host = u.hostname.lower()
    if host.startswith("www."):
        host = host[4:]
    path = u.path.rstrip("/")
    rules = (
        ("pobb.in", rf"/({ID})", "pobb.in", "https://pobb.in/pob/{}"),
        ("pob.codes", rf"/b/({ID})", "pob.codes", "https://api.pob.codes/{}/raw"),
        ("maxroll.gg", rf"/poe2/pob/({ID})", "Maxroll", "https://maxroll.gg/poe2/api/pob/{}"),
        ("poe2db.tw", rf"/pob/({ID})", "PoE2DB", "https://poe2db.tw/pob/{}/raw"),
        ("pastebin.com", rf"/({ID})", "Pastebin", "https://pastebin.com/raw/{}"),
        ("rentry.co", rf"/({ID})", "Rentry", "https://rentry.co/paste/{}/raw"),
    )
    for domain, pattern, provider, target in rules:
        match = re.fullmatch(pattern, path)
        if host == domain and match:
            page = "https://" + host + path
            return ShareLink(provider, page, target.format(match.group(1)))
    if host in {"mobalytics.gg", "poe.ninja", "poe2.ninja"}:
        raise ValueError("This provider does not permit direct third-party build API access. Copy the PoB code from its page instead.")
    if host == "maxroll.gg":
        raise ValueError("For a Maxroll guide, use its Open in PoB/share link, or copy the PoB code. Guide pages are not scraped.")
    raise ValueError("Unsupported link. Use a PoB2 share link or paste the build code.")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_build(link):
    """One explicit, bounded request. Never send cookies or follow redirects."""
    source = share_link(link)
    req = Request(source.endpoint, headers={"User-Agent": AGENT, "Accept": "text/plain, application/json"})
    try:
        with build_opener(NoRedirect()).open(req, timeout=15) as response:
            length = response.headers.get("Content-Length")
            if length and int(length) > MAX_INPUT:
                raise ValueError("The provider response is too large.")
            raw = response.read(MAX_INPUT + 1)
            if len(raw) > MAX_INPUT:
                raise ValueError("The provider response is too large.")
        value = raw.decode("utf-8-sig").strip()
    except HTTPError as exc:
        raise ValueError(f"{source.provider} returned HTTP {exc.code}. Copy the PoB code manually if needed.") from exc
    except (URLError, TimeoutError, OSError, UnicodeError) as exc:
        raise ValueError(f"Could not read the public {source.provider} share link.") from exc
    return parse_build(value), source
