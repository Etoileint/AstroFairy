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


## Frozen local candidate and actual preparation results

The later local commit is `feccac8dd5263b20b093aad3b8a07ade29a2576c`, tree
`d15b708396af9fbd7e24643c093e028ad21f1ec1`. All 29615 reviewed index files were compared with
source bytes before committing (4798 unique Git blobs). The complete configured hooks were not
bypassed: 512 runtime cases collected (510 passed, two conditional skips), all 103 developer cases,
753 format files, 59 typed sources and the remaining canonical gates passed. The earlier unchanged
native helper test failed when the tool environment used a wheel without owner tests; normal editable
installation repaired that environment, the same owner passed, and the full hooks were rerun successfully.
The first failure remains a failed observation; runtime wheels did not gain test helpers.

The dated preparation checkpoint was separately checked against this exact commit using the repository
note tool. Repository-owned frozen build, verification, three fresh offline artifact installations, five
source-copy layouts and report completed. Each copy had 118 matching files and actual CLI/BagIt delivery.
The source manifest and 3802 artifact/source mappings bind the four attachments listed in the
[local candidate](../../plans/2026-12-kernel-process-upgrade/evidence/release-preparation/local-candidate.md).
The initial source-install receipt failed with zero commands because its temporary directory was inside
the checkout. A separate retained retry used an owned external temporary directory and passed all 75
layout-probe commands plus one Node version observation (76 commands in the official receipt). This is scripted installation coverage on Linux aarch64, not native application or Windows CI.

The candidate is committed locally only. Subsequent final-review, recorder and handoff documents are
administrative working-tree additions, separate from the frozen release source; they do not move the
candidate commit or change the verified attachment bytes. Source push, remote branch/tag CI, actual
fixed-tag installation, draft/public downloads and publication remain unexecuted and require the
maintainer publication decision. The original R1 final review and sole-recorder transcription follow
as separate evidence rather than executor acceptance.

The original R1 [final finite review](../../plans/2026-12-kernel-process-upgrade/evidence/release-preparation/final-review-r1.md)
supports all eight RP-1 criteria for presenting this local candidate, with zero current preparation blockers.
Its 34389-byte formal JSON has SHA256 `22165550c305d849f64a4034966d178204004e1edae6a5ab14fbdfe60670f58b`.
The same-model/history and partial-isolation limits remain; this is no new wave or user gate.
It independently recomputed source/archive/profile/mapping and raw receipt closures, and attributes
full hooks and installation runs to their actual producer observations rather than claiming a rerun.

A [sealed transfer receipt](../../plans/2026-12-kernel-process-upgrade/evidence/release-preparation/transfer-seal.json)
registers the exact local evidence capsule through the existing maintainer-transfer catalog.
All archived input member hashes were re-read and recomputed by the executor from the completed ZIP; its source bundle
was verified and names the frozen branch/commit. No contents were executed for acquisition.
Catalog, note and post-seal audit additions are intentionally outside this capsule; they remain
administrative worktree records rather than a claim that the candidate was recommitted or published.

The final capsule includes all five post-candidate canonical record files, checked against the sole
recorder receipt. The initial narrower verified seal remains retained separately; its explicit revision
adds those record bytes without altering the product or earlier successful observations. Existing
`dev.evidence fetch --from-file` actually copied and verified the registered ZIP offline (580625/exit0);
this checks the maintainer-transfer route, not public acquisition or archive execution.

## Clean checkout correction after authorization

The maintainer [authorized publication](../../plans/2026-12-kernel-process-upgrade/evidence/release-preparation/publication-authorization.json)
of 0.2.0a1. The [first main run](https://github.com/Etoileint/AstroFairy/actions/runs/48959838436)
failed on both Ubuntu and Windows. Eight links in the five historical records pointed to three
ignored local files. These files existed on the preparation machine, so existence checks alone hid
the problem. A check using Git's tracked and nonignored file inventory reproduced all eight failures
and exposed seven more such links in later local records. The regression fixture keeps a local-only
file and a shareable file with identical contents and checks both the files and their directories.

The records retain local locations as text alongside repository navigation. Their earlier identities
remain bound to the original versions. The corrected candidate requires new Git, CI, build, smoke,
installation and download evidence. The old prepared checksums and release body are superseded for
publication. The version, runtime, skill contents and product contracts are unchanged.

## Windows test portability

The [second main run](https://github.com/Etoileint/AstroFairy/actions/runs/48961810442)
got past the document checks. The Windows runtime suite reported seven failures and three errors
in five test methods. The temporary directory contained the Windows short name `RUNNER~1` while
the store and restore code resolved it to the long name. Literal comparisons then missed injected
workspace and restore failures and disagreed with the reported delivery target. The tests now resolve
the temporary parent before constructing expectations. All failure, recovery and commit assertions
remain. The graph test checks a regular file and the native read-only attribute on Windows. POSIX
continues to require mode 0600. No Windows ACL guarantee follows from this attribute.

A separate inspection found two assertions comparing host path separators with repository-format
interface diagnostics. Both now use POSIX relative names, matching the checker. All five affected
runtime methods and both documentation tests passed locally. Only test files and these records
changed. The Windows observations and the final packages still require the new commit.

## Packaging and native file protection

The Ubuntu job on the [same run](https://github.com/Etoileint/AstroFairy/actions/runs/48961810442)
passed the developer checks and Python build, then failed in the final step. The portable packager
requires an explicit output. The workflow now supplies `--out dist/fairy.zip`. Actionlint and the
corrected command passed on the isolated source.

Platform checks also identified three developer tools importing the Unix resource module at startup.
The small capture probe reports unavailable peak memory as null on Windows. Measurements requiring
platform resources check support before collecting them. The viewer and sharing code check the
required native operations before use, retaining private modes, ownership and handle checks.
A missing capability prevents output creation. No Windows ACL backend was added.

On the isolated changes, both mypy platform targets and ten focused tests passed. A Linux aarch64
browser run verified the prepared tools, then rendered eight nodes and ten edges in Chromium
149.0.7827.0. Selection, text display and retention of the graph on a read failure passed with
zero external requests. These observations use a synthetic task. They do not cover native host
integration or real-user comprehension. The runtime edits require a fresh build and installation
checks at the final commit.

## Windows release verifier

On [d9d8c5d](https://github.com/Etoileint/AstroFairy/actions/runs/48966630749) the Windows runtime
suite passed with 36 platform or opt-in skips. Two developer checks then failed. Windows ZIP handling
can translate backslashes to slashes during writing and reading. The fixture now preserves the raw
member spelling and verifies that it reached the archive. The reader rejects any difference between
the original and decoded member names before accepting a member. A separate test exercises this
reader check on every platform.

Rechecking a created workspace also compared an extended Windows path with a plain path. Both
resolved paths now use the native representation. The lexical ancestor checks for symlinks and
junctions, the exclusion of the evaluation root and the refusal to reuse an existing output remain.
The release and continuity tests passed locally (31 tests), as did the Windows mypy target.
These changes affect development tools and tests only. The local build, three fresh installations
and five source layouts at d9d8c5d passed. They remain separate from the next release candidate.
