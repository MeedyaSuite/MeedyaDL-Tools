# Security Policy

## What this repository is

MeedyaDL-Tools mirrors pre-built third-party tool binaries (FFmpeg, yt-dlp,
MKVToolNix and others) for [MeedyaDL](https://github.com/MWBMPartners/MeedyaDL)
and MeedyaConverter. It contains no application code, only CI workflows,
documentation and configuration.

## Supported versions

Only the newest release (the one tagged `latest`) is supported. Older
date-stamped releases are kept as pinnable snapshots and are **not** patched.

## Reporting a vulnerability

Please report it **privately** rather than in a public issue:

1. Open the repository's **Security** tab.
2. Choose **Report a vulnerability** (GitHub private vulnerability reporting).

If that option is not available, open a public issue that says only "security
contact needed" (no details) and a maintainer will arrange a private channel.

Useful things to include: the affected tool and platform, the version, how to
reproduce it, and a link to the upstream advisory if one exists.

## What counts

| In scope | Out of scope |
| -------- | ------------ |
| A weakness in this repo's workflows (script injection, leaked tokens, over-broad permissions) | A bug in an upstream tool itself with no packaging cause (report it upstream) |
| A mirrored binary that is tampered with, or does not match its upstream source or checksum | Vulnerabilities in tools we do not host |
| A mirrored tool with a known upstream security fix that we have not yet picked up | |

For a vulnerability in an upstream tool, please still tell us (privately): the
daily build picks up new upstream versions by itself, but a pinned tool
(potrace, vtracer, ddrescue) only changes when we bump it by hand.

## What to expect

We aim to acknowledge a report within 7 days. A fix is normally a rebuilt
release, and the CHANGELOG records it.

## Automated checks

Dependabot, CodeQL and dependency review run on `main`, `alpha`, `beta` and
`release-candidate`. See [`docs/SECURITY_SETUP.md`](docs/SECURITY_SETUP.md).
