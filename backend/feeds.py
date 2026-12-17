"""Public HTTPS feeds and articles, fetched only on an owner's request."""

import hashlib
import http.client
import ipaddress
import json
import socket
import ssl
import time
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit, urljoin, quote
from urllib.robotparser import RobotFileParser
from bs4 import BeautifulSoup
import feedparser


def normalize_url(raw):
    value = raw.strip()
    parts = urlsplit(value)
    host = (parts.hostname or "").encode("idna").decode().lower()
    if (
        parts.scheme != "https"
        or not host
        or parts.username is not None
        or parts.port not in (None, 443)
        or any(c.isspace() or c in "\\%[]:" for c in host)
        or host.endswith(".linkedin.com")
        or host == "linkedin.com"
    ):
        raise ValueError("Enter a public HTTPS source")
    query = urlencode(
        [
            (k, v)
            for k, v in parse_qsl(parts.query, keep_blank_values=True)
            if not k.lower().startswith("utm_") and k.lower() not in {"fbclid", "gclid"}
        ]
    )
    result = urlunsplit(
        ("https", host, quote(parts.path or "/", safe="/%:@-._~!$&'()*+,="), query, "")
    )
    if len(result) > 2048:
        raise ValueError("URL too long")
    return result


def download(url, deadline, redirects=3):
    parts = urlsplit(normalize_url(url))
    host = parts.hostname
    addresses = [
        ipaddress.ip_address(a[4][0])
        for a in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    ]
    if not addresses or any(
        not ip.is_global or ip.is_multicast or ip.is_reserved for ip in addresses
    ):
        raise ValueError("Private destination")
    # Connect to a checked IP. TLS still verifies the publisher's hostname.
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError()
    connection = http.client.HTTPSConnection(host, timeout=min(remaining, 5))
    address = next((ip for ip in addresses if ip.version == 4), addresses[0])
    try:
        with socket.create_connection(
            (str(address), 443), timeout=min(remaining, 5)
        ) as raw:
            connection.sock = ssl.create_default_context().wrap_socket(
                raw, server_hostname=host
            )
        path = urlunsplit(("", "", parts.path, parts.query, ""))
        connection.request(
            "GET",
            path,
            headers={"User-Agent": "ContentPilot/2.0", "Accept-Encoding": "identity"},
        )
        response = connection.getresponse()
        if response.status in {301, 302, 303, 307, 308} and redirects:
            return download(
                urljoin(url, response.getheader("Location")), deadline, redirects - 1
            )
        if response.status != 200:
            return response.status, b"", url, ""
        data = bytearray()
        while len(data) <= 2_000_000:
            if time.monotonic() > deadline:
                raise TimeoutError()
            chunk = response.read1(65536)
            if not chunk:
                return 200, bytes(data), url, response.headers.get_content_type()
            data.extend(chunk)
        raise ValueError("Source exceeds 2 MB")
    finally:
        connection.close()


def clean(value):
    soup = BeautifulSoup(str(value or ""), "html.parser")
    for tag in soup(["style", "script", "nav", "footer", "noscript"]):
        tag.decompose()
    return " ".join(soup.stripped_strings)


def parse_rss(data):
    feed = feedparser.parse(data)
    if not feed.version and not feed.entries:
        raise ValueError("Invalid RSS")
    for entry in feed.entries[:50]:
        stamp = entry.get("published_parsed") or entry.get("updated_parsed")
        yield (
            entry.get("title"),
            entry.get("link"),
            entry.get("summary") or (entry.get("content") or [{}])[0].get("value"),
            datetime(*stamp[:6], tzinfo=timezone.utc) if stamp else None,
        )


def parse_json(data):
    items = json.loads(data)
    if isinstance(items, dict):
        items = items.get("items", items.get("results"))
    if not isinstance(items, list):
        raise ValueError("Expected article list")
    for row in items[:50]:
        if isinstance(row, dict):
            yield (
                row.get("title"),
                row.get("url") or row.get("link"),
                row.get("description") or row.get("content"),
                None,
            )


def fetch(source):
    deadline = time.monotonic() + 12
    url = normalize_url(source["source_url"])
    kind = source["source_type"]
    if kind == "WEB":
        status, body, _, _ = download(urljoin(url, "/robots.txt"), deadline)
        if status == 200:
            rules = RobotFileParser()
            rules.parse(body.decode("utf8", "replace").splitlines())
            if not rules.can_fetch("ContentPilot", url):
                raise ValueError("Disallowed by robots policy")
        elif status != 404:
            raise ValueError("Unable to verify robots policy")
    status, data, base, mime = download(url, deadline, 0 if kind == "WEB" else 3)
    if status != 200:
        raise ValueError("Fetch failed")
    if kind == "WEB" and mime == "text/html":
        soup = BeautifulSoup(data, "html.parser")
        rows = [
            (soup.title or soup.h1, base, soup.article or soup.main or soup.body, None)
        ]
    elif kind == "RSS" and ("xml" in mime or mime == "text/plain"):
        rows = parse_rss(data)
    elif kind == "API" and "json" in mime:
        rows = parse_json(data)
    else:
        raise ValueError("Unexpected source format")
    results = []
    for title, link, excerpt, date in rows:
        if not isinstance(link, str) or not link.strip() or not clean(title):
            continue
        try:
            link = normalize_url(urljoin(base, link))
        except ValueError:
            continue
        evidence = clean(excerpt)[:10000]
        fingerprint = None
        if len(evidence) >= 250:
            fingerprint = hashlib.sha256(evidence.casefold().encode()).hexdigest()
        results.append(
            dict(
                title=clean(title)[:500],
                url=link,
                evidence=evidence,
                date=date,
                fingerprint=fingerprint,
            )
        )
    return sorted(results, key=lambda item: item["url"])
