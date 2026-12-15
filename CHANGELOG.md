# Changelog

All notable changes to MeedyaDL-Tools will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- **Automated security and code checking** on `main`, `alpha`, `beta` and `release-candidate`: Dependabot version updates for GitHub Actions (weekly, grouped, 7-day cooldown, one entry per branch) with auto-merge once every check is green; CodeQL code scanning of the workflows; dependency review on PRs; one grouped PR per target branch for all dependency/security updates (new standing rule 13, also a rolling forward-port PR per branch); markdown lint (as NetPLAYERapp); forward-port of Dependabot security fixes from `main` to the other three branches; `SECURITY.md`; and a step-by-step guide to the GitHub settings only an owner can switch on (`docs/SECURITY_SETUP.md`)
- **potrace + VTracer**: compiled from source for MeedyaConverter vector tracing (Linux x86_64/aarch64, macOS aarch64 + x86_64), version-pinned, with source tarballs attached to each release
- **GNU ddrescue**: compiled from source (Linux x86_64) with its GPL source tarball attached to each release — first of the GPL optical-disc tools for MeedyaConverter
- **SHA256SUMS**: every release publishes a `SHA256SUMS` asset; macOS FFmpeg is now a real arm64 build plus x86_64
- **Model tier + effort standing rule**: gather (Sonnet/Haiku, Medium) → plan (Opus, High) → implement (Sonnet/Haiku, Medium), written by tier so any AI tool can follow it; paste-ready device-level text in `.claude/DEVICE_LEVEL_RULES.md`
- **AI tooling context**: `.claude/HANDOFF.md`, `.claude/STANDING_RULES.md`, `.claude/settings.json`, `.OpenAI/`, root `AGENTS.md`
- **9 new tools**: yt-dlp, aria2c, fpcalc, get_iplayer, Votify, gytmdl, gamdl, AMdecrypt, Wrapper
- **Expanded platform support**: Linux aarch64, Windows ARM64, macOS ARM (Apple Silicon), Linux armhf (Raspberry Pi)
- **PyInstaller builds**: Standalone executables for Python tools (Votify, gytmdl, gamdl) across all platforms
- **Multi-job CI workflow**: Parallel builds for binary downloads and Python tool compilation
- **CI triggers**: Push to main, PR with `update-tools` label, daily schedule, manual dispatch
- **GitHub Issue templates**: Bug report, feature request, tool update request
- **Pull request template**: Standardized PR checklist
- **Dependabot**: Automated GitHub Actions version updates
- **Documentation**: LICENSE.md, CHANGELOG.md, DEV_Status.md, .claude/CLAUDE.md
- **.gitignore**: Exclude build artifacts, OS files, local settings
- **.gitattributes**: Collapse .claude/ in GitHub UI, normalize line endings

### Fixed

- **FFmpeg macOS download**: the osxexperts.net lookup could kill the whole `download-binaries` job with no message (a failing `curl` inside a pipeline). It now reports why, and the arm64 builds fall back to martin-riedl.de when osxexperts.net is unreachable; every download is still checked to be a real arm64 Mach-O binary
- **MKVToolNix Linux x86_64**: the asset shipped only the four programs, which need libraries from inside the AppImage (Qt, Boost, FLAC, cmark, libdvdread, GMP, Vorbis/Ogg) and failed with "error while loading shared libraries" anywhere else. It now ships the unmodified programs in `libexec/`, the libraries they load in `lib/`, and launcher scripts at the root. Every build is checked from a clean unpack (`--version` must report the expected version and every library must come from `lib/` or the host's glibc/libstdc++/libgcc_s/zlib/GMP — the same host libraries the official AppImage expects); a failed check reports an `::error::` and publishes no asset
- **MKVToolNix macOS**: the asset had been missing from every release since at least 2026-09-01 while CI stayed green. Upstream moved its macOS DMGs to `macos/releases/<ver>/MKVToolNix-<ver>-<rev>-{arm64,x86_64,universal}.dmg`; the old `macos/MKVToolNix-<ver>.dmg` URL returns an empty file, and the step then exited 0 through its "no binaries found" branch. The DMGs are also LZFSE-compressed APFS images that the Linux extractors can't open. Now packaged in a new `mkvtoolnix-macos` job on `macos-latest` (hdiutil), with a SHA-256 check against upstream's `.sha256`, bundled libraries copied alongside the CLI tools, and a `--version` smoke test from a clean unpack
- **MKVToolNix "no binaries" paths**: no longer silent — macOS and Linux raise an `::error::` annotation (and produce no asset), Windows a `::warning::`

### Changed

- **MKVToolNix macOS assets**: `mkvtoolnix-macos-aarch64.tar.gz` is now a native Apple Silicon build (it used to hold the Intel build, run through Rosetta 2), and a new `mkvtoolnix-macos-x86_64.tar.gz` holds the Intel build. Upstream did not drop macOS: after a pause announced in April 2026, official notarised DMGs (arm64, x86_64, universal) are published again from v98/v99
- **CI schedule**: daily (06:00 UTC) smart rebuild — only tools whose upstream version changed are rebuilt
- **macOS FFmpeg**: a failure to fetch ffmpeg/ffprobe now fails the build instead of silently shipping a release without them; ffplay stays optional
- **macOS FFmpeg x86_64 source**: switched from evermeet.cx (HTTP 410 Gone since 2026-10-13 — releases since then had been carrying forward stale, mismatched macOS ffmpeg/ffprobe/ffplay) to ffmpeg.martin-riedl.de, with evermeet.cx kept as a fallback and a Mach-O architecture check on every macOS binary
- **Release assets**: `.tar.xz`, `.tar.lz` and `.tar.bz2` files are no longer silently dropped when assembling a release
- **populate.yml**: Complete rewrite from single-job to multi-job architecture
- **README.md**: Expanded with full tool listing, platform matrix, and usage instructions
- **Asset naming**: Standardized to `{tool}-{os}-{arch}.{ext}` convention

## [0.1.0] - 2026-02-22

### Added

- Initial repository setup
- Populate Tools workflow for FFmpeg, mp4decrypt, N_m3u8DL-RE, MP4Box
- Support for Linux x86_64, Windows x86_64, macOS (via Rosetta 2)
- Monthly automated updates
- Basic README documentation
