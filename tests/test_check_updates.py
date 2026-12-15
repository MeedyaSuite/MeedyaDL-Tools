"""Offline tests for scripts/check_updates.py. Run: python3 -m unittest discover tests"""
import json
import os
import re
import sys
import tempfile
import unittest
import urllib.request

HERE = os.path.dirname(__file__)
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import check_updates as cu  # noqa: E402

SOURCES = {"tools": {
    "aria2c": {"kind": "github_release", "repo": "aria2/aria2", "changelog": "https://example/aria2"},
    "gamdl": {"kind": "pypi", "package": "gamdl", "changelog": "https://example/gamdl"},
    "dovi_tool": {"kind": "github_release", "repo": "quietvoid/dovi_tool", "changelog": "https://example/dovi"},
    "mkvtoolnix": {"kind": "mkvtoolnix_html", "changelog": "https://example/mkv"},
}}

REPLIES = {
    "https://api.github.com/repos/aria2/aria2/releases/latest": json.dumps({"tag_name": "release-1.38.0"}),
    "https://pypi.org/pypi/gamdl/json": json.dumps({"info": {"version": "4.1.3"}}),
    "https://api.github.com/repos/quietvoid/dovi_tool/releases/latest": json.dumps({"tag_name": "2.4.0"}),
    "https://mkvtoolnix.download/sources/": '<a href="mkvtoolnix-104.0.tar.xz">x</a><a href="mkvtoolnix-95.0.tar.xz">y</a>',
}
VERSIONS = {"aria2c": "release-1.37.0", "gamdl": "4.1.3", "dovi_tool": "2.3.4", "mkvtoolnix": "104.0"}


def fake_fetch(replies):
    def fetch(url):
        if url not in replies:
            raise OSError("no network in tests: " + url)
        return replies[url]
    return fetch


class FindUpdates(unittest.TestCase):
    def run_check(self, replies=REPLIES, versions=None):
        return cu.find_updates(SOURCES, dict(VERSIONS) if versions is None else versions, fake_fetch(replies))

    def test_reports_only_changed_tools(self):
        updates, problems = self.run_check()
        self.assertEqual([u["tool"] for u in updates], ["aria2c", "dovi_tool"])
        self.assertEqual(problems, [])

    def test_failed_fetch_is_a_problem_not_an_update(self):
        replies = dict(REPLIES)
        del replies["https://api.github.com/repos/quietvoid/dovi_tool/releases/latest"]
        updates, problems = self.run_check(replies)
        self.assertNotIn("dovi_tool", [u["tool"] for u in updates])
        self.assertEqual(len(problems), 1)

    def test_empty_upstream_answer_never_overwrites(self):
        replies = dict(REPLIES)
        replies["https://api.github.com/repos/quietvoid/dovi_tool/releases/latest"] = json.dumps({})
        updates, problems = self.run_check(replies)
        self.assertNotIn("dovi_tool", [u["tool"] for u in updates])
        self.assertEqual(len(problems), 1)

    def test_older_upstream_is_not_a_downgrade(self):
        v = dict(VERSIONS, dovi_tool="2.9.0")
        updates, _ = self.run_check(versions=v)
        self.assertNotIn("dovi_tool", [u["tool"] for u in updates])

    def test_mkvtoolnix_numeric_sort(self):
        self.assertEqual(cu.latest_version(SOURCES["tools"]["mkvtoolnix"], fake_fetch(REPLIES)), "104.0")


class Tags(unittest.TestCase):
    SPEC = {"kind": "github_tags", "repo": "FFmpeg/FFmpeg", "tag_regex": r"^n[0-9]+\.[0-9]+(\.[0-9]+)?$"}

    def pages(self, page2):
        page1 = [{"name": "n1.%d" % i} for i in range(100)]  # none is n10
        base = "https://api.github.com/repos/FFmpeg/FFmpeg/tags?per_page=100&page="
        return {base + "1": json.dumps(page1), base + "2": json.dumps(page2)}

    def test_tag_on_second_page_is_found(self):
        r = self.pages([{"name": "n10.0"}, {"name": "n9.9"}, {"name": "snapshot"}])
        self.assertEqual(cu.latest_version(self.SPEC, fake_fetch(r)), "n10.0")

    def test_full_last_page_asks_for_the_next_one(self):
        base = "https://api.github.com/repos/FFmpeg/FFmpeg/tags?per_page=100&page="
        full = json.dumps([{"name": "n1.%d" % i} for i in range(100)])
        r = {base + "1": full, base + "2": json.dumps([{"name": "n12.0"}])}
        self.assertEqual(cu.latest_version(self.SPEC, fake_fetch(r)), "n12.0")


class VersionOrder(unittest.TestCase):
    def test_release_candidate_ranks_below_final(self):
        self.assertLess(cu.version_key("v1.0.0-rc1"), cu.version_key("v1.0.0"))
        self.assertLess(cu.version_key("v1.0.0-beta"), cu.version_key("v1.0.0"))
        self.assertLess(cu.version_key("v1.0.0-rc1"), cu.version_key("v1.0.0-rc2"))
        self.assertGreater(cu.version_key("v1.0.1-rc1"), cu.version_key("v1.0.0"))

    def test_trailing_zero_is_equal(self):
        self.assertEqual(cu.version_key("104.0"), cu.version_key("104"))

    def test_numbers_not_text(self):
        self.assertGreater(cu.version_key("release-3.0.10"), cu.version_key("release-3.0.5"))

    def test_final_is_not_called_a_downgrade_of_its_rc(self):
        self.assertFalse(cu.is_older("v1.0.0", "v1.0.0-rc1"))
        self.assertTrue(cu.is_older("v1.0.0-rc1", "v1.0.0"))


class Safety(unittest.TestCase):
    def test_hostile_tag_cannot_break_table_or_mention(self):
        evil = "v1 | @owner [x](http://e) #12\nnewline `x`"
        body = cu.render_body([{"tool": "t", "old": "1", "new": evil, "changelog": "https://example/t"}], [])
        row = [ln for ln in body.splitlines() if ln.startswith("| `t`")][0]
        self.assertEqual(row.count("|"), 5)  # 4 cells, no extra column
        self.assertNotIn("@", row)
        self.assertNotIn("#", row)
        self.assertNotIn("](", row)

    def test_redirect_drops_authorization(self):
        h = cu._DropAuthOnRedirect()
        req = urllib.request.Request("https://api.github.com/x", headers={"Authorization": "Bearer secret"})
        new = h.redirect_request(req, None, 302, "Found", {}, "https://objects.example.net/y")
        self.assertIsNotNone(new)
        self.assertNotIn("authorization", [k.lower() for k in new.headers])
        self.assertNotIn("authorization", [k.lower() for k in new.unredirected_hdrs])

    def test_fetcher_sends_token_only_to_github_api(self):
        # the token is added only when the URL starts with the GitHub API address
        src = open(os.path.join(ROOT, "scripts", "check_updates.py")).read()
        self.assertIn('url.startswith("https://api.github.com/")', src)


class Writing(unittest.TestCase):
    def setup_dir(self, d, versions=None):
        for name, data in (("upstream-sources.json", SOURCES), ("versions.json", versions or dict(VERSIONS, keep="x"))):
            with open(os.path.join(d, name), "w") as f:
                json.dump(data, f)

    def test_main_writes_versions_and_body_and_keeps_other_keys(self):
        with tempfile.TemporaryDirectory() as d:
            self.setup_dir(d)
            rc = cu.main(["--root", d, "--write"], fetch=fake_fetch(REPLIES))
            self.assertEqual(rc, 0)
            v = json.load(open(os.path.join(d, "versions.json")))
            self.assertEqual(v["aria2c"], "release-1.38.0")
            self.assertEqual(v["keep"], "x")
            body = open(os.path.join(d, "update-pr-body.md")).read()
            for link in ("https://example/aria2", "https://example/dovi"):
                self.assertIn(link, body)
            self.assertIn("yt-dlp", body)
            self.assertFalse(os.path.exists(os.path.join(d, "upstream-versions.json")))

    def test_exit_code_is_nonzero_and_body_warns_when_a_tool_fails(self):
        replies = dict(REPLIES)
        del replies["https://pypi.org/pypi/gamdl/json"]
        with tempfile.TemporaryDirectory() as d:
            self.setup_dir(d)
            rc = cu.main(["--root", d, "--write"], fetch=fake_fetch(replies))
            self.assertEqual(rc, 1)
            body = open(os.path.join(d, "update-pr-body.md")).read()
            self.assertIn("WARNING", body)
            self.assertIn("gamdl", body)

    def test_without_write_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            self.setup_dir(d)
            cu.main(["--root", d], fetch=fake_fetch(REPLIES))
            self.assertFalse(os.path.exists(os.path.join(d, "update-pr-body.md")))
            self.assertEqual(json.load(open(os.path.join(d, "versions.json")))["aria2c"], "release-1.37.0")


class RepositoryRules(unittest.TestCase):
    """Checks on the real files that carry the owner's decisions."""

    def read(self, *p):
        with open(os.path.join(ROOT, *p)) as f:
            return f.read()

    def test_tracking_list(self):
        tools = json.loads(self.read("upstream-sources.json"))["tools"]
        for gone in ("yt-dlp", "ffmpeg_source", "fdk-aac", "opus", "zimg"):
            self.assertNotIn(gone, tools)
        for kept in ("dovi_tool", "hdr10plus_tool"):
            self.assertIn(kept, tools)
        versions = json.loads(self.read("versions.json"))
        for gone in ("ffmpeg_source", "fdk-aac", "opus", "zimg"):
            self.assertNotIn(gone, versions)

    def test_scheduled_populate_run_only_checks_yt_dlp(self):
        wf = self.read(".github", "workflows", "populate.yml")
        sched = wf[wf.index('echo "force=false"'):wf.index('echo "python_tools=$PYTHON_CHANGED"')]
        self.assertEqual(re.findall(r'check_(?:github|pypi) "', sched), ['check_github "'])
        self.assertIn('check_github "yt_dlp" "yt-dlp/yt-dlp"', sched)
        self.assertIn('"yt-dlp"', sched)  # the JSON key, not yt_dlp
        self.assertNotIn("mp4box=true", sched)
        self.assertNotIn("always rebuild", sched)

    def test_weekly_workflow_is_safe(self):
        wf = self.read(".github", "workflows", "check-upstream.yml")
        self.assertIn("persist-credentials: false", wf)
        self.assertNotIn("gh pr merge", wf)
        self.assertNotIn("origin main", wf)
        self.assertNotIn("gh release", wf)

    def test_dependabot_groups(self):
        dep = self.read(".github", "dependabot.yml")
        self.assertIn("applies-to: version-updates", dep)
        self.assertIn("applies-to: security-updates", dep)
        self.assertEqual(dep.count('- "*"'), 2)


if __name__ == "__main__":
    unittest.main()
