+++
id = "2026-12-12-release-candidate-ready"
title = "0.2.0a1 frozen local candidate and publication handoff"
recorded_at = "2026-12-12T04:17:47+00:00"
occurred_on = "2026-12-12"
kind = "handoff"
topics = ["development-continuity", "kernel-process", "release"]
baseline_commit = "feccac8dd5263b20b093aad3b8a07ade29a2576c"
state_sha256 = "55eea3f0d6022ca47cc6e176df7030b76c0582953bf905cdeb192cea73a9cb46"
+++

# 0.2.0a1 frozen local candidate and publication handoff

## Context and scope

The maintainer requested every preparation before formal publication and asked whether the architecture
upgrade should leave the unreleased 0.1.0a5 series. The executor prepared 0.2.0a1 as a reversible choice:
0.2 identifies the unified process-graph architecture series; a1 preserves Alpha maturity. Version adoption
and public release remain maintainer decisions. The organizational workspace remained read-only.

## Work and observations

Frozen commit: `feccac8dd5263b20b093aad3b8a07ade29a2576c`; tree:
`d15b708396af9fbd7e24643c093e028ad21f1ec1`. The complete unbypassed commit hooks passed 512 runtime
cases (510 passed, two conditional skips), 103 developer cases and every canonical/static gate.
The final reviewed 29615 source/index files (4798 unique blobs) agree byte for byte.
Repository-owned frozen build/verify/smoke/install/report passed: 3802 mappings, three fresh artifact
installations and five copied layouts with 118 matching files each, actual CLI and BagIt delivery.

The earlier metadata mismatch, wheel-only tool environment, seven CRLF index projections and the first
inside-checkout installer temporary directory remain failed observations with original streams. Normal
editable setup, typed checks and exact-byte guards repaired their respective causes; no old failed record
was rewritten. The original R1 final independent review supports all eight RP-1 criteria in its finite local scope;
version adoption/publication remain maintainer decisions. The review and sole-recorder transcription
are linked from the candidate.

## Decisions and reasons

This commit and its four verified attachments are the sole source candidate. Administrative records made
after it are working-tree additions, not a replacement frozen source and not yet remotely anchored.
Do not blindly tag a later HEAD or rebuild attachment bytes while publishing this candidate. The current
prepared release body and exact publication handoff are in the ignored preparation workspace and are
inventoried in a sealed maintainer-transfer capsule, discoverable through the evidence catalog.

O-S6-DOC01 was consumed through the existing source-based declaration checker. Release verification now
checks actual import origins and normalized runtime/distribution versions. Windows checkout preparation
was linted against the pinned action behavior; the effective byte-attribute guard protects independently
discovered hash-bound originals. These preparation changes do not add runtime migration or new product
capabilities beyond the approved graph architecture.

## Uncertainty and remaining work

No push, remote CI run for this commit, version tag, actual fixed-tag URL installation, draft upload,
draft/public download or publication was performed. The published current-release catalog remains a4.
Native applications, other platforms, real E5, N=0/T=0 effectiveness/long-term limits and original AWM
identity/isolation/resource constraints retain their earlier scope. Local preparation is not stable
certification or a new independent review wave. User publication confirmation remains separate.

The final capsule has 1732 members and includes the actual five final canonical records; the initial
narrower seal is retained with an explicit revision reason. Existing catalog acquisition from the supplied
local ZIP passed offline without executing its contents. Post-seal administrative checks are retained
separately under `.evaluation/release-preparation-20261212/administration-final/`; they are outside the
already sealed capsule and do not change its identity or the release source.

## Continuation

Review the linked exact candidate, version and final R1 recommendation. Once the maintainer authorizes
publication, follow the repository release workflow and prepared handoff: push the exact source, require
actual branch and tag CI, tag the same commit, verify the actual fixed tag, stage the four matching draft
attachments, download/compare, publish as prerelease without latest-stable status, and publicly read back.
Record real outcomes separately. Any product/source change requires its own new candidate verification;
administrative handoff changes alone do not move the already verified source.

## References

- [Reviewable local candidate and attachment identities](../../../plans/2026-12-kernel-process-upgrade/evidence/release-preparation/local-candidate.md)
- [Preparation audit and retained failures](../../../audit/changes/2026-12-12_architecture-release-preparation.md)
- [Frozen preparation checkpoint](../2026-12-12-architecture-release-preparation/README.md)
- [Repository-owned release procedure](../../../guides/releasing.md)
- [Evidence discovery and acquisition](../../evidence.md)

- [Sealed preparation transfer identity](../../../plans/2026-12-kernel-process-upgrade/evidence/release-preparation/transfer-seal.json)
