# Architecture release preparation

Recorded 2026-12-12. Object `EX-AFKG-RELEASE-PREP-001`; criteria `RP-1` below.

## Authority and boundary

Maintainer request: “好的，请把正式发布前所有准备工作全部高质量完成。另外，这次是换架构的大升级，感觉版本号是不是不再继续0.1.0a5延续？”
Intent anchor: that request, first sentence / complete preparation before formal publication;
second sentence / choose a version reflecting the architecture change. The request was inspected
against the [release workflow](../../../../guides/releasing.md). It authorizes preparation,
including the local commit needed by the repository's immutable-source verifier. It does not
authorize a push, remote tag, upload, publication, real-model acquisition or inference.

This work follows the accepted S0–S6 implementation. It does not reopen its seven slices, rewrite
historical acceptance, claim a new independent review wave, or declare process termination.
The version suggestion is `0.2.0a1`, pending the maintainer's version response; version-dependent
edits wait for that response. Independent inventory and the triggered documentation guard proceed.

## Roles and material

Executor: root. Verifier: original `awm_intake_verifier` (continued assignment, separate context,
same model/history, partial information isolation, release-engineering and negative-test perspective).
Arbiter: maintainer. Sole five-record writer: original `awm_recorder`. Scheduling and slicing:
root; criterion supply: repository release contract and the maintainer; record writing: recorder.

Materials are current AGENTS.md, CONTRIBUTING.md, the release guide and version ADR, actual Git
objects/remotes, version/metadata/build/check/test tools, product instructions and the exact candidate
inventory. Original S6 evidence remains immutable historical material, with explicit source comparisons
for any reused observation. The verifier receives an exact frozen input manifest separately and does
not consume producer quality conclusions as its oracle.

Loaded external method originals: AWM SKILL.md, PROTOCOL.md v1.2.0, FORMATS.md v0.2 and executor
SKILL.md. They are read-only organizational material, not distribution dependencies or copied texts.

## RP-1 criteria and execution

| ID | Criterion / output | Execution and evidence | Failure branch |
|---|---|---|---|
| C01 | Version chosen explicitly; single source and generated plugin metadata agree | Version decision, metadata sync/check, remote collision check | Keep version-dependent work pending or select another unused version |
| C02 | O-S6-DOC01 is enforced permanently | Extend existing interface table to operation; each stale field, missing and duplicate declarations must fail; correct source passes | Repair checker or tests; preserve historical backlog |
| C03 | Accurate bilingual documentation and release text | Current formats, architectural behavior, new-home requirement, actual validation boundaries, planned install URL and artifact names | Correct prose without rewriting frozen evidence |
| C04 | Exact intended source inventory is reviewable and safe to distribute | Compare Git baseline/diff, inspect additions/deletions/large files, credential and private-material scan; preserve excluded raw evidence | Isolate unintended files with recorded reasons; never erase evidence |
| C05 | Current repository checks pass | Canonical dev/check.py, hooks without bypass, exact source identities and raw results; actionlint if workflow changes | Fix actual defect and rerun affected checks |
| C06 | Frozen local Git candidate and complete artifacts verify | Repository-owned release build/verify; full commit ID, source maps, wheel/sdist/skill ZIP and SHA256SUMS | Retain failed runs, repair actual source, freeze a new candidate |
| C07 | Installation and delivery work for that exact candidate | Three fresh isolated artifact installs and scripted five-layout source-copy install; offline verified local dependencies | Retain logs and diagnose; do not infer native-host or model coverage |
| C08 | Independent preparation review and handoff are concrete | Original verifier report; source/receipt hashes; prepared release body; exact remaining remote-only steps and authorization | Repair findings, or name the unavailable check and its required authority |

Dependencies: C01→C03/C06; C02/C03/C04→C05; C05→local commit→C06→C07→C08.
C01 remote inspection and C02/C04 may proceed independently. Shared interfaces are the literal
version, generated metadata, exact Git source, artifact/source maps and the final receipt inventory;
one full commit must identify all build, verification and installation observations.

Current phase: authorized preparation, intake / source inventory and documentation guard.
Predecessor: maintainer's S6 technical acceptance and current preparation request. Next technical
review: RP-1 C01–C08, followed by the maintainer's final publication decision. No remote effect or
termination is inferred from preparation success. Any independent review blocker stops candidate
promotion; it does not silently reduce a criterion. Long-tail observations retain their original
owners, triggers and validation limits.

## Preparation version update

After a reasonable opportunity to answer the optional version-preference question, no response
had arrived. Under the authorization to complete preparation, the executor explicitly adopted
`0.2.0a1` as a reversible preparation choice and disclosed that assumption to the maintainer.
The earlier pending wording above records the intake time. It is not a claim that elapsed time
constitutes approval: no maintainer approval of this exact version or publication is recorded.
The source literal and generated plugin version now use `0.2.0a1` / `0.2.0-alpha.1`.
C01 requires that this choice and its authority are explicit and metadata is consistent; final
publication remains subject to the maintainer's decision on the concrete candidate.
