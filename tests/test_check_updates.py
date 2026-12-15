"""Offline tests for scripts/check_updates.py. Run: python3 -m unittest discover tests"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import check_updates as cu  # noqa: E402

SOURCES = {"tools": {
    "aria2c": {"store": "upstream", "kind": "github_release", "repo": "aria2/aria2", "changelog": "https://example/aria2"},
    "gamdl": {"store": "upstream", "kind": "pypi", "package": "gamdl", "changelog": "https://example/gamdl"},
    "opus": {"store": "versions", "kind": "github_release", "repo": "xiph/opus", "changelog": "https://example/opus"},
    "zimg": {"store": "versions", "kind": "github_tags", "repo": "sekrit-twc/zimg",
             "tag_regex": "^release-[0-9][0-9.]*$", "changelog": "https://example/zimg"},
    "mkvtoolnix": {"store": "upstream", "kind": "mkvtoolnix_html", "changelog": "https://example/mkv"},
}}

REPLIES = {
    "https://api.github.com/repos/aria2/aria2/releases/latest": json.dumps({"tag_name": "release-1.38.0"}),
    "https://pypi.org/pypi/gamdl/json": json.dumps({"info": {"version": "4.1.3"}}),
    "https://api.github.com/repos/xiph/opus/releases/latest": json.dumps({"tag_name": "v1.6"}),
    "https://api.github.com/repos/sekrit-twc/zimg/tags?per_page=100": json.dumps(
        [{"name": "release-3.0.5"}, {"name": "release-3.0.10"}, {"name": "nightly"}, {"name": "release-2.9"}]),
    "https://mkvtoolnix.download/sources/": '<a href="mkvtoolnix-104.0.tar.xz">x</a><a href="mkvtoolnix-95.0.tar.xz">y</a>',
}


def fake_fetch(replies):
    def fetch(url):
        if url not in replies:
            raise OSError("no network in tests: " + url)
        return replies[url]
    return fetch


class FindUpdates(unittest.TestCase):
    def run_check(self, replies=REPLIES, versions=None, upstream=None):
        versions = {"opus": "v1.5.2", "zimg": "release-3.0.5"} if versions is None else versions
        upstream = {"aria2c": "release-1.37.0", "gamdl": "4.1.3", "mkvtoolnix": "104.0"} if upstream is None else upstream
        return cu.find_updates(SOURCES, versions, upstream, fake_fetch(replies))

    def test_reports_only_changed_tools(self):
        updates, problems = self.run_check()
        self.assertEqual([u["tool"] for u in updates], ["aria2c", "opus", "zimg"])
        self.assertEqual(problems, [])

    def test_tags_choose_highest_number_not_alphabetical(self):
        updates, _ = self.run_check()
        zimg = [u for u in updates if u["tool"] == "zimg"][0]
        self.assertEqual(zimg["new"], "release-3.0.10")

    def test_mkvtoolnix_numeric_sort(self):
        self.assertEqual(cu.latest_version(SOURCES["tools"]["mkvtoolnix"], fake_fetch(REPLIES)), "104.0")

    def test_failed_fetch_is_a_problem_not_an_update(self):
        replies = dict(REPLIES)
        del replies["https://api.github.com/repos/xiph/opus/releases/latest"]
        updates, problems = self.run_check(replies)
        self.assertNotIn("opus", [u["tool"] for u in updates])
        self.assertEqual(len(problems), 1)
        self.assertIn("opus", problems[0])

    def test_empty_upstream_answer_never_overwrites(self):
        replies = dict(REPLIES)
        replies["https://api.github.com/repos/xiph/opus/releases/latest"] = json.dumps({})
        updates, problems = self.run_check(replies)
        self.assertNotIn("opus", [u["tool"] for u in updates])
        self.assertEqual(len(problems), 1)

    def test_older_upstream_is_not_a_downgrade(self):
        updates, _ = self.run_check(versions={"opus": "v1.7", "zimg": "release-3.0.10"})
        self.assertNotIn("opus", [u["tool"] for u in updates])

    def test_missing_record_counts_as_new(self):
        updates, _ = self.run_check(versions={}, upstream={})
        self.assertEqual(len(updates), 5)

    def test_yt_dlp_is_not_tracked(self):
        with open(os.path.join(os.path.dirname(__file__), "..", "upstream-sources.json")) as f:
            real = json.load(f)
        self.assertNotIn("yt-dlp", real["tools"])
        # the real file keeps FDK AAC as source only, recorded in versions.json
        self.assertEqual(real["tools"]["fdk-aac"]["store"], "versions")


class Writing(unittest.TestCase):
    def test_packaged_tools_never_touch_versions_json(self):
        versions, upstream = {"opus": "v1.5.2", "aria2c": "release-1.37.0"}, {"aria2c": "release-1.37.0"}
        updates, _ = cu.find_updates(SOURCES, versions, upstream, fake_fetch(REPLIES))
        cu.apply_updates(updates, versions, upstream)
        self.assertEqual(versions["aria2c"], "release-1.37.0")  # still "last packaged"
        self.assertEqual(upstream["aria2c"], "release-1.38.0")
        self.assertEqual(versions["opus"], "v1.6")

    def test_body_has_every_changelog_link(self):
        updates, problems = self.run_check_simple()
        body = cu.render_body(updates, problems)
        for link in ("https://example/aria2", "https://example/opus", "https://example/zimg"):
            self.assertIn(link, body)
        self.assertIn("yt-dlp is not part", body)

    def run_check_simple(self):
        return cu.find_updates(SOURCES, {"opus": "v1.5.2"}, {"aria2c": "release-1.37.0"}, fake_fetch(REPLIES))

    def test_main_writes_files_and_body(self):
        with tempfile.TemporaryDirectory() as d:
            for name, data in (("upstream-sources.json", SOURCES),
                               ("versions.json", {"opus": "v1.5.2", "keep": "x"}),
                               ("upstream-versions.json", {"aria2c": "release-1.37.0"})):
                with open(os.path.join(d, name), "w") as f:
                    json.dump(data, f)
            rc = cu.main(["--root", d, "--write"], fetch=fake_fetch(REPLIES))
            self.assertEqual(rc, 0)
            with open(os.path.join(d, "versions.json")) as f:
                v = json.load(f)
            self.assertEqual(v["opus"], "v1.6")
            self.assertEqual(v["keep"], "x")  # unrelated keys preserved
            self.assertTrue(os.path.exists(os.path.join(d, "update-pr-body.md")))

    def test_main_without_write_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            for name, data in (("upstream-sources.json", SOURCES), ("versions.json", {})):
                with open(os.path.join(d, name), "w") as f:
                    json.dump(data, f)
            cu.main(["--root", d], fetch=fake_fetch(REPLIES))
            self.assertFalse(os.path.exists(os.path.join(d, "update-pr-body.md")))
            self.assertFalse(os.path.exists(os.path.join(d, "upstream-versions.json")))


if __name__ == "__main__":
    unittest.main()
