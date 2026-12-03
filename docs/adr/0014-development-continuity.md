# ADR-0014: Development continuity and reproducible release verification

Date: 2026-12-03. Status: implemented; scoped independent technical verification passed; maintainer adoption pending.
Scope: repository handoff, evidence discovery, developer notes and release preparation tooling.
The maintainer continues to use an external development organization. Its original methods stay external;
project facts, decisions, executable checks and work records belong to this repository.

## Requirements

1. A new session can identify the published baseline, actual remaining work and the relevant records.
2. Evidence identities and acquisition routes are discoverable across current and historical versions.
   A local-only bundle is identified as requiring transfer; it is never presented as a public download.
3. Reusable release verification runs from explicit immutable source, without a previous session's scripts,
   environments, release directory, fixed version number or machine-specific tool paths.
4. Significant work leaves a detailed, discoverable handoff note. Stable decisions, current status and
   observed checks retain their existing authorities instead of being redefined in notes.
5. Mechanical checks enforce parseability, identity, reference closure and derived-index consistency.
   They do not certify the truth of prose, grant publication permission or guarantee a hook on abrupt exit.

Product code, protocol, store format, released tags/assets and external-workspace files are outside this change.

## Separate authorities

| Concern | Authority | Consumer |
|---|---|---|
| Current project state | STATUS.md, current release and linked acceptance records | A new contributor |
| Design and operating rules | ADRs and guides | Development and review |
| Observed change/check results | Dated audit records and original evidence | Verification |
| Evidence location and byte identity | Versioned evidence catalog | Evidence list/fetch/verify tools |
| Work context and continuation | Topic-tagged developer notes | A relevant future task |
| Release source and package policy | Explicit Git commit, frozen pyproject/MANIFEST and packaging standards | Release verifier |
| Derived navigation | Generated indexes | Readers; checked against source records |

Current status links history instead of embedding its entire chronology. Notes explain useful observations,
alternatives, rejected approaches, uncertainty and one concrete continuation action. When an observation
becomes a lasting rule, decision or executable operation, promote it to the appropriate guide, ADR or tool
and link the promotion; retain its historical context. Read notes by topic, not as a mandatory whole-history prompt.

## Evidence catalog

Use one JSON catalog with explicit source commit, scope, availability, source references and artifact identity.
Separate public release assets, structured GitHub-comment bundles and maintainer-transfer bundles.
Historical declarations remain dated. Preserve the previous a2-only index as an identified historical record.
The current entry covers a2/a3/a4 and the native repair evidence, including the declared gaps.

Acquisition is explicit. Resolve known provider identifiers through official GitHub channels; reconstruct
comment parts only when their numbers and pinned identities agree. Stream bytes, enforce declared lengths,
verify SHA256 before accepting a file, and refuse output reuse. Do not execute archived programs or fetch
arbitrary URLs found in prose. Missing/unavailable evidence is a reported condition, not an empty successful result.
Normal offline checks validate catalog structure, local references and derived navigation without downloading.

## Developer notes

Keep one Markdown file per meaningful work batch, with a small TOML front matter parsed by Python's tomllib.
The generator supplies identity, recording date and full Git baseline; the author supplies scope, observations,
decisions, uncertainty, references and continuation. Explicitly distinguish retrospective reconstruction from
contemporaneous records. Git carries revisions; corrections reference the earlier note rather than silently
changing the meaning of an old observation. Working checkpoints may be updated before their handoff is frozen.

Generate the note index from metadata. Validate unique identities, dates, Git baseline existence, topics,
required content and local links. Record milestones during work and finish the handoff before a normal end;
an interrupted host may provide no end event, so the convention does not promise automatic finalization.
AGENTS.md contains only a stable routing pointer. No per-session expansion of permanent instructions.

The independently reviewed design requires two identity distinctions. Historical own-repository source
references use full-commit blob permalinks resolved against Git objects, so future renames do not invalidate
them; relative links remain current navigation. baseline_commit is only a starting point. A SHA256-bound
state.json sidecar records exact raw changed bytes, kinds and modes, including untracked nonignored files
and deletions. It excludes the entire notes subtree to break self-reference, plus Git-ignored execution
material. Capture happens after source edits; verify-state can compare the result to a later actual commit.
It does not certify which source a historical command tested. Each test retains its own execution binding.

## Release verification

Provide repository-owned commands for frozen-source build, package verification, isolated artifact smoke,
installer verification and downloaded-asset comparison. These commands produce evidence and never merge,
tag, upload or publish on their own. Keep publication authority and external CI observations explicit.

Accept a full commit object id, not an implicitly selected latest branch. Export into a newly owned workspace.
Verify exported paths and bytes against Git blobs, rejecting unsafe entries or silently changed projections.
Infer package name/version, runtime files and declared data from the frozen packaging configuration.
Consume MANIFEST.in with the pinned setuptools manifest implementation instead of a partial custom language.
Treat generated distribution metadata separately from source files, and require exact expected member sets.
Verify PyPA metadata, license, entry points and checksums. Generate the standard three-asset SHA256SUMS.

Run build through the standard PyPA frontend and existing skill packager. Each wheel/sdist/ZIP smoke uses a
fresh venv outside the checkout with the frozen locks and actual task/BagIt checks. Reuse existing task and
installer probes, with recorded commands and raw output. Explicit Node and skills-CLI inputs replace local
machine paths. A local-source installation proves copied payload behavior; an actual tag URL additionally
requires its remote annotated tag to resolve to the frozen commit. Never substitute a SHA tree URL.

Downloaded bytes are checked against the candidate's complete four-file inventory. Workspaces and runs are
identified, new outputs do not overwrite earlier evidence, failures retain their logs, and absent stages
remain unobserved. Rechecking a candidate verifies its source binding and artifacts rather than trusting
an old success flag. No model download is part of this release smoke.

Passed run receipts bind both the source manifest and exact candidate artifact manifest, and hash their
raw command evidence. A report revalidates source/artifacts now, marking older mismatched bindings stale
and missing evidence unverifiable. A failed later attempt remains a separate failed run. Loading a frozen
installer probe must not emit bytecode into the frozen source. Output roots and source references refuse
redirects; Git observation disables inherited repository variables, replacement refs and grafts.

## Alternatives and boundaries

- Expanding a permanent instruction file loses topic selection and mixes rules with temporary context.
  Small routing plus external indexed records preserves the existing separation.
- A single append-only chronological diary makes current work expensive to find. Per-topic batches and a
  derived index keep detail recoverable while the current-state entry remains short.
- Keeping release scripts only in ignored directories leaves future agents recreating a critical mechanism.
  Copying the a4 scripts verbatim retains version/path assumptions; derive behavior from frozen inputs instead.
- Packaging all logs, models and environments into Git confuses source with execution material. Explicit
  identity and availability permit scoped transfer and honest gaps without treating local paths as downloads.
- Reimplementing package formats, manifest semantics or publishing services expands the trust boundary.
  Use the existing pinned tools and official interfaces; retain this project's limited packaging profile.

Authorities are Git archive/blob semantics, PyPA wheel/source-distribution specifications, Python tomllib,
pinned setuptools manifest semantics and GitHub release/comment APIs. Project note/catalog conventions are
project contracts, not claimed universal industry standards. Source references and actual checks belong in
the implementation record.

Primary references: [Git archive](https://git-scm.com/docs/git-archive),
[wheel specification](https://packaging.python.org/en/latest/specifications/binary-distribution-format/),
[sdist specification](https://packaging.python.org/en/latest/specifications/source-distribution-format/),
[setuptools file selection](https://setuptools.pypa.io/en/latest/userguide/miscellaneous.html),
[Python tomllib](https://docs.python.org/3.12/library/tomllib.html),
[GitHub release assets](https://docs.github.com/en/rest/releases/assets).
These define source/package/transport primitives; our note schema and evidence inventory are explicit
project contracts. No universal developer-journal standard or automatic formal compliance is claimed.

## Acceptance and method scope

Executor: implementation agent. Verifier: an independent agent with the explicit input set and scope.
Arbiter: maintainer; scope was approved in this conversation. External FDP v1.1.0 was loaded from its original
workspace for design discipline. This ADR records only project decisions and does not reproduce that method
or claim its final maintainer sign-off.

Acceptance: cold-context navigation, negative catalog/note/reference cases, corrupted/missing/extra artifact
members, unsafe archive paths, source binding and fresh-output refusal, then the canonical check. Rehearse
the new release commands against an existing frozen release in new directories, including fresh artifact
installs and actual fixed-tag copies; do not mutate that release. Keep the review findings and resolutions.
At handoff, leave a real developer note, audit record, current status and accessible evidence routes.
After adoption, maintainers assess whether future sessions can resume without this conversation; new failure
evidence returns to this decision and its consumers rather than growing the permanent instruction entry.
