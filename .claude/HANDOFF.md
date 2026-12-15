# Handoff — MeedyaDL-Tools

**Read this first in any new session.** Then read
[`STANDING_RULES.md`](STANDING_RULES.md) and [`CLAUDE.md`](CLAUDE.md).

Last updated: 2026-12-14 (security and code checking added)

---

## Latest status (2026-12-15): PR #31 merged into `alpha` (`08d45d1`)

- Merged with all 17 checks green. Post-merge runs on `alpha` (Lint Workflows,
  CodeQL, Lint Markdown) all passed. Populate Tools does not run on `alpha`.
- Owner enabled the dependency graph, Dependabot alerts and Dependabot security
  updates (0 open alerts). Secret scanning + push protection still read as
  disabled via the API: owner to confirm (`docs/SECURITY_SETUP.md` 2.2).
- The FFmpeg macOS step was failing because `www.osxexperts.net` no longer
  resolves in DNS; arm64 builds now come from martin-riedl.de (verified arm64).
  Consider removing the dead osxexperts code path.
- **Nothing is live until `alpha` is merged into `main`** (Dependabot reads its
  config from `main`; that merge also triggers the full Populate Tools build
  and release). Not done: needs the owner's go-ahead.
- Standing rules 3 (model/effort), 12 (fallback) and 13 (one PR per target
  branch) are in `STANDING_RULES.md`; the device-level text in
  `DEVICE_LEVEL_RULES.md` is still not installed on any machine (task 6).
- The repo is now `MeedyaSuite/MeedyaSuite-tools`. Work branch restarted from
  `alpha`; no open PR.

## Earlier change — automated security and code checking (2026-12-14)

- Owner asked for Dependabot, CodeQL and any free GitHub checks, covering
  `alpha`, `beta` and `release-candidate` as well as `main`, modelled on
  MeedyaDL and iHymns. Added on branch `claude/kind-goodall-ygobby`:
  `.github/dependabot.yml` (4 entries), `codeql.yml`, `dependency-review.yml`,
  `dependabot-auto-merge.yml`, `forward-port-security.yml`, `lint-markdown.yml`
  (+ `.markdownlint-cli2.jsonc`), `SECURITY.md`, `docs/SECURITY_SETUP.md`.
  Owner said yes to the PR; it is PR to `alpha` with the `update-tools` label.
  NetPLAYERapp and Go2My.Link (private) use Dependabot + actionlint + language
  linters only, no CodeQL: markdown lint was the one check we lacked.
- **Repo settings could NOT be changed from here**: the proxy returns 403 for
  every settings write. The owner must switch on Dependabot alerts + security
  updates, secret scanning + push protection, private vulnerability reporting
  and "Allow GitHub Actions to create and approve pull requests"
  (`docs/SECURITY_SETUP.md` section 2). Task 10 below.
- `beta` and `release-candidate` do not exist on the remote yet; the config
  already names them and skips them until they do.
- Dependabot reads its config only from `main`, so nothing is live until
  `alpha` is merged to `main`. The new workflows have never run: check the PR's
  CodeQL, Dependency Review and Lint Workflows runs by reading the logs.
- 2026-12-14: owner started a 30-day GitHub Advanced Security trial. Still
  could not be activated from here (settings writes blocked; org endpoints
  blocked). Dependabot alerts API now answers (0 alerts); secret scanning shows
  disabled; dependency graph still off (Dependency Review 403). A grep of all
  294 commits for tokens/keys found nothing (stopgap, not a replacement).
- 2026-12-15: **the repo was renamed to `MeedyaSuite/MeedyaSuite-tools`** (old
  `MeedyaDL-Tools` redirects, but the API proxy rejects the redirect). Sessions
  must attach the new name (`add_repo`, push) and re-subscribe to PR #31; the
  local `origin` was switched to the new URL. Docs still say MeedyaDL-Tools.
- 2026-12-15: FFmpeg macOS step fixed (osxexperts lookup no longer fatal and
  silent; arm64 falls back to martin-riedl.de). Needs a CI run to confirm.
- Unverified until the first Dependabot PR: that Populate Tools runs on a
  Dependabot PR with a read-only token, and that auto-merge merges it.

- 2026-12-14: new standing rule 13 (owner): all dependency/security updates
  for one target branch go in ONE PR, to avoid merge races. Applied in
  `dependabot.yml` (group `*`, limit 1 per branch, grouped security updates on
  main) and `forward-port-security.yml` (one rolling PR per branch). Device
  level text is in `.claude/DEVICE_LEVEL_RULES.md`, **not installed anywhere
  yet**. That file had been missing since the model/effort rule: `.gitignore`
  excluded it, so commit `21a4307` never contained it (fixed now).

## Earlier change — model tier + effort standing rule (2026-11-18)

- Owner asked for a new standing rule: **gather** with Sonnet/Haiku at Medium
  effort, **plan and analyse** with Opus at High, **implement** with
  Sonnet/Haiku at Medium. It is in `STANDING_RULES.md` rule 3 (a phase table),
  written by *tier, not name* so Codex, Ollama, Kimi, Grok, Gemini and other
  tools can follow it. Pointers added in root `AGENTS.md`, `.OpenAI/AGENTS.md`
  and `.claude/CLAUDE.md`.
- **Device level is NOT done and cannot be done from a cloud session** (no
  computer attached; a home-folder config isn't reachable). Paste-ready text and
  the list of target files is in `DEVICE_LEVEL_RULES.md` — the owner pastes it
  into each tool's global instructions (task 6 below).
- Rule 3 still says Opus *may* implement when the plan calls the build complex
  (kept from the old wording). Owner to say if that exception should go.
- Work is on branch `claude/kind-goodall-ygobby`, restarted from `alpha`
  (`b48141d`) after PR #30 merged. No PR opened yet (rule 11: one PR, opened
  when the owner asks).

## Previous task — consolidated MKVToolNix Linux + macOS PR (merged)

- **Branch:** `claude/kind-goodall-ygobby`, targeting `alpha` through **one**
  PR with the `update-tools` label. On 2026-10-26 the owner asked for PR #28
  (macOS, branch `claude/great-galileo-116la9`) and PR #29 (Linux, this
  branch) to be merged into a single PR to avoid merge races; both were closed
  in favour of the consolidated PR and #28's branch was deleted (its commit
  `2e028d5` is merged into this branch). **Merged into `alpha` on 2026-10-26
  (`b48141d`)**; the only run it started was Lint Workflows, which passed.
- **Conflict resolution:** the Linux AppImage step keeps this branch's version
  (it already fails loudly); the macOS job, Windows `::warning::`, and
  `upload-release` wiring come from #28; docs merged by hand (DEV_Status now
  has separate Linux and macOS rows).
- **Consolidated PR:** #30. CI on `00bc4b4` (runs 40338079628 + 40337914361,
  actionlint runs 40338066963 etc.) all green, step logs read:
  - Linux: 22 libs bundled, all four tools `v103.0 ('The Darkness') 64-bit`
    from a clean unpack, 24 MB, GLIBC_2.28 / GLIBCXX_3.4.21.
  - macOS arm64 (`MKVToolNix-103.0-1-arm64.dmg`) and x86_64
    (`MKVToolNix-103.0-1-x86_64.dmg`, via Rosetta 2): SHA-256 verified, only
    `libs/libQt6Core.6.dylib` bundled (`@executable_path/libs/`), all four
    tools `v103.0` from a clean unpack; 11 MB / 12 MB.
  - Windows: `mkvtoolnix-windows-x86_64.zip` 35 MB.
- **Not done:** branch `claude/great-galileo-116la9` (old #28) could not be
  deleted from the session (git proxy only allows pushes to the session's own
  branch). Its commit is merged here — the owner can delete it on GitHub.
- **After merge:** pushes to `alpha` do not run Populate Tools (only `main`
  does), so nothing is released until `alpha` → `main`.

### MKVToolNix Linux asset

- **Problem:** `mkvtoolnix-linux-x86_64.tar.gz` held only the four programs
  copied out of the AppImage. They need Qt 6, Boost, FLAC, cmark, libdvdread,
  GMP, Vorbis/Ogg from inside the AppImage (plus an RPATH pointing at the
  upstream build machine), so they fail with "error while loading shared
  libraries". Reproduced locally on Ubuntu 24.04 with the current `latest`
  asset: `./mkvmerge --version` → exit 127, `libboost_filesystem.so.1.85.0`
  missing.
- **MeedyaDL check:** MeedyaDL (`main`, `alpha`, `work-in-progress`) does not
  use MKVToolNix yet. Its mirror installer unpacks a tarball into
  `tools/<tool_id>/` and expects programs at the top level, so the top level
  must keep `mkvmerge` etc.
- **Fix (in `download-binaries`, step "MKVToolNix: Linux x86_64 (AppImage)"):**
  the unmodified programs go in `libexec/`, every library `ldd` says they load
  from the AppImage goes in `lib/` (glibc, libstdc++, libgcc_s and zlib are left
  to the host), and a small `/bin/sh` launcher at the top level sets
  `LD_LIBRARY_PATH` and runs the real program. No `patchelf`, so LICENSE.md's
  "unmodified" wording still holds (a note about the bundled libraries was
  added). The tarball is unpacked fresh and checked: every library must come
  from `lib/` or the host set, and `--version` must report `v<ver>` (also via a
  symlink). Any failure → `::error::`, run-summary line, no asset (EXIT trap),
  `continue-on-error` kept — same pattern as the macOS job in PR #28.
- **CI run 1 (run 40331555265, commit e262668):**
  - Old `latest` asset on `ubuntu-latest`: `./mkvmerge --version` → exit 127;
    `libboost_filesystem.so.1.85.0`, `libFLAC.so.8`, `libQt6Core.so.6`,
    `libcmark.so.0.28.3`, `libdvdread.so.4` not found. Original bug confirmed.
    The temporary check step has now been removed.
  - New step stopped with `::error::` and produced no asset (as designed):
    `libgmp.so.10` is **not inside the AppImage** — upstream expects the host to
    provide it. The job still showed green because of `continue-on-error`.
  - The step now lists every such library at once (and what it bundled).
- **CI run 2 (run 40333164882, commit 3380cd2):** bundled 22 libraries
  (FLAC, Qt6Core, Boost atomic + filesystem, cmark, libdvdread, libffi, GLib +
  gthread, GnuTLS, Nettle/hogweed, ICU data/i18n/uc 56, libidn2, Ogg,
  p11-kit, PCRE, libtasn1, libunistring, Vorbis). Only `libgmp.so.10` is left
  to the host. Decision: treat GMP as host-provided, like the upstream
  AppImage does (added to `HOST_LIBS`, README + LICENSE.md updated with the
  real bundled list). Copying the runner's Ubuntu GMP was rejected: it mixes
  non-upstream builds into the tarball.
- **CI run 3 (run 40334308316, commit 12e2736):** passed. From a clean
  unpack all four tools print `v103.0 ('The Darkness') 64-bit`, also through
  a symlink. Tarball 24 MB; needs glibc ≥ 2.28 and GLIBCXX_3.4.21 (README +
  DEV_Status updated).

## Background

- **`alpha` branch:** created from `main` on 2026-10-26 (it did not exist
  before). Pushes to `alpha` do **not** cut a release — only pushes to `main`
  do. Getting the work released means a later `alpha` → `main` merge.
- **Branch clean-up (2026-10-26):** five older branches were merged into the
  working branch and then deleted. Nothing from them was dropped, except the
  one file noted below.

| Old branch | What it held | Status of the work |
| ---------- | ------------ | ------------------ |
| `feat/vector-tracing-tools` (PR #26) | Builds potrace + vtracer from source for MeedyaConverter | Complete. Its CI build was checked: real binaries on all 3 runners |
| `feat/gpl-disc-tools` (PR #25) | GPL optical-disc tools — ddrescue built from source + source archive; cdrdao/cdparanoia/wodim pinned only | ddrescue done; the other three are still to do (see `DEV_Status.md`) |
| `feat/macos-arm64-ffmpeg-and-sha256sums` | Follow-up commit pushed 3 minutes *after* PR #20 merged, so it never reached `main`: macOS ffmpeg/ffprobe failure now fails the build; ffplay stays optional | Complete |
| `chore/claude-config-recovery-2026-07-20` | `.claude/settings.json` (turns on the `dev-team` plugin) + `.claude/settings.local.json` | `settings.json` kept. `settings.local.json` **not** kept: it is a personal, machine-specific permissions file (old Mac paths, one-off commands) that `.gitignore` deliberately keeps out of git. It is still in commit `609c856` if ever wanted |
| `claude/upbeat-wright-178l0v` | Standing rules, this handoff, Codex/OpenAI context | Complete (this file has since been rewritten) |

### Fixes made while joining the branches

- PR #25 + PR #26 both added version pins in the same places — kept both.
- ddrescue is now wired into `check-versions` like potrace/vtracer (it used to
  rebuild on every run, and the daily `versions.json` auto-commit would have
  silently removed its entry).
- cdrdao / cdparanoia / wodim removed from `versions.json` (they are not built
  yet; the daily auto-commit would have removed them anyway). Their pins stay in
  the `env:` block.
- The release "flatten" step now keeps `.tar.lz` files (fix from PR #26). Without
  it, PR #25's `ddrescue-<ver>.src.tar.lz` GPL source archive would have been
  silently left out of every release.
- New job uses `actions/checkout@v7.0.1`, matching the rest of the workflow.
- Docs: README, DEV_Status (table column count fixed), LICENSE.md, CHANGELOG,
  CLAUDE.md updated for the 3 new tools.
- **macOS Intel FFmpeg source replaced.** The first CI run of the consolidated
  PR showed evermeet.cx returning HTTP 410 (Gone). Checking `main`'s logs: it has
  failed every run since 2026-10-13, but `main` hid it (`continue-on-error`) and
  each release carried forward old macOS ffmpeg/ffprobe/ffplay copies from
  different dates. x86_64 now comes from ffmpeg.martin-riedl.de (evermeet.cx
  kept as fallback), and each macOS binary is checked to be the right
  architecture before packaging.

### MKVToolNix macOS fix (from PR #28, now in the consolidated branch)

- **Problem:** `mkvtoolnix-macos-*.tar.gz` had been missing from every release
  since at least 2026-09-01, yet CI stayed green. The old URL
  `mkvtoolnix.download/macos/MKVToolNix-<ver>.dmg` now returns an empty file,
  and the step's "no binaries found" branch exited 0.
- **Upstream did NOT drop macOS.** A pause was announced in April 2026, but
  community maintainers (corticalcode, touchstone64) restored official,
  notarised DMGs from v98/v99. They live at
  `macos/releases/<ver>/MKVToolNix-<ver>-<rev>-{arm64,x86_64,universal}.dmg`
  with `.sha256` files. `<rev>` is a repackaging number (starts at 1).
- **Why a new macOS job:** the DMGs are LZFSE-compressed APFS images. 7-Zip
  23.01, bsdtar and dmg2img on Linux can't read them (checked locally against
  an equivalent community DMG). The new `mkvtoolnix-macos` job runs on
  `macos-latest` and uses `hdiutil`.
- **What it does:** finds the newest DMG revision, checks SHA-256, copies
  mkvmerge/mkvextract/mkvpropedit/mkvinfo plus any bundled libraries they load,
  checks the CPU type, then runs `--version` from a clean unpack (x86_64 through
  Rosetta 2). Any failure gives an `::error::` annotation plus a run-summary
  line, and no asset. The step keeps `continue-on-error`, so one missing asset
  never blocks the rest of the release.
- **Assets:** `mkvtoolnix-macos-aarch64` (now native; it used to hold the
  Intel build) and new `mkvtoolnix-macos-x86_64`.
- **Still to check on the PR run:** the step log, not just the job status. If
  a library loads from `Contents/Frameworks` (outside `Contents/MacOS`), the
  step fails on purpose with a clear message and the packaging layout needs
  adjusting.

## Task queue

| # | Task | Status |
| - | ---- | ------ |
| 1 | Consolidate old branches + PRs #25/#26 into one WIP branch | ✅ Done |
| 2 | Open the consolidated PR to `alpha`, get CI green, merge | ✅ Done (PR #27 merged) |
| 2a | MKVToolNix macOS: restore the asset, make failures loud (was PR #28) | ✅ Passed on CI (run 40338079628, both arches); in PR #30 |
| 3 | GPL disc tools: cdrdao, cdparanoia, wodim (Linux), one at a time, each confirmed on CI | ⏳ Not started |
| 4 | GPL disc tools: macOS builds (reuse the `build-tracing-tools` macOS pattern) | ⏳ Not started |
| 5 | Thorough documentation pass (CHANGELOG history still says "monthly schedule") | ⏳ Not started |
| 6 | Device-wide rules on the owner's own machines: the AI fallback rule (12) and the model/effort rule (3) — paste-ready text for the second is in `DEVICE_LEVEL_RULES.md` | ❓ Owner to do locally |
| 7 | MKVToolNix Linux asset: bundle libraries + launchers, clean-unpack smoke test (was PR #29) | ✅ Passed on CI (run 40334308316); now in the consolidated PR |
| 8 | Consolidated PR #30 (#28 + #29) → green → merge to `alpha` → watch post-merge Actions | ✅ Merged `b48141d`; Lint passed. Release needs `alpha` → `main` |
| 9 | Model tier + effort standing rule, repo level | ✅ Done on branch `claude/kind-goodall-ygobby` (not yet in a PR) |
| 10 | Security and code checking: merged to `alpha` (PR #31); owner enabled graph/alerts; still to do: secret scanning + push protection, merge `alpha` to `main`, confirm Dependabot's first runs | ⏳ Merged to `alpha`; `main` merge pending |

Open issues: #19 (publish SHA256SUMS — done on `main` by PR #20, could be
closed), #17 (add rclone), #16 (MeedyaSuite org secrets), #8 (automatic
upstream version checking — largely done by the `check-versions` job).

## How to pick up in a fresh session

1. `git fetch origin && git checkout claude/kind-goodall-ygobby && git pull`
   (if that branch has been merged and deleted, start a new branch from `alpha`).
2. Read this file, then `STANDING_RULES.md`, then `CLAUDE.md`.
3. Carry on with the task queue from the first unfinished item.
4. Keep this file updated as you go.
