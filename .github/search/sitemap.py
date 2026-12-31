"""Compare the staged site or a push with its base. Run from the repository root."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote

ROOT = "https://nekzuk.com/"
MAP = "sitemap.xml"
JST = timezone(timedelta(hours=9))
NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
ET.register_namespace("", NS)
TAG = "{" + NS + "}"


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args])


class Page(HTMLParser):
    """Keep searchable content, independent of styles, analytics and site navigation."""

    def __init__(self, data: bytes):
        super().__init__()
        self.canonical = None
        self.excluded = False
        self.section = None
        self.script = None
        self.language_switch = 0
        self.text = []
        self.resources = []
        self.feed(data.decode("utf-8-sig"))
        self.close()

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        # The NAI manuals place the shared language selector inside <main>.
        if tag == "div" and (self.language_switch or "language-switch" in a.get("class", "").split()):
            self.language_switch += 1
        if self.language_switch:
            return
        if tag in ("main", "title"):
            self.section = tag
        elif tag in ("script", "style"):
            self.script = "json" if a.get("type") == "application/ld+json" else "ignore"
        elif tag == "link" and "canonical" in a.get("rel", "").lower().split():
            self.canonical = a.get("href")
        elif tag == "meta":
            name = a.get("name", "").lower()
            content = a.get("content", "")
            if name == "description":
                self.resources.append(("description", content))
            if name == "robots" and {"noindex", "none"} & set(content.lower().replace(",", " ").split()):
                self.excluded = True
            if a.get("http-equiv", "").lower() == "refresh":
                self.excluded = True
        elif self.section == "main":
            for attr in ("href", "src", "srcset", "alt", "poster"):
                if attr in a:
                    self.resources.append((attr, a[attr]))

    def handle_endtag(self, tag):
        if self.language_switch and tag == "div":
            self.language_switch -= 1
        if tag == self.section:
            self.section = None
        elif tag in ("script", "style"):
            self.script = None

    def handle_data(self, data):
        if self.script == "json":
            try:
                self.resources.append(("json", json.loads(data)))
            except ValueError:
                self.resources.append(("raw", data.strip()))
        elif self.section and not self.script and not self.language_switch:
            self.text.extend(data.split())

    def indexed(self, url):
        return not self.excluded and self.canonical == url

    def content(self):
        return self.canonical, self.excluded, self.text, self.resources


def page_url(path):
    return ROOT + ("" if path == "index.html" else quote(path))


@dataclass(frozen=True)
class Change:
    path: str
    listed: bool
    deleted: bool


def changes(base: str, head: str) -> dict[str, Change]:
    # An empty revision means the index, never unstaged files.
    diff = git("diff", "--name-status", "-z", "--no-renames", base,
               head or "--cached", "--", "*.html").decode().split("\0")
    result = {}
    for status, path in zip(diff[::2], diff[1::2]):
        url = page_url(path)
        old = None if status == "A" else Page(git("show", f"{base}:{path}"))
        new = None if status == "D" else Page(git("show", f"{head}:{path}"))
        was_listed = old is not None and old.indexed(url)
        if was_listed and new and not new.excluded and not new.canonical:
            raise ValueError(f"{path}: specify a canonical URL or mark this page noindex")
        listed = new is not None and new.indexed(url)
        if not (was_listed or listed):
            continue
        if listed and was_listed and new.content() == old.content():
            continue
        result[url] = Change(path, listed, new is None)
    return result


def read_map(data: bytes):
    root = ET.fromstring(data, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))
    if root.tag != TAG + "urlset":
        raise ValueError("Invalid sitemap namespace or root")
    entries = {}
    for node in root.findall(TAG + "url"):
        url = node.findtext(TAG + "loc", "")
        if not url.startswith(ROOT) or url in entries:
            raise ValueError(f"Unexpected or duplicate sitemap URL: {url}")
        date.fromisoformat(node.findtext(TAG + "lastmod", ""))
        entries[url] = node
    if not entries:
        raise ValueError("Empty sitemap")
    return root, entries


def content_date(path, recorded):
    # One push may contain a release and, days later, a layout-only commit.
    history = git("log", "--format=%H %ct", "--no-renames", "HEAD", "--", path).splitlines()
    if not history:
        raise ValueError(f"No commit history for {path}")
    latest = None
    for line in history:
        rev, stamp = line.decode().split()
        when = datetime.fromtimestamp(int(stamp), JST).date()
        if latest is None and when.isoformat() == recorded:
            return when
        if latest is not None and not git("ls-tree", "--name-only", rev, "--", path):
            break  # re-added after deletion
        content = Page(git("show", f"{rev}:{path}")).content()
        if latest is not None and latest != content:
            break
        latest, changed = content, when
        if changed.isoformat() == recorded:
            break
    return changed


def sync(data: bytes, updates: dict[str, Change], *, staged: bool) -> tuple[bytes, list[str]]:
    root, entries = read_map(data)
    today = datetime.now(JST).date()
    fixes = []
    for url, change in updates.items():
        node = entries.get(url)
        if not change.listed:
            if node is not None:
                root.remove(node)
                fixes.append(f"remove {url}")
            continue
        if node is None:
            node = ET.SubElement(root, TAG + "url")
            ET.SubElement(node, TAG + "loc").text = url
            ET.SubElement(node, TAG + "lastmod")
        lastmod = node.find(TAG + "lastmod")
        when = today if staged else content_date(change.path, lastmod.text)
        if lastmod.text == when.isoformat():
            continue
        lastmod.text = when.isoformat()
        fixes.append(f"{when} {url}")
    if not fixes:
        return data, fixes
    ET.indent(root, space="  ")
    xml = '<?xml version="1.0" encoding="UTF-8"?>' + "\n" + ET.tostring(root, encoding="unicode") + "\n"
    return xml.encode(), fixes


def stage():
    original = git("show", ":" + MAP)
    updated, fixes = sync(original, changes("HEAD", ""), staged=True)
    if not fixes:
        return
    path = Path(MAP)
    if Path(os.environ.get("GIT_INDEX_FILE", "")).name.startswith("next-index-"):
        sys.exit("sitemap.xml の更新が必要です。対象ファイルを git add し、パス指定なしでコミットしてください。")
    if path.is_symlink() or git("diff", "--name-only", "--", MAP):
        sys.exit("sitemap.xml に未ステージの変更があります。内容を確認し、先にステージしてください。")
    working = path.read_bytes()
    if working.replace(b"\r\n", b"\n") != original:
        sys.exit("sitemap.xml differs from the index. Please check the file before committing.")
    if b"\r\n" in working:
        updated = updated.replace(b"\n", b"\r\n")
    try:
        path.write_bytes(updated)
        git("add", "--", MAP)
    except Exception:
        path.write_bytes(working)
        raise
    print("sitemap.xml:", *fixes, sep="\n  ")


if __name__ == "__main__":
    if sys.argv[1:] != ["--stage"]:
        sys.exit("Usage: python .github/search/sitemap.py --stage")
    stage()
