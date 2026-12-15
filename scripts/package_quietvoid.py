#!/usr/bin/env python3
"""Download dovi_tool or hdr10plus_tool from upstream and repack it.

Standard library only, Python 3.9 compatible.

Both tools come from github.com/quietvoid and publish ready-made programs
for Linux (x86_64, aarch64, static musl), Windows (x86_64, aarch64) and one
universal macOS build. For each one this script:

1. reads the newest release from the GitHub API,
2. downloads the program archive,
3. checks its SHA-256 against what GitHub records for that file (the
   `digest` field) or against a `.sha256` file upstream published beside
   it, and REFUSES the file when neither exists or they differ,
4. takes out the one program and repacks it with this repository's naming
   (`<tool>-<os>-<arch>.tar.gz` or `.zip`; the macOS one is `universal`),
5. writes `<asset>.sha256` beside each repacked file.

Nothing is installed or run. It never publishes anything.
"""
import argparse
import hashlib
import io
import json
import os
import re
import sys
import tarfile
import urllib.request
import zipfile

USER_AGENT = "MeedyaSuite-tools-package"

# (suffix of the upstream file name) -> (os, arch, archive kind)
PLATFORMS = [
    ("x86_64-unknown-linux-musl.tar.gz", "linux", "x86_64"),
    ("aarch64-unknown-linux-musl.tar.gz", "linux", "aarch64"),
    ("x86_64-pc-windows-msvc.zip", "windows", "x86_64"),
    ("aarch64-pc-windows-msvc.zip", "windows", "aarch64"),
    ("universal-macOS.zip", "macos", "universal"),
]


class _DropAuthOnRedirect(urllib.request.HTTPRedirectHandler):
    """Never send the token to whatever address a redirect points at."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None:
            for name in list(new.headers):
                if name.lower() == "authorization":
                    del new.headers[name]
            for name in list(new.unredirected_hdrs):
                if name.lower() == "authorization":
                    del new.unredirected_hdrs[name]
        return new


def http_get(url, token=None, accept=None):
    headers = {"User-Agent": USER_AGENT}
    if accept:
        headers["Accept"] = accept
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.build_opener(_DropAuthOnRedirect).open(req, timeout=120) as resp:
        return resp.read()


def sha256_of(data):
    return hashlib.sha256(data).hexdigest()


def expected_sha(asset, assets_by_name, get):
    """The SHA-256 upstream publishes for an asset, or '' if none."""
    digest = asset.get("digest") or ""
    if digest.startswith("sha256:") and re.fullmatch(r"[0-9a-f]{64}", digest[7:]):
        return digest[7:]
    sibling = assets_by_name.get(asset["name"] + ".sha256")
    if sibling:
        text = get(sibling["browser_download_url"]).decode("ascii", errors="replace")
        m = re.search(r"\b([0-9a-fA-F]{64})\b", text)
        if m:
            return m.group(1).lower()
    return ""


def pick_assets(release, tool):
    """Map each platform suffix to its upstream asset (missing ones are omitted)."""
    wanted = {}
    for asset in release.get("assets", []):
        for suffix, os_name, arch in PLATFORMS:
            if asset["name"] == "%s-%s-%s" % (tool, release["tag_name"], suffix):
                wanted[(os_name, arch)] = asset
    return wanted


def extract_program(data, archive_name, program):
    """Return the bytes of the file called `program` inside an archive.

    Members are matched by base name and read in memory; nothing is ever
    written to a path the archive chooses.
    """
    if archive_name.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            for info in zf.infolist():
                if not info.is_dir() and os.path.basename(info.filename) == program:
                    return zf.read(info)
    else:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
            for member in tf.getmembers():
                if member.isfile() and os.path.basename(member.name) == program:
                    return tf.extractfile(member).read()
    raise RuntimeError("%s not found inside %s" % (program, archive_name))


def repack(program_name, program_bytes, os_name):
    """Return (extension, archive bytes) holding just the program."""
    buf = io.BytesIO()
    if os_name == "windows":
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            info = zipfile.ZipInfo(program_name, date_time=(2026, 1, 1, 0, 0, 0))
            info.external_attr = 0o755 << 16
            zf.writestr(info, program_bytes)
        return "zip", buf.getvalue()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        info = tarfile.TarInfo(program_name)
        info.size = len(program_bytes)
        info.mode = 0o755
        info.mtime = 0
        tf.addfile(info, io.BytesIO(program_bytes))
    return "tar.gz", buf.getvalue()


def package(tool, release, out_dir, get):
    """Download, verify, repack. Returns the names written; raises on any problem."""
    assets_by_name = {a["name"]: a for a in release.get("assets", [])}
    wanted = pick_assets(release, tool)
    if not wanted:
        raise RuntimeError("no known program archives in release %s" % release.get("tag_name"))
    if len(wanted) != len(PLATFORMS):
        raise RuntimeError("upstream release %s lacks some platforms (found %d of %d)" % (
            release.get("tag_name"), len(wanted), len(PLATFORMS)))
    # Verify and repack EVERY platform first; write only if all succeed, so
    # a failure never leaves a partial set behind.
    ready = []
    for (os_name, arch), asset in sorted(wanted.items()):
        want = expected_sha(asset, assets_by_name, get)
        if not want:
            raise RuntimeError("%s: upstream publishes no checksum, refusing to host it" % asset["name"])
        data = get(asset["browser_download_url"])
        got = sha256_of(data)
        if got != want:
            raise RuntimeError("%s: checksum mismatch (upstream %s, downloaded %s)" % (asset["name"], want, got))
        program = tool + (".exe" if os_name == "windows" else "")
        ext, packed = repack(program, extract_program(data, asset["name"], program), os_name)
        ready.append(("%s-%s-%s.%s" % (tool, os_name, arch, ext), packed))
    written = []
    for name, packed in ready:
        with open(os.path.join(out_dir, name), "wb") as f:
            f.write(packed)
        with open(os.path.join(out_dir, name + ".sha256"), "w") as f:
            f.write("%s  %s\n" % (sha256_of(packed), name))
        written.append(name)
        print("ok %s (upstream checksum verified)" % name)
    return written


def main(argv=None, get=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("tool", choices=["dovi_tool", "hdr10plus_tool"])
    ap.add_argument("--out", required=True, help="folder for the repacked files")
    args = ap.parse_args(argv)
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    get = get or (lambda url: http_get(url, token))
    os.makedirs(args.out, exist_ok=True)
    try:
        release = json.loads(get("https://api.github.com/repos/quietvoid/%s/releases/latest" % args.tool))
        package(args.tool, release, args.out, get)
    except Exception as exc:
        print("error: %s: %s" % (args.tool, exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
