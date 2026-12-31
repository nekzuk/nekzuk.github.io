"""Offline tests. Git commits are confined to a disposable repository."""
import json
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

import indexnow
import sitemap

HERE = Path(__file__).resolve().parent
KEY = "a" * 32
URL = sitemap.ROOT
TODAY = datetime.now(sitemap.JST).date().isoformat()
OLD = "2020-01-01"


def page(body="v1", path=""):
    return (f'<link rel="canonical" href="{URL}{path}"><title>Product</title>'
            f'<header>Language</header><main>{body}</main>')


class GitTest(unittest.TestCase):
    def setUp(self):
        previous = Path.cwd()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        env_patch = patch.dict(os.environ, env, clear=True)
        env_patch.start()
        self.addCleanup(env_patch.stop)
        os.chdir(folder.name)
        self.addCleanup(os.chdir, previous)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Offline Test")
        self.git("config", "core.autocrlf", "true")
        self.location = Path(".github/search")
        self.location.mkdir(parents=True)
        shutil.copy(HERE / "sitemap.py", self.location)
        self.home = Path("index.html")
        self.home.write_text(page())
        self.xml = Path(sitemap.MAP)
        self.xml.write_text(
            f'<urlset xmlns="{sitemap.NS}"><url><loc>{URL}</loc><lastmod>{OLD}</lastmod>'
            '<priority>1.0</priority></url></urlset>')
        self.commit()
        self.install_base = self.git("rev-parse", "HEAD")
        Path(KEY + ".txt").write_text(KEY)
        workflow = Path(indexnow.WORKFLOW)
        workflow.parent.mkdir()
        workflow.write_text("name: offline fixture")
        self.commit()
        self.base = self.git("rev-parse", "HEAD")
        self.hook = Path(".git/hooks/pre-commit")
        shutil.copy(HERE / "pre-commit", self.hook)
        self.hook.chmod(0o755)

    def git(self, *args, ok=True):
        result = subprocess.run(["git", *args], capture_output=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        else:
            self.assertNotEqual(result.returncode, 0)
        return result.stdout.decode().strip()

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "test")

    def dates(self):
        return {url: entry.findtext(sitemap.TAG + "lastmod") for url, entry
                in sitemap.read_map(sitemap.git("show", "HEAD:sitemap.xml"))[1].items()}

    def test_staged_only_and_same_day(self):
        self.home.write_text(page('<a href="download-v2">Trial</a>'))
        self.git("add", "index.html")
        self.home.write_text(page("unstaged"))
        self.git("commit", "-qm", "first")
        self.assertNotIn("unstaged", self.git("show", "HEAD:index.html"))
        self.assertIn("unstaged", self.home.read_text())
        self.assertEqual(self.dates(), {URL: TODAY})
        self.assertIn("<priority>1.0", self.xml.read_text())
        self.assertEqual(self.git("diff", "--name-only"), "index.html")
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")
        self.home.write_text(page('<a href="download-v3">Trial</a>'))
        self.commit()
        self.assertEqual(self.git("diff", "--name-only", "HEAD^", "HEAD"), "index.html")
        with patch.object(indexnow, "wait_for_pages") as wait, patch.object(indexnow, "submit") as post:
            indexnow.run("HEAD^", send=True)
            wait.assert_called_once()
            self.assertEqual(list(post.call_args.args[1]), [URL])

    def test_no_changes_to_unstaged_map(self):
        self.home.write_text(page("v2"))
        self.git("add", "index.html")
        self.xml.write_text(self.xml.read_text().replace("1.0", "0.8"))
        original = self.xml.read_bytes()
        self.git("commit", "-qm", "unsafe", ok=False)
        self.assertEqual(self.xml.read_bytes(), original)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "index.html")

    def test_add_remove_and_redirect(self):
        new = Path("new.html")
        new.write_text(page("New", "new.html"))
        Path("moved.html").write_text(page("Redirect"))
        self.commit()
        self.assertEqual(self.dates(), {URL: OLD, URL + "new.html": TODAY})
        new.unlink()
        self.commit()
        self.assertEqual(self.dates(), {URL: OLD})
        self.assertTrue(sitemap.changes("HEAD^", "HEAD")[URL + "new.html"].deleted)
        self.assertEqual(sitemap.changes(self.base, "HEAD"), {})

    def test_feed_style_language_and_bootstrap(self):
        self.home.write_text(page('<div class="language-switch">EN</div><b>v1</b>')
                             .replace("Language", "JA") + "<style>b {color: red}</style>")
        Path("feed.xml").write_text("RSS")
        self.commit()
        self.assertEqual(self.dates(), {URL: OLD})
        with patch.object(indexnow, "urlopen") as request, patch.object(indexnow, "wait_for_pages") as wait:
            indexnow.run(self.base, send=True)
            wait.assert_not_called()
            self.home.write_text(page("Updated"))
            self.commit()
            indexnow.run(self.install_base, send=True)
            wait.assert_called_once_with(KEY, {})
            indexnow.run(self.base)
            request.assert_not_called()

    def test_missing_hook_reports_stale_date(self):
        self.home.write_text(page("v2"))
        self.git("add", ".")
        self.git("commit", "--no-verify", "-qm", "other machine")
        with self.assertRaisesRegex(SystemExit, "Sitemap check failed"), redirect_stdout(io.StringIO()):
            indexnow.run(self.base)

    def test_release_then_layout_and_sitemap_only_omission(self):
        with patch.dict(os.environ, {"GIT_COMMITTER_DATE": "2022-01-01T12:00:00+09:00"}):
            self.home.write_text(page("release"))
            self.xml.write_text(self.xml.read_text().replace(OLD, "2022-01-01"))
            self.git("add", ".")
            self.git("commit", "--no-verify", "-qm", "release")
        self.home.write_text(page("<b>release</b>"))
        self.commit()
        self.assertEqual(sitemap.content_date("index.html", "2022-01-01").isoformat(), "2022-01-01")
        indexnow.run(self.base)
        self.xml.write_text(self.xml.read_text().replace("</loc>", "orphan.html</loc>"))
        self.commit()
        with self.assertRaisesRegex(SystemExit, "Sitemap check failed"), redirect_stdout(io.StringIO()):
            indexnow.run("HEAD^")

    def test_noindex_and_schema(self):
        self.home.write_text(page() + '<script type="application/ld+json">{"version":2}</script>')
        self.commit()
        self.assertEqual(self.dates(), {URL: TODAY})
        self.assertFalse(sitemap.Page(page().replace("<main>", '<meta name="robots" content="noindex"><main>')
                                     .encode()).indexed(URL))

    def test_commit_by_path_preserves_index(self):
        self.home.write_text(page("v2"))
        self.git("commit", "-qm", "paths", "--", "index.html", ok=False)
        self.assertEqual(self.dates(), {URL: OLD})
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")
        self.assertEqual(self.git("diff", "--name-only"), "index.html")


class ProtocolTest(unittest.TestCase):
    def test_publication_precedes_post(self):
        changes = {URL: sitemap.Change("index.html", True, False)}
        with patch.object(indexnow, "git", side_effect=[b"key", b"v2"]), \
                patch.object(indexnow, "urlopen") as request, patch.object(indexnow.time, "sleep") as sleep:
            response = request.return_value.__enter__.return_value
            response.status = 200
            response.geturl.side_effect = [URL + KEY + ".txt", URL, URL]
            response.read.side_effect = [b"key", b"v1", b"v2"]
            indexnow.wait_for_pages(KEY, changes)
            sleep.assert_called_once()
            for call in request.call_args_list:
                self.assertEqual(call.args[0].get_method(), "GET")
            response.status = 202
            with redirect_stdout(io.StringIO()) as output:
                indexnow.submit(KEY, changes)
            self.assertIn("202", output.getvalue())
            sent = request.call_args.args[0]
            self.assertEqual(sent.full_url, "https://api.indexnow.org/indexnow")
            self.assertEqual(sent.get_method(), "POST")
            self.assertEqual(json.loads(sent.data), {"host": "nekzuk.com", "key": KEY, "urlList": [URL]})

    def test_preview_guard_and_timeout(self):
        with patch.dict(os.environ, {"PUSH_BEFORE": "a" * 40, "GITHUB_ACTIONS": "false"}):
            result = subprocess.run([sys.executable, "-B", str(HERE / "indexnow.py"), "--push"],
                                    capture_output=True)
            self.assertNotEqual(result.returncode, 0)
        with patch.object(indexnow, "git", return_value=b"file"), \
                patch.object(indexnow, "published", return_value=False), \
                patch.object(indexnow.time, "monotonic", side_effect=[0, 4000]), \
                patch.object(indexnow, "urlopen") as request:
            with self.assertRaises(TimeoutError):
                indexnow.wait_for_pages(KEY, {})
            request.assert_not_called()

    def test_deletion_and_http_failure(self):
        with patch.object(indexnow, "urlopen", side_effect=HTTPError(URL, 404, "", {}, None)):
            self.assertTrue(indexnow.published(URL, None))
            self.assertFalse(indexnow.published(URL, b"v1"))
        with patch.object(indexnow, "urlopen", side_effect=HTTPError(indexnow.API, 403, "", {}, None)):
            with self.assertRaises(HTTPError):
                indexnow.submit(KEY, [URL])


if __name__ == "__main__":
    unittest.main()
