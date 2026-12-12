# AstroFairy · 星灵

**Structured AI task delivery with traceable checks and reusable workflows.**

English · [简体中文](README.zh-CN.md)

AstroFairy is an [Agent Skills](https://agentskills.io/specification) package that helps an existing
AI agent turn a task request and source materials into a usable deliverable. The agent handles
clarification, organization, execution and review; a small Python runtime maintains the task record.

Give it a task, provide the relevant files, and answer an occasional consequential question.
Receive the result, a concise account of its assumptions and limitations, and a detailed receipt
when you need to inspect the work.

> Early alpha · `0.2.0a1`: unified process-graph architecture with kernel-managed plans and local rework.
> Native application discovery, plugin management and update behavior have not been verified in every
> installation target. See the [release notes and validation scope](docs/releases/v0.2.0a1.md).
> Publication status is recorded in [GitHub Releases](https://github.com/Etoileint/AstroFairy/releases).

For a conceptual walkthrough, read [Understanding AstroFairy](docs/guides/understanding-astrofairy.md)
(Chinese). The [review workspace](docs/reviews/README.md) contains the full architecture/mechanism inventory
and preparation for evidence-based review; it does not imply those designs have passed review.

## Install

Requirements:

- An agent application that supports Agent Skills, local commands and file access.
- Python 3.12+ and the bundled hash-locked runtime dependencies. No additional model API key.
- Its SQLite build must support window functions, materialized CTEs, deterministic callbacks and foreign keys;
  `doctor` checks these capabilities without creating task data.
- Node.js 22.20.0+ and npm for the verified [skills CLI](https://github.com/vercel-labs/skills)
  1.7.4 installer ([published requirements](https://www.npmjs.com/package/skills/v/1.7.4)).
  Future installer versions may change their requirements; manual copying does not require Node.js.
- A writable, persistent data directory for task history and reusable assets.

The agent prepares a local virtual environment once, following the [runtime preparation guide](skills/fairy/references/runtime.md),
then reuses it. No global package install or silent dependency download is required.

Install from GitHub into the current project:

```sh
npx skills@latest add Etoileint/AstroFairy --skill fairy --copy
```

For this exact release with the verified installer, use:

```sh
npx skills@1.7.4 add https://github.com/Etoileint/AstroFairy/tree/v0.2.0a1 --skill fairy --copy
```

The fixed tag URL becomes available when this version is published. Before publication, explicitly
select a local checkout or the published `v0.1.0a4` tag. For this architecture series, preserve old
data and use an approved **new home**; old stores, backups and asset packages are not migrated.
Refresh locked dependencies separately; see the [update notes](docs/releases/v0.2.0a1.md#install-and-data).

The installer lets you select the target agent. For an unattended, user-wide installation, specify
the agent and add `-g --yes`:

```sh
npx skills@latest add Etoileint/AstroFairy --skill fairy --agent codex --copy -g --yes
```

| Application | `--agent` value |
|---|---|
| Codex | `codex` |
| Claude Code | `claude-code` |
| Cursor | `cursor` |
| GitHub Copilot | `github-copilot` |
| Gemini CLI | `gemini-cli` |

These five installer targets have passed project-level copy and isolated runtime tests.
The tests do not establish that every native application loads or invokes the skill correctly.
Private repositories require Git credentials with access to the repository.

For a local checkout, replace `Etoileint/AstroFairy` with its directory path. For manual installation,
copy the entire `skills/fairy/` folder into a skill directory supported by your application.
The folder is self-contained; no separate `pip install` is needed. If the application does not show
the new skill immediately, reload its skills or start a new session.

> The `0.2` series uses the unified process graph. Use a new approved home when adopting it.
> See the [architecture-upgrade release notes](docs/releases/v0.2.0a1.md) for changes and validation limits.

## Use

For the first session, ask your agent:

> Use fairy (星灵). Check the environment and initialize a persistent directory for tasks and reusable assets.

Then attach your materials and delegate the work:

> Use fairy to make a presentation from this report for our internal review.

> Use fairy to compare these proposals and recommend a practical next step.

> Revise the result for the new audience, keeping the source figures unchanged.

The agent chooses an approach, manages task identifiers and checks the actual result. It asks for
your decision when that decision materially affects the outcome. Ordinary questions can be answered
directly without opening a task. Explicitly naming `fairy` (or 星灵) makes your intended skill clear;
automatic selection depends on the host application.

## How it works

1. **Define:** capture the request and materials; derive the goal, checks, delivery roles and important assumptions. Refine the provisional default agreement for the actual task.
2. **Plan and produce:** record a bounded plan, obtain the applicable confirmation, then execute an appropriate workflow until every formal member exists. A plan states intent; Calls and Observations record execution.
3. **Check:** run applicable mechanical checks and review the current snapshot against its semantic criteria.
4. **Deliver:** close with an honest complete, partial, failed or cancelled outcome. The runner keeps that committed fact and records a separate delivery observation; a successful export returns every formal member in a fully validated BagIt directory plus its receipt. If export fails, the fact remains committed and the response gives a bounded error and a `deliver` recovery command without asking to repeat the work.

Original inputs and member bytes are retained. A member has a canonical relative path, media type and role;
a snapshot is the sorted, immutable member list. Reviews bind the agreement revision, criterion definition,
scope and exact target, so a changed snapshot needs fresh semantic or collection checks. Pure content
mechanical checks may be reused under identical identity. Unreplaced failures remain visible and require
explicit disposition. Tool observations and model judgments remain distinguishable.
The receipt records the goal, assumptions, inputs, snapshot members, actions and review basis for inspection.
Receipt projection 3 is generated from recorded facts and recorded checker identities, so the same task
sequence keeps identical receipt bytes across restarts and checker-registry changes; the current assessment
is reported separately. This development candidate uses protocol 13, stage packet 3, store 11 and backup manifest 2.
The portable asset package and bundle use format 2; profile content stays format 1. Old stores are
refused without migration; the agent should use a fresh approved state directory for new tasks. An invalid
or unsupported derived export is rebuilt only by an explicit repair that quarantines (never deletes) the
old directory.

Agent-facing CLI responses have a fixed byte budget. Larger records remain available through immutable
documents and free selected fragments, so the agent can inspect the relevant details without repeating
the full history in every response. Snapshots share unchanged blocks. Selected reads authenticate the
consumed section; a separate full audit checks the whole document. Users do not manage this navigation.
This does not bound retained
storage, replay time or the host's whole conversation context.

Write tools may explicitly declare a trusted read reconciler. An authoritative confirmation can settle
that exact attempt while preserving its original unknown observation; current snapshot checks still apply.
Conflicting positive evidence remains visible, including after historical closure. Unsupported or
ambiguous recovery retains partial, failed or cancelled outcomes. See the [recovery protocol](skills/fairy/references/review.md).

The host supplies the model and task-specific tools. Document creation, rendering, browsing and other
specialist capabilities depend on the tools available in that host; AstroFairy does not bundle every
file-format engine.

## Learning and sharing

Development checkout: the graph-backed asset lifecycle and controlled sharing are being verified.
Sharing requires a bound trusted host for actual user consent, current source/privacy and path permission;
standalone command syntax supplies no grant. This is not whole-version acceptance or a new release.
See [current status](STATUS.md).

Successful approaches, corrections, feedback and repeated task structures can support improvements
to an external asset library. Methods and workflows are retrieved as needed rather than accumulated
in always-loaded instructions. Discovery uses a local hybrid BM25/vector index over adopted heads;
candidates and retired versions are excluded. `assets prepare` explicitly downloads the fixed revision
when absent and SHA-256-verifies its six consumed files without building an index or running inference;
`assets search --refresh` composes that preparation with a projection rebuild. Ordinary search never
downloads silently, and an explicit refresh on an empty library reports an empty projection plus the
preparation result.

After delivery, the agent can propose a reusable asset, validate it through a separate task and adopt
it for trial or stable use. Assets can be revised or retired. Maintenance can also conclude that no
change is warranted. Exported assets are portable JSON packages; imported assets require local validation.
Sharing is currently file-based. Team account permissions, remote synchronization and automatic background
maintenance are not implemented.

## Data and trust

Keep the data directory separate from the installed skill so that updates preserve history and learning.
The runtime accepts an explicit `--home`; otherwise it uses `ASTROFAIRY_HOME`, then
`~/.local/share/astrofairy`. The host must have permission to use the chosen location.

AstroFairy is a cooperative agent workflow with local checks. It does not sandbox the host or independently
certify semantic quality. Model reviews remain model reviews; local integrity hashes are not external
attestation. An interrupted action with an uncertain result blocks complete delivery until resolved.
Invocation and content budgets are enforced locally; actual model tokens and wall time remain host-managed.
See the [architecture and enforcement boundary](docs/guides/architecture.md).

Structured work can require more calls and time than a direct answer, especially for small tasks.
Controlled examples establish feasibility, not a universal quality, speed or cost advantage. Real-user
experience, long-term learning benefits and resource tradeoffs remain subjects for observation.

The development checkout also includes a read-only local process explorer for recorded issues,
neighborhoods, exact Plan dependencies and text/detail views. Background/browser access requires a
trusted host adapter; the mode flag itself grants no permission. Current controlled Linux/browser
checks are development evidence, not a release or all-host/platform acceptance. See the
[operation guide](docs/guides/operation.md#read-only-process-exploration).

## Development

New contributors and coding agents: start with [CONTRIBUTING.md](CONTRIBUTING.md) and
[current status](STATUS.md). They identify current rules, live issues, historical records, validation
levels and evidence access. `CLAUDE.md` imports the shared `AGENTS.md` instructions.

```sh
python -m venv .venv
.venv/bin/python -m pip install --require-hashes --only-binary=:all: -r skills/fairy/scripts/requirements-runtime.lock
.venv/bin/python -m pip install --no-index --find-links skills/fairy/scripts/wheels --require-hashes -r skills/fairy/scripts/requirements-delivery.lock
.venv/bin/python -m pip install --require-hashes --only-binary=:all: -r skills/fairy/scripts/requirements-search.lock
.venv/bin/python -m pip install -r requirements-dev.lock
.venv/bin/python -m pip install --no-deps --no-build-isolation -e .
.venv/bin/python dev/check.py
```

These commands use POSIX virtual-environment paths; on Windows use the corresponding `.venv\Scripts\python`.
Enable local checks before commits with `git config core.hooksPath .githooks`.

Build the optional Python package and portable skill archive:

```sh
.venv/bin/python -m build --no-isolation
.venv/bin/python -B dev/package_skill.py --out dist/fairy.zip
```

The standard skill folder is the canonical distribution unit. `dist/fairy.zip` contains that same
folder without development files. The optional wheel builds the same runtime source.
`.claude-plugin/` provides optional native plugin metadata; native managed installation and updates
have not been verified here. There is no marketplace listing implied by those files.

Protocol lookup and a minimal developer task:

```sh
python -m astrofairy schema
python -m astrofairy --home .fairy doctor
python -m astrofairy --home .fairy start --request 'Prepare a source-based project brief'
```

The parser owns command fields, `requirements-dev.lock` owns development tool versions, and
`governance.toml` declares test surfaces, check commands and architecture metrics. After changing package metadata or the
root license, run `python dev/sync_metadata.py`; check mode and CI reject stale generated files.
Package releases use three numeric components with optional a/b/rc prereleases. The development
generator uses packaging.Version normalization for plugin SemVer; epoch/post/dev/local forms outside
the declared profile are rejected before generation. See the [version contract](docs/adr/0007-package-to-plugin-version-contract.md).
Validation is documented in the [initial report](docs/reports/initial-validation.md) and
[distribution comparison](docs/reports/mattpocock-alignment.md). Operational details are in the
[operation guide](docs/guides/operation.md).
The [repair workspace](docs/repairs/README.md) tracks changes and revalidation after the frozen initial review.
The [release workflow](docs/guides/releasing.md) describes versioning, checks and artifact publication.
The [optimization acceptance](docs/optimization/2026-11-acceptance/final-2026-11-03/README.md) records the earlier optimization review;
[native Windows acceptance](docs/audit/changes/2026-12-03_windows-repair-acceptance.md) records the current cache recovery and deep-path delivery evidence.

## Version history

- `0.1.0a1` (2026-11-01): first public Alpha with traceable task delivery and external reusable assets.
- `0.1.0a2` (2026-11-03): `fairy` entry, complete main instructions and stage packets, multi-file BagIt delivery, revised resource policy, local hybrid retrieval, and linked learning/governance with verified recovery. [Release notes](docs/releases/v0.1.0a2.md).

- `0.1.0a3` (2026-11-08): universal conditional dependency locks, explicit model preparation and diagnostics, native Windows BagIt/junction validation, and recoverable delivery with committed facts and stable receipts. [Release notes](docs/releases/v0.1.0a3.md).

- `0.1.0a4` (prepared 2026-12-03): verified model-file recovery, native Windows deep-path delivery, and BagIt 1.0 manifest generation with corrected percent encoding. [Release notes](docs/releases/v0.1.0a4.md).

- `0.2.0a1` (prepared 2026-12-12): unified typed process graph, dependency-aware plans and local rework, linked learning/sharing, and a derived local process viewer. [Release notes](docs/releases/v0.2.0a1.md).

## Acknowledgments and license

The skill packaging and instruction design draw on
[Matt Pocock's skills](https://github.com/mattpocock/skills), including their guidance on progressive
disclosure, clarification and environment improvements. AstroFairy is an independent implementation.

Licensed under [Apache License 2.0](LICENSE).
