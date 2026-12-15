# MeedyaDL-Tools — Claude Context

## Purpose

Mirror repository for external tool binaries used by [MeedyaDL](https://github.com/MWBMPartners/MeedyaDL). No application source code — only CI workflows, documentation, and configuration.

## Architecture

- All tool binaries live in GitHub Release assets (date-stamped + `latest` tag), not in the git tree
- `populate.yml` is the core file (~1340 lines) — 4-job workflow:
  1. **check-versions** — compares upstream versions against `versions.json`; on schedule only rebuilds changed tools; on push/dispatch forces full rebuild
  2. **download-binaries** — downloads pre-built tools from upstream (per-tool `if:` conditions skip unchanged tools)
  3. **build-python-tools** — builds Votify/gytmdl/gamdl/OF-Scraper via PyInstaller across 4 platform matrix runners
  4. **upload-release** — carries forward unchanged assets from previous release, creates date-stamped release + updates `latest` tag, auto-commits `versions.json`
- `versions.json` tracks last-packaged upstream versions (auto-committed by CI with `[skip ci]`)

## Tools Mirrored (18)

FFmpeg, yt-dlp, mp4decrypt, MP4Box, N_m3u8DL-RE, aria2c, fpcalc, get_iplayer, Votify, gytmdl, gamdl, AMdecrypt, Wrapper, MediaInfo, OF-Scraper, MKVToolNix, dovi_tool, hdr10plus_tool (iamfdec: build job present but switched off, issue #32)

## Asset Naming

`{tool_id}-{os}-{arch}.{ext}` — e.g. `yt-dlp-linux-x86_64.tar.gz`, `mediainfo-windows-aarch64.zip`

## Conventions

- Shell steps: `set -euo pipefail`
- Downloads: `curl -fL --retry 3`
- Progress logging: `→` start, `✓` success, `⚠` warning
- Unreliable platforms: `continue-on-error: true`
- Markdown tables: spaces around pipes (MD060 linter rule)
- CI auto-commits: `[skip ci]` suffix to avoid retriggering

## Releases

- Date-stamped releases (e.g. `2026-03-27`) are marked as GitHub "Latest"
- `latest` tag release created with `--latest=false` for stable download URLs
- On multiple runs per day, tags get `.N` suffix (e.g. `2026-03-27.2`)

## Triggers

| Trigger | Behaviour |
| ------- | --------- |
| Push to main | Full rebuild of all tools |
| Manual dispatch | Full rebuild of all tools |
| PR with `update-tools` label | Full rebuild (test only, no release) |
| Daily schedule (06:00 UTC) | yt-dlp only; all other tools carried forward (D-426) |

## Key Files

| File | Purpose |
| ---- | ------- |
| `.github/workflows/populate.yml` | Main CI workflow |
| `versions.json` | Last-packaged upstream version tracker |
| `README.md` | Public docs with tool/platform matrix |
| `DEV_Status.md` | Build status and known limitations |
| `LICENSE.md` | MIT for repo + per-tool upstream licenses |
| `.github/dependabot.yml` | GitHub Actions version updates (monthly) |

## Weekly upstream check (issue #33, owner decision D-426)

`.github/workflows/check-upstream.yml` runs `scripts/check_updates.py` weekly and opens at most one grouped pull request on `tools/grouped-updates` (force-pushed each run). It never merges or pushes to `main`. `upstream-sources.json` says where to look; `versions.json` holds the approved versions and is what that pull request bumps. The daily schedule in `populate.yml` rebuilds and publishes only yt-dlp; every other tool is rebuilt only on push to main or a manual run. FFmpeg, FDK AAC, Opus and zimg sources are tracked by FFmpeg-complete, not here; FDK AAC / xHE-AAC binaries are never hosted.

## Licence notices (issue #35)

`tool-notices.json` holds each tool's name, upstream link and licence; `scripts/make_notices.py` writes `NOTICE-<tool>.txt` and `NOTICES.json` into every release in the `upload-release` job and fails the workflow if a hosted tool lacks one. A new tool needs an entry there before it is hosted. `scripts/package_quietvoid.py` packages dovi_tool and hdr10plus_tool and refuses downloads with no upstream checksum. Tests: `python3 -m unittest discover tests`.
