#!/usr/bin/env python3
"""HTML structure checks and outbound link checks for the static site.

Hard failures (exit 1): broken HTML structure, missing local files, HTTP 404/410,
and other unexpected HTTP errors. HTTP 401/403/429 and network errors are warnings.
The currency form and uscg.mil manual are known to behave that way for scripts.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SKIP_EXTERNAL = "--skip-external" in sys.argv
CATEGORIES = {
    "new-to-auxair",
    "training",
    "forms",
    "operations",
    "events",
    "policy",
    "help",
}
FLAGS = {"needs-update", "generic-wow", "sign-in", "fragile"}
VOID = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "source", "track", "wbr",
}
BANNED = ("@gmail.com", "ptorell", "riggan")
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36 AuxAirSoutheastLinkCheck"
)

errors: list[str] = []
warnings: list[str] = []


def err(message: str) -> None:
    errors.append(message)


def warn(message: str) -> None:
    warnings.append(message)


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.h1 = 0
        self.main = 0
        self.ids: set[str] = set()
        self.images: list[tuple[str, str | None]] = []
        self.sources: list[str] = []
        self.hrefs: list[tuple[str, str]] = []
        self.doc_hrefs: list[tuple[str, str]] = []
        self.embeds: list[tuple[str, str]] = []
        self.buttons_missing_type = 0
        self.inputs: list[tuple[str, str | None, str | None]] = []
        self.labels_for: set[str] = set()
        self.has_viewport = False
        self.title = ""
        self._in_title = False
        self.lang = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {key: value for key, value in attrs}
        if tag not in VOID:
            self.stack.append(tag)
        if "id" in attr and attr["id"]:
            if attr["id"] in self.ids:
                err(f"duplicate id #{attr['id']}")
            self.ids.add(attr["id"])
        if tag == "html":
            self.lang = attr.get("lang") or ""
        elif tag == "h1":
            self.h1 += 1
        elif tag == "main":
            self.main += 1
        elif tag == "img":
            self.images.append((attr.get("src") or "", attr.get("alt"), attr.get("srcset") or ""))
        elif tag in {"a", "link", "script"} and attr.get("href") or (tag == "script" and attr.get("src")):
            href = attr.get("href") or attr.get("src") or ""
            self.hrefs.append((tag, href))
        elif tag == "script" and attr.get("src"):
            self.hrefs.append((tag, attr["src"]))
        if tag == "a":
            if attr.get("href"):
                self.hrefs.append(("a", attr["href"]))
            if attr.get("data-doc") and attr.get("href"):
                self.doc_hrefs.append((attr["data-doc"], attr["href"]))
        if tag == "iframe" and attr.get("data-embed"):
            self.embeds.append((attr["data-embed"], attr.get("src") or ""))
        if tag == "meta" and (attr.get("name") or "").lower() == "viewport":
            self.has_viewport = True
        if tag == "title":
            self._in_title = True
        if tag == "button" and not attr.get("type"):
            self.buttons_missing_type += 1
        if tag == "input":
            self.inputs.append((attr.get("id") or "", attr.get("aria-label"), attr.get("type")))
        if tag == "label" and attr.get("for"):
            self.labels_for.add(attr["for"])

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if tag in VOID:
            return
        if not self.stack:
            err(f"unexpected </{tag}>")
            return
        if self.stack[-1] != tag:
            err(f"mismatched </{tag}>; open tag is <{self.stack[-1]}>")
            return
        self.stack.pop()

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title += data


def html_files() -> list[Path]:
    return sorted(ROOT.rglob("*.html"))


def resolve_local(page: Path, href: str) -> Path | None:
    raw = href.split("#", 1)[0].split("?", 1)[0]
    if raw == "" or raw.startswith(("http://", "https://", "mailto:", "tel:")):
        return None
    target = (page.parent / raw).resolve()
    if raw.endswith("/") or target.is_dir():
        target = target / "index.html"
    return target


def check_banned(path: Path, text: str) -> None:
    lowered = text.lower()
    for word in BANNED:
        if word in lowered:
            err(f"{path.relative_to(ROOT)} contains banned text {word!r}")


def check_html(page: Path, text: str, ids_by_page: dict[Path, set[str]]) -> None:
    if not text.lstrip().lower().startswith("<!doctype html>"):
        err(f"{page.relative_to(ROOT)} is missing the HTML5 doctype")
    parser = PageParser()
    try:
        parser.feed(text)
        parser.close()
    except Exception as exc:  # noqa: BLE001 — report and keep going
        err(f"{page.relative_to(ROOT)} could not be parsed: {exc}")
        return
    rel = page.relative_to(ROOT)
    if parser.stack:
        err(f"{rel} has unclosed tags: {', '.join(parser.stack)}")
    if parser.lang != "en":
        err(f"{rel} html lang is {parser.lang!r}")
    if parser.h1 != 1:
        err(f"{rel} has {parser.h1} h1 elements")
    if parser.main != 1:
        err(f"{rel} has {parser.main} main elements")
    if not parser.has_viewport:
        err(f"{rel} is missing the viewport meta tag")
    if "AuxAir Southeast" not in parser.title:
        err(f"{rel} title {parser.title!r} does not name AuxAir Southeast")
    if parser.buttons_missing_type:
        err(f"{rel} has {parser.buttons_missing_type} button(s) without a type")
    for src, alt, srcset in parser.images:
        if alt is None or not alt.strip():
            err(f"{rel} image {src} is missing alt text")
        if src:
            local = resolve_local(page, src)
            if local is not None and not local.is_file():
                err(f"{rel} image {src} is missing")
        for part in srcset.split(","):
            token = part.strip().split(" ")[0] if part.strip() else ""
            if not token:
                continue
            local = resolve_local(page, token)
            if local is not None and not local.is_file():
                err(f"{rel} image srcset {token} is missing")
    for input_id, aria, _type in parser.inputs:
        if _type == "hidden":
            continue
        if not ((input_id and input_id in parser.labels_for) or aria):
            err(f"{rel} input {input_id or '(no id)'} has no label")
    ids_by_page[page.resolve()] = parser.ids
    for tag, href in parser.hrefs:
        if href.startswith("#"):
            frag = href[1:]
            if frag and frag not in parser.ids:
                err(f"{rel} links to missing #{frag}")
            continue
        local = resolve_local(page, href)
        if local is None:
            continue
        if not local.is_file():
            err(f"{rel} {tag} href/src {href} is missing ({local})")
    page_docs[page] = parser.doc_hrefs
    page_embeds[page] = parser.embeds
    page_hrefs[page] = parser.hrefs


page_docs: dict[Path, list[tuple[str, str]]] = {}
page_embeds: dict[Path, list[tuple[str, str]]] = {}
page_hrefs: dict[Path, list[tuple[str, str]]] = {}


def check_documents() -> dict:
    path = ROOT / "data" / "documents.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        err(f"data/documents.json is not valid JSON: {exc}")
        return {}
    docs = data.get("documents")
    if not isinstance(docs, list) or not docs:
        err("data/documents.json has no documents array")
        return {}
    seen: set[str] = set()
    by_id = {}
    for doc in docs:
        doc_id = doc.get("id") or ""
        if not doc_id or doc_id in seen:
            err(f"document id {doc_id!r} is missing or duplicated")
            continue
        seen.add(doc_id)
        by_id[doc_id] = doc
        if not (doc.get("title") or "").strip():
            err(f"{doc_id} is missing a title")
        cats = doc.get("categories")
        if not isinstance(cats, list) or not cats or any(cat not in CATEGORIES for cat in cats):
            err(f"{doc_id} has invalid categories {cats!r}")
        url = doc.get("url") or ""
        if not url.startswith("https://"):
            err(f"{doc_id} url must be https")
        flags = doc.get("flags") or []
        if any(flag not in FLAGS for flag in flags):
            err(f"{doc_id} has unknown flags {flags}")
        date = doc.get("date") or ""
        if date and not (
            len(date) == 4 or (len(date) == 7 and date[4] == "-") or (len(date) == 10 and date[4] == "-" and date[7] == "-")
        ):
            err(f"{doc_id} date {date!r} is not YYYY, YYYY-MM, or YYYY-MM-DD")
        for key in ("embed", "legacyUrl"):
            value = doc.get(key) or ""
            if value and not value.startswith("https://"):
                err(f"{doc_id} {key} must be https")
    generic = [doc["id"] for doc in docs if "generic-wow" in (doc.get("flags") or [])]
    if len(generic) != 11:
        err(f"expected 11 generic WOW rows, found {len(generic)}: {generic}")
    urls = {doc["url"] for doc in docs}
    air = "https://wow.uscgaux.info/content.php?unit=R-DEPT&category=air-documents"
    if sum(1 for doc in docs if doc["url"] == air) != 11:
        err("the 11 generic rows must share the air-documents category URL")
    return by_id


def collect_external(by_id: dict) -> list[str]:
    urls: set[str] = set()
    for doc in by_id.values():
        for key in ("url", "legacyUrl", "embed"):
            value = doc.get(key) or ""
            if value.startswith("https://"):
                urls.add(value.split("#", 1)[0])
    for page, hrefs in page_hrefs.items():
        for _tag, href in hrefs:
            if href.startswith("https://"):
                urls.add(href.split("#", 1)[0])
    return sorted(urls)


def fetch(url: str) -> tuple[str, str]:
    request = Request(url, headers={"User-Agent": UA}, method="GET")
    try:
        with urlopen(request, timeout=25) as response:
            response.read(512)
            return url, f"{response.status}"
    except HTTPError as exc:
        return url, f"HTTP {exc.code}"
    except URLError as exc:
        return url, f"network {exc.reason}"
    except Exception as exc:  # noqa: BLE001
        return url, f"error {exc}"


def main() -> int:
    ids_by_page: dict[Path, set[str]] = {}
    pages = [path for path in html_files() if "scripts" not in path.parts and "_site" not in path.parts]
    if len(pages) < 12:
        err(f"expected at least 12 HTML pages, found {len(pages)}")
    for page in pages:
        text = page.read_text(encoding="utf-8")
        check_banned(page, text)
        # Parser errors are recorded with a bare message. Prefix the page on the next pass
        # by checking inside check_html.
        before = len(errors)
        check_html(page, text, ids_by_page)
        if len(errors) > before:
            pass
    for path in (ROOT / "data" / "documents.json", ROOT / "js" / "docs.js", ROOT / "js" / "site.js", ROOT / "css" / "site.css"):
        check_banned(path, path.read_text(encoding="utf-8"))

    by_id = check_documents()
    for page, pairs in page_docs.items():
        for doc_id, href in pairs:
            doc = by_id.get(doc_id)
            rel = page.relative_to(ROOT)
            if not doc:
                err(f"{rel} data-doc {doc_id} is not in documents.json")
            elif href != doc["url"]:
                err(f"{rel} data-doc {doc_id} href does not match documents.json")
    for page, pairs in page_embeds.items():
        for doc_id, src in pairs:
            doc = by_id.get(doc_id)
            rel = page.relative_to(ROOT)
            if not doc:
                err(f"{rel} data-embed {doc_id} is not in documents.json")
            elif src != (doc.get("embed") or ""):
                err(f"{rel} iframe for {doc_id} does not match documents.json embed")

    # Fragment links that point at another page.
    for page, hrefs in page_hrefs.items():
        for _tag, href in hrefs:
            if href.startswith(("http://", "https://", "mailto:", "tel:")) or "#" not in href:
                continue
            path_part, frag = href.split("#", 1)
            if not frag:
                continue
            if path_part == "":
                continue
            local = resolve_local(page, path_part)
            if local is None or not local.is_file():
                continue
            if frag not in ids_by_page.get(local.resolve(), set()):
                err(f"{page.relative_to(ROOT)} links to {href} but #{frag} is missing")

    external = collect_external(by_id)
    if SKIP_EXTERNAL:
        warn(f"skipped {len(external)} external links")
    else:
        results: list[tuple[str, str]] = []
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(fetch, url) for url in external]
            for future in as_completed(futures):
                results.append(future.result())
        results.sort()
        hard = []
        soft = []
        for url, status in results:
            code = status.replace("HTTP ", "")
            if status.isdigit() and status.startswith(("2", "3")):
                continue
            if code in {"401", "403", "429"} or status.startswith(("network", "error")):
                soft.append(f"{status}  {url}")
            elif code in {"404", "410"} or (code.isdigit() and code.startswith(("4", "5"))):
                hard.append(f"{status}  {url}")
            elif status.isdigit():
                continue
            else:
                soft.append(f"{status}  {url}")
        for line in soft:
            warn(line)
        for line in hard:
            err(line)
        print(f"External links checked: {len(results)}")
        print(f"Warnings: {len(soft)}")
        print(f"Unexpected HTTP errors: {len(hard)}")
        if soft or hard:
            print("-- link report --")
            for line in soft + hard:
                print(line)

    print(f"HTML pages: {len(pages)}")
    print(f"Structure errors: {len(errors)}")
    if warnings:
        print(f"Warnings: {len(warnings)}")
        for line in warnings:
            if line.startswith("skipped"):
                print(line)
    if errors:
        print("-- failures --")
        for line in errors:
            print(line)
        return 1
    print("HTML checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
