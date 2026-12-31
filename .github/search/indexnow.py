"""Notify only for HTML changes in a main push, after Pages serves those changes."""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from sitemap import MAP, ROOT, Page, changes, git, page_url, read_map, sync

REPO = "nekzuk/nekzuk.github.io"
WORKFLOW = ".github/workflows/indexnow.yml"
API = "https://api.indexnow.org/indexnow"


def read_key():
    files = [p for p in Path(".").glob("*.txt") if re.fullmatch("[0-9a-f]{32}", p.stem)]
    if len(files) != 1 or files[0].read_bytes().strip() != files[0].stem.encode():
        raise ValueError("Expected one matching IndexNow key file at the site root")
    return files[0].stem


def published(url, expected):
    try:
        request = Request(url, headers={"Cache-Control": "no-cache"})
        with urlopen(request, timeout=15) as response:
            return (response.status == 200 and response.geturl() == url
                    and expected is not None and response.read() == expected)
    except HTTPError as error:
        return expected is None and error.code in (404, 410) and error.geturl() == url
    except (URLError, TimeoutError, ConnectionError):
        return False


def wait_for_pages(key, updates):
    # The key can already exist from earlier deployments. Check actual page bytes too.
    pending = {ROOT + key + ".txt": git("show", f"HEAD:{key}.txt")}
    for url, change in updates.items():
        pending[url] = None if change.deleted else git("show", "HEAD:" + change.path)
    deadline = time.monotonic() + 50 * 60
    while pending:
        for url, expected in list(pending.items()):
            if not published(url, expected):
                break
            del pending[url]
        if pending:
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Pages did not serve {len(pending)} expected file(s). Nothing sent.")
            print(f"Waiting for Pages ({len(pending)} remaining)", flush=True)
            time.sleep(30)


def submit(key, urls):
    payload = {"host": "nekzuk.com", "key": key, "urlList": sorted(urls)}
    request = Request(API, data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json; charset=utf-8"})
    with urlopen(request, timeout=30) as response:
        if response.status not in (200, 202):
            raise RuntimeError(f"IndexNow HTTP {response.status}")
        print(f"IndexNow HTTP {response.status} (received):", *payload["urlList"], sep="\n")


def check_inventory(data, updates):
    # Include accidental sitemap-only omissions. sync already checks changed pages.
    entries = set(read_map(data)[1])
    paths = git("ls-tree", "-r", "-z", "--name-only", "HEAD").decode().split("\0")
    pages = set()
    for path in paths:
        if not path.endswith(".html"):
            continue
        url = page_url(path)
        if url not in updates and Page(git("show", "HEAD:" + path)).indexed(url):
            pages.add(url)
    return ([f"missing {url}" for url in sorted(pages - entries)] +
            [f"remove {url}" for url in sorted(entries - pages - updates.keys())])


def run(base, *, send=False):
    key = read_key()
    updates = changes(base, "HEAD")
    data = git("show", "HEAD:" + MAP)
    _, fixes = sync(data, updates, staged=False)
    fixes.extend(check_inventory(data, updates))
    for fix in fixes:
        print(f"::error file=sitemap.xml::Please update sitemap.xml: {fix}")
    initial = not git("ls-tree", "--name-only", base, "--", WORKFLOW)
    if initial:
        print("First deployment: verify key only. No historical submissions.")
    elif not updates:
        print("No indexable page changes.")
    if send and (initial or updates):
        wait_for_pages(key, {} if initial else updates)
        if not initial:
            submit(key, updates)
    elif not send:
        print("Preview only. Changed pages:", *sorted(updates), sep="\n")
    # A missing local hook must not prevent the notification of an actual release.
    if fixes:
        sys.exit("Sitemap check failed. See the dates and URLs above.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--push"]:
        base = os.getenv("PUSH_BEFORE", "")
        if not (os.getenv("GITHUB_ACTIONS") == "true"
                and os.getenv("GITHUB_REPOSITORY") == REPO
                and os.getenv("GITHUB_EVENT_NAME") == "push"
                and os.getenv("GITHUB_REF") == "refs/heads/main"
                and os.getenv("GITHUB_SHA") == git("rev-parse", "HEAD").decode().strip()
                and re.fullmatch("[a-f0-9]{40}", base) and int(base, 16)):
            sys.exit("Expected a main push with a previous commit.")
        run(base, send=True)
    elif len(sys.argv) == 3 and sys.argv[1] == "--preview":
        run(git("rev-parse", "--verify", "--end-of-options", sys.argv[2] + "^{commit}").decode().strip())
    else:
        sys.exit("Usage: python .github/search/indexnow.py --preview <base-commit>")
