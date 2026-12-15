"""Offline tests for scripts/make_notices.py and scripts/package_quietvoid.py.
Run: python3 -m unittest discover tests
"""
import hashlib
import io
import json
import os
import re
import sys
import tarfile
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(__file__)
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import make_notices as mn  # noqa: E402
import package_quietvoid as pq  # noqa: E402

SPEC = {"tools": {
    "dovi_tool": {"name": "dovi_tool", "upstream_url": "https://example/dovi", "licence_name": "MIT",
                  "licence_urls": ["https://example/bad", "https://example/lic"], "version_key": "dovi_tool"},
    "ffmpeg": {"name": "FFmpeg", "upstream_url": "https://ffmpeg.org/", "licence_name": "GPL",
               "licence_urls": ["https://example/lic"], "needs_build_options": True, "version_key": "ffmpeg"},
    "gytmdl": {"name": "gytmdl", "upstream_url": "https://example/g", "licence_name": "None published",
               "licence_urls": [], "version_key": "gytmdl"},
}}


NOSLEEP = lambda s: None  # noqa: E731


def fake_fetch(url):
    if url == "https://example/lic":
        return "LICENCE TEXT\n"
    raise OSError("no network in tests: " + url)


def touch(folder, name, data=b"x"):
    with open(os.path.join(folder, name), "wb") as f:
        f.write(data)


class Notices(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_writes_notice_with_version_link_and_licence(self):
        touch(self.dir, "dovi_tool-linux-x86_64.tar.gz")
        touch(self.dir, "dovi_tool-linux-x86_64.tar.gz.sha256")
        index, problems = mn.build_notices(self.dir, SPEC, {"dovi_tool": "2.3.4"}, fake_fetch, sleep=NOSLEEP)
        self.assertEqual(problems, [])
        text = open(os.path.join(self.dir, "NOTICE-dovi_tool.txt")).read()
        for want in ("Version:       2.3.4", "https://example/dovi", "Licence:       MIT", "LICENCE TEXT",
                     "https://example/lic"):
            self.assertIn(want, text)
        self.assertEqual(index["dovi_tool"]["version"], "2.3.4")
        self.assertTrue(os.path.isfile(os.path.join(self.dir, "NOTICES.json")))

    def test_hosted_tool_without_spec_fails(self):
        touch(self.dir, "mystery-linux-x86_64.tar.gz")
        _, problems = mn.build_notices(self.dir, SPEC, {}, fake_fetch, sleep=NOSLEEP)
        self.assertEqual(len(problems), 1)
        self.assertIn("no entry", problems[0])
        self.assertFalse(os.path.exists(os.path.join(self.dir, "NOTICES.json")))

    def test_unreachable_licence_fails(self):
        touch(self.dir, "dovi_tool-linux-x86_64.tar.gz")
        spec = {"tools": {"dovi_tool": dict(SPEC["tools"]["dovi_tool"], licence_urls=["https://example/bad"])}}
        _, problems = mn.build_notices(self.dir, spec, {}, fake_fetch, sleep=NOSLEEP)
        self.assertEqual(len(problems), 1)
        self.assertIn("could not download", problems[0])

    def test_no_published_licence_is_stated_plainly(self):
        touch(self.dir, "gytmdl-linux-x86_64.tar.gz")
        _, problems = mn.build_notices(self.dir, SPEC, {"gytmdl": "2.1.6"}, fake_fetch, sleep=NOSLEEP)
        self.assertEqual(problems, [])
        text = open(os.path.join(self.dir, "NOTICE-gytmdl.txt")).read()
        self.assertIn("publishes no licence text", text)

    def test_ffmpeg_build_options_included(self):
        touch(self.dir, "ffmpeg-windows-x86_64.zip")
        mn.build_notices(self.dir, SPEC, {}, fake_fetch, {"ffmpeg": "--enable-gpl --enable-libx264"}, sleep=NOSLEEP)
        text = open(os.path.join(self.dir, "NOTICE-ffmpeg.txt")).read()
        self.assertIn("--enable-libx264", text)

    def test_check_finds_missing_and_empty_notice(self):
        touch(self.dir, "dovi_tool-linux-x86_64.tar.gz")
        touch(self.dir, "ffmpeg-linux-x86_64.tar.gz")
        touch(self.dir, "NOTICE-ffmpeg.txt", b"")
        problems = mn.check_folder(self.dir)
        self.assertEqual(sorted(p.split(":")[0] for p in problems), ["dovi_tool", "ffmpeg"])
        touch(self.dir, "NOTICE-ffmpeg.txt", b"ok")
        touch(self.dir, "NOTICE-dovi_tool.txt", b"ok")
        self.assertEqual(mn.check_folder(self.dir), [])

    def test_hyphenated_tool_id(self):
        touch(self.dir, "yt-dlp-macos-aarch64.tar.gz")
        touch(self.dir, "SHA256SUMS")
        self.assertEqual(mn.hosted_tools(self.dir), ["yt-dlp"])

    def test_licence_download_is_retried_and_pinned_to_version(self):
        calls = []

        def flaky(url):
            calls.append(url)
            if url == "https://example/v/2.3.4/LICENSE" and calls.count(url) < 3:
                raise OSError("temporary")
            return "PINNED"
        spec = {"licence_urls": ["https://example/v/{version}/LICENSE", "https://example/main/LICENSE"]}
        text, url = mn.get_licence(spec, flaky, "2.3.4", sleep=lambda s: None)
        self.assertEqual((text, url), ("PINNED", "https://example/v/2.3.4/LICENSE"))
        self.assertEqual(len(calls), 3)

    def test_pinned_url_falls_back_to_unpinned_and_skips_without_version(self):
        def only_main(url):
            if url.endswith("/main/LICENSE"):
                return "MAIN"
            raise OSError("404")
        spec = {"licence_urls": ["https://example/v/{version}/LICENSE", "https://example/main/LICENSE"]}
        self.assertEqual(mn.get_licence(spec, only_main, "1.0", sleep=lambda s: None)[1],
                         "https://example/main/LICENSE")
        seen = []
        mn.get_licence(spec, lambda u: seen.append(u) or "T", "", sleep=lambda s: None)
        self.assertEqual(seen, ["https://example/main/LICENSE"])

    def test_real_spec_covers_every_tool_in_versions_json(self):
        spec = json.load(open(os.path.join(ROOT, "tool-notices.json")))["tools"]
        for tool, entry in spec.items():
            for key in ("name", "upstream_url", "licence_name", "licence_urls"):
                self.assertIn(key, entry, tool)
        for tool in ("dovi_tool", "hdr10plus_tool", "ffmpeg", "yt-dlp", "mkvtoolnix", "mediainfo"):
            self.assertIn(tool, spec)
        self.assertNotIn("fdk", " ".join(spec).lower())


def make_tar(program, payload=b"BIN"):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        info = tarfile.TarInfo("sub/" + program)
        info.size = len(payload)
        tf.addfile(info, io.BytesIO(payload))
    return buf.getvalue()


def make_zip(program, payload=b"BIN"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(program, payload)
    return buf.getvalue()


def full_set(tool="dovi_tool", bad=None):
    files = {
        "%s-1.0-x86_64-unknown-linux-musl.tar.gz" % tool: make_tar(tool),
        "%s-1.0-aarch64-unknown-linux-musl.tar.gz" % tool: make_tar(tool),
        "%s-1.0-x86_64-pc-windows-msvc.zip" % tool: make_zip(tool + ".exe"),
        "%s-1.0-aarch64-pc-windows-msvc.zip" % tool: make_zip(tool + ".exe"),
        "%s-1.0-universal-macOS.zip" % tool: make_zip(tool),
    }
    return files


class Packaging(unittest.TestCase):
    def release(self, files, with_digest=True, sums=None):
        assets, blobs = [], {}
        for name, data in files.items():
            a = {"name": name, "browser_download_url": "https://dl/" + name}
            if with_digest:
                a["digest"] = "sha256:" + hashlib.sha256(data).hexdigest()
            assets.append(a)
            blobs[a["browser_download_url"]] = data
        for name, text in (sums or {}).items():
            assets.append({"name": name, "browser_download_url": "https://dl/" + name})
            blobs["https://dl/" + name] = text.encode()
        return {"tag_name": "1.0", "assets": assets}, (lambda url: blobs[url])

    def test_packages_all_platforms_and_writes_checksums(self):
        files = full_set()
        files["libdovi-3.4.0-x86_64-pc-windows-msvc.zip"] = make_zip("dovi.dll")
        rel, get = self.release(files)
        with tempfile.TemporaryDirectory() as out:
            written = pq.package("dovi_tool", rel, out, get)
            self.assertEqual(sorted(written), [
                "dovi_tool-linux-aarch64.tar.gz", "dovi_tool-linux-x86_64.tar.gz",
                "dovi_tool-macos-universal.tar.gz", "dovi_tool-windows-aarch64.zip",
                "dovi_tool-windows-x86_64.zip"])
            line = open(os.path.join(out, "dovi_tool-linux-x86_64.tar.gz.sha256")).read().split()
            data = open(os.path.join(out, "dovi_tool-linux-x86_64.tar.gz"), "rb").read()
            self.assertEqual(line[0], hashlib.sha256(data).hexdigest())
            with tarfile.open(fileobj=io.BytesIO(data)) as tf:
                self.assertEqual(tf.getnames(), ["dovi_tool"])
                self.assertEqual(tf.getmember("dovi_tool").mode, 0o755)

    def test_one_bad_platform_writes_nothing(self):
        files = full_set()
        rel, get = self.release(files)
        rel["assets"][3]["digest"] = "sha256:" + "0" * 64  # last-but-one platform fails
        with tempfile.TemporaryDirectory() as out:
            with self.assertRaises(RuntimeError):
                pq.package("dovi_tool", rel, out, get)
            self.assertEqual(os.listdir(out), [])

    def test_missing_platform_refused(self):
        files = full_set()
        del files["dovi_tool-1.0-universal-macOS.zip"]
        rel, get = self.release(files)
        with tempfile.TemporaryDirectory() as out:
            with self.assertRaises(RuntimeError) as cm:
                pq.package("dovi_tool", rel, out, get)
            self.assertIn("lacks some platforms", str(cm.exception))
            self.assertEqual(os.listdir(out), [])

    def test_redirect_drops_authorization(self):
        import urllib.request
        h = pq._DropAuthOnRedirect()
        req = urllib.request.Request("https://api.github.com/x", headers={"Authorization": "Bearer t"})
        new = h.redirect_request(req, None, 302, "Found", {}, "https://example.org/y")
        self.assertNotIn("authorization", [k.lower() for k in new.headers])
        self.assertNotIn("authorization", [k.lower() for k in new.unredirected_hdrs])

    def test_checksum_mismatch_refused(self):
        files = full_set()
        rel, get = self.release(files)
        rel["assets"][0]["digest"] = "sha256:" + "0" * 64
        with tempfile.TemporaryDirectory() as out:
            with self.assertRaises(RuntimeError) as cm:
                pq.package("dovi_tool", rel, out, get)
            self.assertIn("mismatch", str(cm.exception))
            self.assertEqual(os.listdir(out), [])

    def test_no_checksum_refused(self):
        rel, get = self.release(full_set(), with_digest=False)
        with tempfile.TemporaryDirectory() as out:
            with self.assertRaises(RuntimeError) as cm:
                pq.package("dovi_tool", rel, out, get)
            self.assertIn("no checksum", str(cm.exception))

    def test_sibling_sha256_file_is_used(self):
        files = full_set("hdr10plus_tool")
        sums = {n + ".sha256": hashlib.sha256(d).hexdigest() + "  " + n + "\n" for n, d in files.items()}
        rel, get = self.release(files, with_digest=False, sums=sums)
        with tempfile.TemporaryDirectory() as out:
            self.assertEqual(len(pq.package("hdr10plus_tool", rel, out, get)), 5)

    def test_program_missing_from_archive_fails(self):
        files = full_set()
        files["dovi_tool-1.0-x86_64-unknown-linux-musl.tar.gz"] = make_tar("other")
        rel, get = self.release(files)
        with tempfile.TemporaryDirectory() as out:
            with self.assertRaises(RuntimeError):
                pq.package("dovi_tool", rel, out, get)



class RealWorkflowAssets(unittest.TestCase):
    """The notice check must accept every asset name the workflow really makes."""

    def lookup_all(self, names):
        spec = json.load(open(os.path.join(ROOT, "tool-notices.json")))
        with tempfile.TemporaryDirectory() as d:
            for n in names:
                touch(d, n)
            return mn.build_notices(d, spec, {}, lambda url: "TEXT", sleep=lambda s: None)[1]

    def test_every_asset_in_the_live_release_has_a_notice_entry(self):
        names = open(os.path.join(HERE, "fixtures", "latest-assets.txt")).read().split()
        self.assertGreater(len(names), 50)
        self.assertEqual(self.lookup_all(names), [])

    def test_every_asset_name_written_by_the_workflow_has_a_notice_entry(self):
        text = open(os.path.join(ROOT, ".github", "workflows", "populate.yml")).read()
        names = set(re.findall(r"staging/([A-Za-z0-9_.-]+-(?:linux|windows|macos)-[A-Za-z0-9_.-]+)", text))
        # names built from shell variables: the macOS FFmpeg loop and the Python and Go tools
        loop = re.search(r"for tool in (ffmpeg ffprobe ffplay); do", text)
        self.assertIsNotNone(loop, "FFmpeg macOS loop not found; update this test")
        for tool in loop.group(1).split():
            names.add("%s-macos-aarch64.tar.gz" % tool)
        for tool in ("nm3u8dlre", "amdecrypt", "votify", "gytmdl", "gamdl", "ofscraper", "dovi_tool", "hdr10plus_tool"):
            names.add("%s-linux-x86_64.tar.gz" % tool)
        self.assertGreater(len(names), 40)
        self.assertEqual(self.lookup_all(sorted(names)), [])


if __name__ == "__main__":
    unittest.main()
