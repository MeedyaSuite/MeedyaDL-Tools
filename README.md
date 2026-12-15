# MeedyaDL-Tools

Pre-built external tool binaries for [MeedyaDL](https://github.com/MWBMPartners/MeedyaDL).

## Purpose

This repository serves as a **mirror** for external tool binaries that MeedyaDL depends on at runtime:

- **Fallback distribution** — When upstream sources are unavailable (404, timeout, naming changes), MeedyaDL falls back to downloading from this repo's `latest` release.
- **Installer bundling** — Release builds bundle these tools directly into MeedyaDL installers for a zero-download first-run experience.

## Hosted Tools

| Tool | Description | Upstream Source | License |
| ---- | ----------- | -------------- | ------- |
| **FFmpeg** | Media encoder/decoder | [BtbN/FFmpeg-Builds](https://github.com/BtbN/FFmpeg-Builds) | GPL v3 |
| **yt-dlp** | Video/audio downloader | [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) | Unlicense |
| **mp4decrypt** | MP4 DRM decryption | [Bento4 SDK](https://www.bok.net/Bento4/) | GPL v2 |
| **MP4Box** | MP4 multiplexer | [GPAC](https://gpac.io/) | LGPL v2.1 |
| **N_m3u8DL-RE** | HLS/DASH downloader | [nilaoda/N_m3u8DL-RE](https://github.com/nilaoda/N_m3u8DL-RE) | MIT |
| **aria2c** | Multi-protocol downloader | [aria2/aria2](https://github.com/aria2/aria2) | GPL v2 |
| **fpcalc** | Audio fingerprinting (AcoustID) | [acoustid/chromaprint](https://github.com/acoustid/chromaprint) | LGPL v2.1 |
| **get_iplayer** | BBC iPlayer downloader | [get-iplayer/get_iplayer](https://github.com/get-iplayer/get_iplayer) | GPL v3 |
| **Votify** | Spotify downloader | [glomatico/votify](https://github.com/glomatico/votify) | MIT |
| **gytmdl** | YouTube Music downloader | [glomatico/gytmdl](https://github.com/glomatico/gytmdl) | — |
| **gamdl** | Apple Music downloader | [glomatico/gamdl](https://github.com/glomatico/gamdl) | MIT |
| **AMdecrypt** | Apple Music decryption bridge | [glomatico/amdecrypt](https://github.com/glomatico/amdecrypt) | — |
| **Wrapper** | FairPlay DRM decryption server | [WorldObservationLog/wrapper](https://github.com/WorldObservationLog/wrapper) | MIT |
| **MediaInfo** | Media file metadata analysis | [MediaArea/MediaInfo](https://github.com/MediaArea/MediaInfo) | BSD-2-Clause |
| **OF-Scraper** | OnlyFans content downloader | [datawhores/OF-Scraper](https://github.com/datawhores/OF-Scraper) | GPL v3 |
| **MKVToolNix** | MKV muxing/editing suite | [mkvtoolnix.download](https://mkvtoolnix.download/) | GPL v2 |
| **dovi_tool** | Dolby Vision metadata tool | [quietvoid/dovi_tool](https://github.com/quietvoid/dovi_tool) | MIT |
| **hdr10plus_tool** | HDR10+ metadata tool | [quietvoid/hdr10plus_tool](https://github.com/quietvoid/hdr10plus_tool) | MIT |
| **iamfdec** | IAMF reference decoder (not hosted yet, see below) | [AOMediaCodec/libiamf](https://github.com/AOMediaCodec/libiamf) | BSD 3-Clause Clear |

## Platform Support

| Tool | Linux x86_64 | Linux aarch64 | Linux armhf | Windows x64 | Windows ARM64 | macOS ARM |
| ---- | :---: | :---: | :---: | :---: | :---: | :---: |
| FFmpeg | Y | Y | — | Y | — | Y |
| yt-dlp | Y | Y | — | Y | Y | Y |
| mp4decrypt | Y | — | — | Y | — | Y |
| MP4Box | Y | — | — | Y | — | Y |
| N_m3u8DL-RE | Y | Y | — | Y | Y | Y |
| aria2c | Y | — | — | Y | — | Y |
| fpcalc | Y | Y | — | Y | — | Y |
| get_iplayer | Y* | Y* | Y* | Y** | — | Y* |
| Votify | Y | Y | — | Y | — | Y |
| gytmdl | Y | Y | — | Y | — | Y |
| gamdl | Y | Y | — | Y | — | Y |
| AMdecrypt | Y | Y | — | Y | Y | Y |
| Wrapper | Y | — | — | — | — | — |
| MediaInfo | Y | Y | — | Y | Y | Y |
| OF-Scraper | Y | Y | — | Y | — | Y |
| MKVToolNix | Y | — | — | Y | — | Y*** |
| dovi_tool | Y | Y | — | Y | Y | Y (universal) |
| hdr10plus_tool | Y | Y | — | Y | Y | Y (universal) |

**Y** = pre-built binary &nbsp; **Y*** = Perl script (requires Perl runtime) &nbsp; **Y**** = Windows installer &nbsp; **Y***** = x86_64 via Rosetta 2 &nbsp; **Y (universal)** = one build for both arm64 and x86_64, asset name ends `macos-universal` &nbsp; **—** = not available

## Asset Naming Convention

```text
{tool_id}-{os}-{arch}.{ext}
```

| Component | Values |
| --------- | ------ |
| `tool_id` | `ffmpeg`, `yt-dlp`, `mp4decrypt`, `mp4box`, `nm3u8dlre`, `aria2c`, `fpcalc`, `get_iplayer`, `votify`, `gytmdl`, `gamdl`, `amdecrypt`, `wrapper`, `mediainfo`, `ofscraper`, `mkvtoolnix`, `dovi_tool`, `hdr10plus_tool` |
| `os` | `linux`, `windows`, `macos` |
| `arch` | `x86_64`, `x86`, `aarch64`, `armhf`, `universal` (macOS arm64 + x86_64 in one file) |
| `ext` | `.tar.gz` (Linux/macOS), `.zip` (Windows), `.exe` (installers) |

## Releases

Each build creates a **date-stamped release** (e.g. `2026-02-25`) containing all tool binaries. The `latest` tag always points to the most recent build.

- **Date-stamped releases** — Permanent snapshots you can pin to (e.g. `2026-02-25`)
- **`latest` release** — Always updated to point to the newest build

## Automation

The **Populate Tools** workflow automatically:

1. **Checks upstream versions** against `versions.json` (on scheduled runs, only yt-dlp is rebuilt)
2. Downloads latest binaries from upstream sources
3. Builds Python tools (Votify, gytmdl, gamdl, OF-Scraper) via PyInstaller for each platform
4. Repackages everything with standardized names
5. Creates a date-stamped release and updates the `latest` tag
6. Commits updated `versions.json` back to the repository

### Triggers

| Trigger | How | When to use |
| ------- | --- | ----------- |
| **Manual dispatch** | GitHub > Actions > Populate Tools > "Run workflow" | A specific tool was updated upstream |
| **Push to main** | Automatic on every commit to main | Workflow/config changes |
| **PR with label** | Add `update-tools` label to a PR | Testing workflow changes before merging |
| **Daily schedule** | Automatic every day at 06:00 UTC | Publishes new yt-dlp releases only; all other tools are carried forward |

### Weekly upstream check (one grouped pull request)

The **Check Upstream Versions** workflow runs every Monday at 07:00 UTC (and on demand from the Actions tab). It looks up the newest upstream release of every tool listed in `upstream-sources.json` and compares it with `versions.json`, which holds the **approved** versions. If anything is new it opens **one** pull request on the branch `tools/grouped-updates`, with every new version in a table and a changelog link for each tool.

- **Only yt-dlp publishes by itself** (owner decision D-426). The daily run rebuilds and publishes yt-dlp and carries every other tool forward unchanged.
- Every other tool is rebuilt and published only after a person merges the weekly pull request (the merge to `main` runs **Populate Tools**) or runs it by hand. That rebuild fetches each upstream's newest release; it is not pinned to the version numbers in the pull request.
- The workflow never merges, never tags or publishes, and never pushes to `main`.
- The update branch belongs to the automation. Each run rebuilds it from `main` and force-pushes it, so a commit added to it by hand is overwritten. If the pull request is closed without merging while updates are still pending, the next run opens a new one.
- If a tool cannot be checked (upstream down, rate limit), the run turns red and the pull request description carries a warning. Nothing is overwritten with a guess.
- `dovi_tool` and `hdr10plus_tool` are now packaged here (see below). FFmpeg, FDK AAC, Opus and zimg source versions are tracked by FFmpeg-complete, not here. FDK AAC and xHE-AAC encoder binaries are never hosted here.
- The check is `scripts/check_updates.py` (standard library only). Run its offline tests with `python3 -m unittest discover tests`.
- The repository setting Settings > Actions > General > "Allow GitHub Actions to create and approve pull requests" is needed for the workflow to open the pull request. The owner has not decided it yet, so it is left off.
- Dependabot (GitHub Actions only) is set up so version updates and security updates each arrive as one pull request.

### dovi_tool, hdr10plus_tool and iamfdec (issue #32)

- **dovi_tool and hdr10plus_tool** are downloaded from the upstream releases at github.com/quietvoid (MIT licence). Upstream publishes ready-made programs for Linux (static), Windows and a universal macOS build, so nothing is compiled here. `scripts/package_quietvoid.py` checks every download against the SHA-256 that GitHub records for the file (or a `.sha256` file upstream publishes beside it) and **refuses to host a file with no upstream checksum or a mismatch**. Each repacked asset also gets its own `.sha256` file. Like every tool except yt-dlp, they publish only after the weekly pull request is merged or on a manual run.
- **iamfdec** (the IAMF reference decoder, built without AAC code and without its headphone renderer) is **not hosted yet**. The build job exists in `populate.yml` but is switched off. It needs our own MIT-licensed replacement for one upstream routine (`convex_hull_mw.c`, MeedyaMuxer decision D-312), which today lives only in the private MeedyaMuxer repository, and the owner has not decided to publish it here. The job has also never been run. It starts only when the repository variable `ENABLE_IAMFDEC_BUILD` is set to `yes`.
- **Fraunhofer FDK AAC and xHE-AAC encoders are never hosted here.**

### Licence notices (issue #35)

Every release carries a `NOTICE-<tool>.txt` file for each hosted tool, plus `NOTICES.json` (an index), so apps can build their Credits pages from them instead of writing text by hand. Each notice gives the tool's name, exact version, upstream link, source link where the licence needs one, licence name and the full licence text. The FFmpeg notice also records the build options of the Linux x86_64 build (the other FFmpeg builds come from other builders and may differ).

- The details for each tool are in [`tool-notices.json`](tool-notices.json). `scripts/make_notices.py` downloads the licence text from upstream and writes the notices during the release job, so they are renewed every release, including for tools that were carried forward.
- **The workflow fails before anything is released** if a hosted tool has no entry in `tool-notices.json`, its licence text cannot be downloaded, or a notice file is missing or empty. To host a new tool, add its entry first.
- Two tools, gytmdl and AMdecrypt, publish no licence at all upstream. Their notices say so plainly. Check the right to redistribute them.
- Offline tests: `python3 -m unittest discover tests`.

### What "approved" means today

The weekly pull request is meant to be the owner's approval of new versions. Today that approval is only partly real. Merging the pull request approves the version numbers written in `versions.json`, but the rebuild that follows the merge downloads whatever each upstream project calls its newest release at the moment the build runs. If an upstream publishes a newer release between the weekly check and the merge, that newer release is what gets built and published, and `versions.json` is then rewritten to match what was actually fetched. So "approved" means "the newest at the moment of the merge", not "the exact versions in the pull request". Pinning the build to the approved versions is not done yet; it is tracked as a separate issue.

### How to update when an upstream tool releases a new version

No code changes are needed. The workflow always fetches the **latest** version from each upstream source. Simply:

1. Go to **Actions** > **Populate Tools** > **Run workflow**
2. Click the green **Run workflow** button
3. Wait for the build to complete (~6 minutes)
4. A new date-stamped release will appear with the updated tools

## Usage

Download assets from the [latest release](../../releases/tag/latest), or pin to a specific date:

```bash
# Always get the newest build
curl -fL -o yt-dlp.tar.gz \
  "https://github.com/MeedyaDL/MeedyaDL-Tools/releases/download/latest/yt-dlp-linux-x86_64.tar.gz"

# Pin to a specific date
curl -fL -o yt-dlp.tar.gz \
  "https://github.com/MeedyaDL/MeedyaDL-Tools/releases/download/2026-02-25/yt-dlp-linux-x86_64.tar.gz"
```

## Contributing

1. Fork and create a branch
2. Make your changes
3. Add the `update-tools` label to your PR to trigger a test build
4. Submit for review

See [DEV_Status.md](DEV_Status.md) for current build status and known issues.

## License

The automation code in this repository is MIT licensed. Bundled tool binaries are redistributed under their respective upstream licenses. See [LICENSE.md](LICENSE.md) for full details.
