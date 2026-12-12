# Architecture release preparation

2026-12-12. The maintainer authorized all work before formal publication and asked whether the
architecture upgrade should start a new version series. The executor selected `0.2.0a1` as an
explicit reversible preparation choice, not a recorded maintainer version/publication approval.
The [task](../../plans/2026-12-kernel-process-upgrade/evidence/release-preparation/task.md) freezes
RP-1 criteria, roles, intended local commit and the prohibition on remote publication effects.

The existing version source and metadata generator produce `0.2.0a1` / `0.2.0-alpha.1`.
Bilingual candidate notices and release notes describe the graph architecture, breaking formats,
new-home requirement and actual historical verification limits. The fixed installer example targets
0.2 and explicitly requires its published tag; prepublication users select a4 or a local checkout.
Historical acceptance and source snapshots are preserved.

O-S6-DOC01 is consumed at its release-preparation trigger: operation joins the existing source-based
interface declaration checker. Each stale value, missing and duplicated declaration must fail;
the correct declaration and recovery must pass. Two owner methods and focused static checks passed.
Initial test-style/format findings were corrected without relaxing rules.

The release smoke verifier now observes all three runtime import origins and versions. Wheel/sdist
installation metadata must match as well; portable metadata is explicitly inapplicable. Independent
review caught an initial raw-version comparison that would reject supported noncanonical spellings;
normalization and positive/negative owner cases preserve ADR-0007's existing domain. These release
tool changes require new checks rather than inheriting the earlier unchanged-tool comparison.

The source audit found approximately 678MB across 29587 initial files, mainly frozen historical
evidence. It found no private-organization paths, common credentials or private keys under its explicit
patterns. The final exact Git inventory, source security inspection, canonical checks and frozen
build/installation/report still require their own actual receipts. No remote CI, tag installation,
download observation, user effectiveness or native-host coverage is inferred from local preparation.

The [publication surface decision](../../plans/2026-12-kernel-process-upgrade/evidence/release-preparation/publication-surface.md)
classifies the broader home-path matches and discloses the public source archive's retained native
project execution paths. No external-organization path waiver or path-free assurance is claimed.

The original R1 and sole recorder continue; their original isolation limits and unfulfilled long-term
observations remain. See the [developer note](../../development/notes/2026-12-12-architecture-release-preparation/README.md)
for reasoning and continuation. This audit is a preparation checkpoint, not publication or termination.

The original R1's [repair review](../../plans/2026-12-kernel-process-upgrade/evidence/release-preparation/precommit-repair-review-r1.json)
supports the two repair findings in its finite scope: 13 distinct methods passed, with the original
four missing-license setup errors retained among 17 invocations. Final Git/artifact/install acceptance
remains separate. The first producer canonical run passed 512 runtime tests (two conditional skips)
but failed one of 101 developer methods because its installed project metadata was still a4.
Both local tool environments were aligned offline using a separately identified bootstrap wheel;
four affected owners and the complete existing non-test gates then passed after a precise registry
type annotation. The failed runs remain intact; final full hook validation is still required.

One release-only workflow adjustment prepares Windows Git long paths before checkout, motivated by
the actual 256-character relative source path. Official sources at the existing checkout pin confirm
that the action copies the existing global config before its temporary HOME. The prepared actionlint
binary/archive/checksum identities were checked against official release digests and lint passed.
Independent [exact-diff review](../../plans/2026-12-kernel-process-upgrade/evidence/release-preparation/precommit-workflow-exact-diff-r1.json)
confirms only those three Windows preparation lines changed. This is not native Windows CI execution.

The first full index/source comparison rejected seven CRLF-to-LF projections before any commit.
All seven original source hashes remained unchanged; the failed inventory and actual normalized Git
objects are retained in the [failure record](../../plans/2026-12-kernel-process-upgrade/evidence/release-preparation/source-projection-failure.json).
Identity attributes now protect recognizable hash-bound inputs/frozen records. The existing canonical
structural check independently discovers those surfaces and checks effective Git transformation attributes,
including higher-priority overrides. Two owner methods prove real index-byte identity, ordinary authored
LF behavior and rejection controls. Six affected owners and all non-test gates passed (753 format files,
59 typed sources); independent repair review and complete index verification remain separate.
