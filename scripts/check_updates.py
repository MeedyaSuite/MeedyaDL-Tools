#!/usr/bin/env python3
"""Find new upstream versions of the tools this repository tracks.

Standard library only, Python 3.9 compatible.

It reads `upstream-sources.json` (where to look), compares the newest
upstream version of each tool with what is recorded, and reports the
differences. With `--write` it updates the record files and writes a
pull request description. It never merges, tags, publishes or pushes
anything: the workflow that calls it opens the (single) pull request.

Two record files are used, because they mean different things:

* `versions.json` is "what was last packaged and published". The
  "Populate Tools" workflow compares against it to decide what to
  rebuild, so this script only writes the source-tracking entries there
  (tools that are never packaged here: dovi_tool, opus, FDK AAC, ...).
* `upstream-versions.json` is "the newest upstream version a person has
  accepted". For tools that ARE packaged here, bumping `versions.json`
  from this script would stop the next scheduled build from rebuilding
  them, so awareness is recorded separately.
"""
import argparse
import json
import os
import re
import sys
import urllib.request

USER_AGENT = "MeedyaSuite-tools-update-check"


def make_fetcher(token=None, timeout=30):
    """Return a function that downloads a URL and returns its text."""
    def fetch(url):
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if token and url.startswith("https://api.github.com/"):
            headers["Authorization"] = "Bearer " + token
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    return fetch


def version_key(text):
    """Sortable key from the numbers in a version string, or None."""
    nums = re.findall(r"[0-9]+", text or "")
    return tuple(int(n) for n in nums) if nums else None


def latest_version(spec, fetch):
    """Newest upstream version for one source spec, or '' if not found."""
    kind = spec["kind"]
    if kind == "github_release":
        data = json.loads(fetch("https://api.github.com/repos/%s/releases/latest" % spec["repo"]))
        return data.get("tag_name") or ""
    if kind == "github_release_list":
        data = json.loads(fetch("https://api.github.com/repos/%s/releases?per_page=1" % spec["repo"]))
        return data[0].get("tag_name", "") if data else ""
    if kind == "github_tags":
        data = json.loads(fetch("https://api.github.com/repos/%s/tags?per_page=100" % spec["repo"]))
        rx = re.compile(spec["tag_regex"])
        names = [t["name"] for t in data if rx.search(t.get("name", ""))]
        names = [n for n in names if version_key(n)]
        return max(names, key=version_key) if names else ""
    if kind == "pypi":
        data = json.loads(fetch("https://pypi.org/pypi/%s/json" % spec["package"]))
        return data.get("info", {}).get("version", "")
    if kind == "mkvtoolnix_html":
        html = fetch("https://mkvtoolnix.download/sources/")
        found = re.findall(r'mkvtoolnix-([0-9.]+)\.tar\.xz"', html)
        return max(found, key=version_key) if found else ""
    raise ValueError("unknown source kind: %s" % kind)


def is_older(new, old):
    """True when both look like versions and `new` is lower than `old`."""
    a, b = version_key(new), version_key(old)
    return a is not None and b is not None and a < b


def find_updates(sources, versions, upstream, fetch):
    """Return (updates, problems).

    Each update is a dict: tool, old, new, store, changelog.
    A tool that cannot be checked is listed in problems and never
    overwritten with an empty value.
    """
    updates, problems = [], []
    for tool, spec in sorted(sources["tools"].items()):
        store = spec["store"]
        record = versions if store == "versions" else upstream
        old = record.get(tool, "")
        try:
            new = latest_version(spec, fetch)
        except Exception as exc:  # network, JSON or unknown-kind problems
            problems.append("%s: could not check (%s)" % (tool, exc.__class__.__name__))
            continue
        if not new:
            problems.append("%s: upstream returned no version" % tool)
            continue
        if new == old or is_older(new, old):
            continue
        updates.append({"tool": tool, "old": old, "new": new,
                        "store": store, "changelog": spec["changelog"]})
    return updates, problems


def apply_updates(updates, versions, upstream):
    """Write the new versions into the two in-memory records."""
    for u in updates:
        (versions if u["store"] == "versions" else upstream)[u["tool"]] = u["new"]


def render_body(updates, problems):
    lines = [
        "This is the single grouped pull request for new upstream tool versions. "
        "It was opened by the weekly update check and nothing in it has been "
        "published.",
        "",
        "| Tool | Recorded | Newest upstream | Changelog |",
        "| ---- | -------- | --------------- | --------- |",
    ]
    for u in updates:
        lines.append("| `%s` | %s | %s | %s |" % (
            u["tool"], u["old"] or "(none)", u["new"], u["changelog"]))
    lines += [
        "",
        "Merging this records the new versions. A merge to `main` also runs "
        "\"Populate Tools\", which rebuilds the hosted tools from the newest "
        "upstream releases. Tools tracked as source only (FDK AAC, Opus, zimg, "
        "FFmpeg source, dovi_tool, hdr10plus_tool) are never packaged here, "
        "and FDK AAC / xHE-AAC encoder binaries are never hosted.",
        "",
        "yt-dlp is not part of this pull request: it keeps its own daily "
        "automatic publishing.",
    ]
    if problems:
        lines += ["", "Could not be checked this time (left unchanged):", ""]
        lines += ["- " + p for p in problems]
    return "\n".join(lines) + "\n"


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path) as f:
        return json.load(f)


def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def main(argv=None, fetch=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".", help="repository folder")
    ap.add_argument("--write", action="store_true", help="update record files and write the body")
    ap.add_argument("--body-file", default="update-pr-body.md")
    args = ap.parse_args(argv)

    root = args.root
    sources = load_json(os.path.join(root, "upstream-sources.json"), None)
    if sources is None:
        print("upstream-sources.json not found", file=sys.stderr)
        return 2
    versions_path = os.path.join(root, "versions.json")
    upstream_path = os.path.join(root, "upstream-versions.json")
    versions = load_json(versions_path, {})
    upstream = load_json(upstream_path, {})

    fetch = fetch or make_fetcher(os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"))
    updates, problems = find_updates(sources, versions, upstream, fetch)

    for u in updates:
        print("update: %s %s -> %s" % (u["tool"], u["old"] or "(none)", u["new"]))
    for p in problems:
        print("warning: " + p)
    print("updates=%d" % len(updates))

    if args.write and updates:
        apply_updates(updates, versions, upstream)
        save_json(versions_path, versions)
        save_json(upstream_path, upstream)
        with open(os.path.join(root, args.body_file), "w") as f:
            f.write(render_body(updates, problems))

    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f:
            f.write("updates=%d\n" % len(updates))
    return 0


if __name__ == "__main__":
    sys.exit(main())
