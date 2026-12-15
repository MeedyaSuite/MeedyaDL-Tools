#!/usr/bin/env python3
"""Find new upstream versions of the tools this repository tracks.

Standard library only, Python 3.9 compatible.

It reads `upstream-sources.json` (where to look), compares the newest
upstream version of each tool with `versions.json` (the approved
versions), and reports the differences. With `--write` it updates
`versions.json` and writes a pull request description. It never merges,
tags, publishes or pushes anything: the workflow that calls it opens the
(single) pull request, and a person merges it.

Exit code: 0 when every tool could be checked, 1 when one or more tools
could not be checked (the rest are still reported and written), 2 when
the configuration is missing.
"""
import argparse
import json
import os
import re
import sys
import urllib.request

USER_AGENT = "MeedyaSuite-tools-update-check"
MAX_TAG_PAGES = 30  # 3000 tags is far more than any tracked project has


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


def make_fetcher(token=None, timeout=30):
    """Return a function that downloads a URL and returns its text."""
    opener = urllib.request.build_opener(_DropAuthOnRedirect)

    def fetch(url):
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if token and url.startswith("https://api.github.com/"):
            headers["Authorization"] = "Bearer " + token
        req = urllib.request.Request(url, headers=headers)
        with opener.open(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    return fetch


def version_key(text):
    """Sortable key from a version string, or None if it has no number.

    A pre-release (anything with letters after the number, such as
    `-rc1` or `-beta`) ranks below the same number without it.
    """
    m = re.search(r"[0-9]+(?:\.[0-9]+)*", text or "")
    if not m:
        return None
    core = [int(n) for n in m.group(0).split(".")]
    while len(core) > 1 and core[-1] == 0:
        core.pop()
    rest = text[m.end():]
    is_final = 0 if re.search(r"[A-Za-z]", rest) else 1
    pre = tuple(int(n) for n in re.findall(r"[0-9]+", rest))
    return (tuple(core), is_final, pre)


def all_tags(repo, fetch):
    """Every tag name of a GitHub repository, following all pages."""
    names = []
    for page in range(1, MAX_TAG_PAGES + 1):
        data = json.loads(fetch(
            "https://api.github.com/repos/%s/tags?per_page=100&page=%d" % (repo, page)))
        names += [t["name"] for t in data if t.get("name")]
        if len(data) < 100:
            break
    return names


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
        rx = re.compile(spec["tag_regex"])
        names = [n for n in all_tags(spec["repo"], fetch) if rx.search(n) and version_key(n)]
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
    """True when both look like versions and `new` ranks below `old`."""
    a, b = version_key(new), version_key(old)
    return a is not None and b is not None and a < b


def find_updates(sources, versions, fetch):
    """Return (updates, problems).

    Each update is a dict: tool, old, new, changelog. A tool that cannot
    be checked is listed in problems and never overwritten with an empty
    value.
    """
    updates, problems = [], []
    for tool, spec in sorted(sources["tools"].items()):
        old = versions.get(tool, "")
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
        updates.append({"tool": tool, "old": old, "new": new, "changelog": spec["changelog"]})
    return updates, problems


def apply_updates(updates, versions):
    for u in updates:
        versions[u["tool"]] = u["new"]


def clean(text, limit=60):
    """Make upstream text safe for a Markdown table cell.

    Keeps only letters, digits and `. _ + - /`, so a hostile tag cannot
    add table columns, links, `@mentions` or `#123` references.
    """
    out = re.sub(r"[^A-Za-z0-9._+/-]", "", str(text or ""))[:limit]
    return "`%s`" % out if out else "(none)"


def render_body(updates, problems):
    lines = [
        "This is the single grouped pull request for new upstream tool versions, "
        "opened by the weekly update check. Nothing in it has been published.",
        "",
        "| Tool | Approved now | Newest upstream | Changelog |",
        "| ---- | ------------ | --------------- | --------- |",
    ]
    for u in updates:
        lines.append("| %s | %s | %s | %s |" % (
            clean(u["tool"]), clean(u["old"]), clean(u["new"]), u["changelog"]))
    lines += [
        "",
        "Merging this approves the new versions. The merge to `main` also runs "
        "\"Populate Tools\", which rebuilds and publishes the hosted tools from "
        "the newest upstream releases. Tools are never published any other way, "
        "except yt-dlp, which keeps its own daily automatic publishing (D-426) "
        "and is not part of this pull request. FDK AAC and xHE-AAC encoder "
        "binaries are never hosted here.",
    ]
    if problems:
        lines += ["", "**WARNING: these tools could not be checked this time and were left unchanged:**", ""]
        lines += ["- " + re.sub(r"[^A-Za-z0-9._ :()/-]", "", p) for p in problems]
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
    ap.add_argument("--write", action="store_true", help="update versions.json and write the body")
    ap.add_argument("--body-file", default="update-pr-body.md")
    args = ap.parse_args(argv)

    root = args.root
    sources = load_json(os.path.join(root, "upstream-sources.json"), None)
    if sources is None:
        print("upstream-sources.json not found", file=sys.stderr)
        return 2
    versions_path = os.path.join(root, "versions.json")
    versions = load_json(versions_path, {})

    fetch = fetch or make_fetcher(os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"))
    updates, problems = find_updates(sources, versions, fetch)

    for u in updates:
        print("update: %s %s -> %s" % (u["tool"], u["old"] or "(none)", u["new"]))
    for p in problems:
        print("warning: " + p)
    print("updates=%d" % len(updates))

    if args.write and updates:
        apply_updates(updates, versions)
        save_json(versions_path, versions)
        with open(os.path.join(root, args.body_file), "w") as f:
            f.write(render_body(updates, problems))

    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f:
            f.write("updates=%d\nproblems=%d\n" % (len(updates), len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
