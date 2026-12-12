+++
id = "2026-12-12-published-02a1"
title = "AstroFairy 0.2.0a1 publication and download checks"
recorded_at = "2026-12-12T12:38:37+00:00"
occurred_on = "2026-12-12"
kind = "checkpoint"
topics = ["evidence", "release"]
baseline_commit = "98987124798cdcc1c92a0cdda02d271d663e527f"
state_sha256 = "efab9b2b371a5d9e081818bc7750d40f6b8818aa5fac7360708d440b200c6462"
+++

# AstroFairy 0.2.0a1 publication and download checks

## Context and scope

The maintainer authorized push and release. GitHub published v0.2.0a1 as an Alpha prerelease at 2026-12-12T12:34:46Z. The annotated tag resolves to 98987124798cdcc1c92a0cdda02d271d663e527f.

## Work and observations

Main and tag CI passed on Ubuntu and Windows. Three clean package installs, five source layouts and five fixed-tag layouts passed. Each of the four draft and public downloads matched the verified local bytes.

## Decisions and reasons

Keep the tag and attachments fixed. Register the public bytes separately from the private execution evidence. Use a fresh state directory for the new formats.

## Uncertainty and remaining work

The original Windows tag test measured 312 ms remaining against a 300 ms assertion. The same test passed unchanged on rerun. The exact timing cause remains open. Protected viewer and file sharing require Linux. These observations do not measure real model or native application behavior.

## Continuation

Track the clock-sensitive assertion separately from real lock recovery. Preserve the originals and use a new version for any subsequent product correction.

## References

[Release](https://github.com/Etoileint/AstroFairy/releases/tag/v0.2.0a1) · [Publication audit](../../../audit/changes/2026-12-12_v0.2.0a1-published.md) · [Evidence acquisition](../../evidence.md)
