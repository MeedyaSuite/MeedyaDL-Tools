#!/usr/bin/env python3
"""Write a NOTICE file for every tool hosted in a release folder.

Standard library only, Python 3.9 compatible.

Reads `tool-notices.json` (name, upstream link, licence and where to get
the licence text for each tool) and `versions.json` (the version each tool
was packaged at). For every tool that has an asset in the release folder
(files named `<tool>-<linux|windows|macos>-...`) it writes
`NOTICE-<tool>.txt` and one index, `NOTICES.json`, into the same folder.

It fails (exit 1) when a hosted tool has no entry in `tool-notices.json`,
when its licence text cannot be downloaded, or when `--check` finds a
hosted tool without a non-empty notice. So a tool cannot be published
without its notice.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request

USER_AGENT = "MeedyaSuite-tools-notices"
ASSET_RE = re.compile(r"^(?P<tool>.+?)-(?:linux|windows|macos)-")
NO_LICENCE = ("The upstream project publishes no licence text that this "
              "repository could find. See the upstream link above and check "
              "the right to redistribute before relying on this tool.")


def make_fetcher(timeout=30):
    def fetch(url):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    return fetch


def hosted_tools(folder):
    """Tool ids that have at least one asset in the folder."""
    found = set()
    for name in os.listdir(folder):
        m = ASSET_RE.match(name)
        if m and not name.startswith("NOTICE-"):
            found.add(m.group("tool"))
    return sorted(found)


def get_licence(spec, fetch, version="", sleep=time.sleep, tries=3):
    """Return (text, url). An empty urls list means upstream publishes none.

    A `{version}` in a URL is replaced by the packaged version (a URL that
    needs one is skipped when none is recorded). Each URL is tried a few
    times before the next one.
    """
    if not spec.get("licence_urls"):
        return NO_LICENCE, ""
    last = None
    for template in spec["licence_urls"]:
        if "{version}" in template and not version:
            continue
        url = template.replace("{version}", version)
        for attempt in range(tries):
            try:
                text = fetch(url)
            except Exception as exc:
                last = exc
                if attempt + 1 < tries:
                    sleep(2 * (attempt + 1))
                continue
            if text.strip():
                return text.strip("\n"), url
            break
    raise RuntimeError("could not download any licence text (%s)" % (
        last.__class__.__name__ if last else "empty"))


def render(tool, spec, version, licence_text, licence_url, build_options):
    lines = [
        "NOTICE for %s" % spec["name"],
        "=" * 60,
        "",
        "Tool id:       %s" % tool,
        "Version:       %s" % (version or "not recorded (see the note below)"),
        "Upstream:      %s" % spec["upstream_url"],
    ]
    if spec.get("source_url"):
        lines.append("Source code:   %s" % spec["source_url"])
    lines.append("Licence:       %s" % spec["licence_name"])
    if licence_url:
        lines.append("Licence text:  %s" % licence_url)
    if spec.get("note"):
        lines += ["", "Note: %s" % spec["note"]]
    lines += [
        "",
        "This program was packaged unchanged by MeedyaSuite-tools "
        "(https://github.com/MeedyaSuite/MeedyaSuite-tools) from the upstream "
        "project named above. This file was generated automatically.",
    ]
    if spec.get("needs_build_options"):
        lines += ["", "Build options", "-" * 13,
                  build_options or "Not available for this release."]
    lines += ["", "Licence text", "-" * 12, licence_text, ""]
    return "\n".join(lines)


def build_notices(folder, spec_all, versions, fetch, build_options=None, sleep=time.sleep):
    """Write the notices. Returns (index, problems)."""
    build_options = build_options or {}
    index, problems = {}, []
    for tool in hosted_tools(folder):
        spec = spec_all["tools"].get(tool)
        if spec is None:
            problems.append("%s: hosted but has no entry in tool-notices.json" % tool)
            continue
        version = versions.get(spec.get("version_key") or "", "")
        try:
            text, url = get_licence(spec, fetch, version, sleep)
        except Exception as exc:
            problems.append("%s: %s" % (tool, exc))
            continue
        body = render(tool, spec, version, text, url, build_options.get(tool))
        name = "NOTICE-%s.txt" % tool
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            f.write(body)
        index[tool] = {"name": spec["name"], "version": version, "upstream": spec["upstream_url"],
                       "licence": spec["licence_name"], "notice": name}
    if not problems:
        with open(os.path.join(folder, "NOTICES.json"), "w", encoding="utf-8") as f:
            json.dump(index, f, indent=2, sort_keys=True)
            f.write("\n")
    return index, problems


def check_folder(folder):
    """Problems for every hosted tool without a non-empty NOTICE file."""
    problems = []
    for tool in hosted_tools(folder):
        path = os.path.join(folder, "NOTICE-%s.txt" % tool)
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            problems.append("%s: no NOTICE file" % tool)
    return problems


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main(argv=None, fetch=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("folder", help="release folder holding the assets")
    ap.add_argument("--root", default=".", help="repository folder")
    ap.add_argument("--versions", help="versions file (default: <root>/versions.json)")
    ap.add_argument("--build-options", action="append", default=[], metavar="TOOL=FILE",
                    help="text file holding a tool's build options (FFmpeg)")
    ap.add_argument("--check", action="store_true", help="only check that every hosted tool has a notice")
    args = ap.parse_args(argv)

    if args.check:
        problems = check_folder(args.folder)
    else:
        spec_all = load_json(os.path.join(args.root, "tool-notices.json"))
        versions = load_json(args.versions or os.path.join(args.root, "versions.json"))
        options = {}
        for item in args.build_options:
            tool, _, path = item.partition("=")
            if os.path.isfile(path):
                with open(path, encoding="utf-8", errors="replace") as f:
                    options[tool] = f.read().strip()
        index, problems = build_notices(args.folder, spec_all, versions,
                                        fetch or make_fetcher(), options)
        if not problems:
            print("wrote %d notices" % len(index))
    for p in problems:
        print("error: " + p, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
