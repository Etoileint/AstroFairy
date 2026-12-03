# Developer notes

Developer notes preserve useful work context across sessions: what was attempted, what was observed,
why a decision was made, what remains uncertain and how to continue. Start with the
[topic index](INDEX.md), then read relevant records. Loading the entire history is unnecessary.

Current work belongs in [STATUS.md](../../../STATUS.md); durable design belongs in ADRs and operating
rules in guides. Observed change/check conclusions belong in audit records and their original evidence.
A note links these authorities. A useful discovery should eventually become a test, tool, decision,
guide or reusable product asset when appropriate; notes are not an additional rule authority.

## Write a meaningful batch

At a milestone, before an ordinary session end or before handing work to another agent:

```sh
python -m dev.notes new delivery-investigation --title "Delivery investigation" --topic delivery --topic windows
python -m dev.notes capture YYYY-MM-DD-delivery-investigation
python -m dev.notes index --write
python -m dev.notes check
python -m dev.notes list --topic delivery
```

The first command creates one dated folder with README.md and state.json. Author all six sections in
README.md. Capture after the final source/tool/document changes, then regenerate the index.
Use `--kind handoff` for a transfer; `--kind retrospective --occurred-on YYYY-MM-DD` explicitly identifies
a later reconstruction. A checkpoint is a work record, not a completion or acceptance assertion.
Avoid real business data, credentials, private method texts, complete conversations and raw log dumps.

Record enough detail that a contributor who missed the conversation can understand the work:

| Section | Useful contents |
|---|---|
| Context and scope | Request, authority, initial baseline and surfaces included |
| Work and observations | Actual behavior, failures, commands, outcomes and original evidence locations |
| Decisions and reasons | Constraints, alternatives, chosen approach and links to any resulting ADR |
| Uncertainty and remaining work | Known gaps, unexecuted checks and unresolved questions |
| Continuation | One concrete next action, prerequisites and required authority |
| References | Durable source identities, current navigation and evidence catalog IDs |

Keep observations, interpretations and proposed actions distinguishable. “Tests passed” needs the exact
tested source and run evidence. If the execution directory is ignored, register a transferable bundle or
state its availability limit. A later interpretation must not silently turn an earlier failure into a pass.

## Source identity and references

TOML front matter between `+++` delimiters is parsed by Python tomllib. Exact fields:
id, title, recorded_at, occurred_on, kind, topics, baseline_commit, state_sha256.
The generator supplies the full Git baseline and a UTC recording time. The occurrence date can be earlier;
recorded_at always says when the record was written. Topics are unique lowercase slugs.
Unknown fields, missing sections, placeholders, incorrect state hashes and stale indexes fail the check.

**baseline_commit is a starting point, not an assertion that uncommitted work was tested.**
state.json records the capture time and every changed tracked or nonignored source file relative to that
baseline, with file kind, Git mode, raw byte size and SHA256. Deletions are explicit. Raw CRLF bytes are
captured even when Git's text normalization hides them from diff. Symlink targets are recorded as link text,
never followed; redirected ancestors are refused.

The entire notes subtree is explicitly excluded from the state capture to avoid self-reference.
Ignored caches, environments and raw execution directories are excluded too. The sidecar is a change
manifest, not a backup or a substitute for individual test receipts. Record tests' own source and run IDs.

After a source commit is made, verify its blobs reproduce the captured work:

```sh
python -m dev.notes verify-state YYYY-MM-DD-delivery-investigation --commit FULL_COMMIT_OBJECT_ID
```

This fails if the committed bytes/modes differ, including checkout normalization differences.
Do not claim this comparison ran before that commit exists.

For observations about historical source, use this repository's GitHub blob permalink with a
**full commit object ID** and file path. The note checker resolves it against local Git objects;
a later rename does not break the historical reference. Use relative links for current navigation.
Mutable own-repository blob branch links are refused. External links and heading anchors are not
certified by this checker; it verifies local file existence and pinned Git object paths.

## Retention and limits

Git preserves revisions. Finish a working checkpoint before freezing a handoff; correct a frozen record
with an explicitly linked later record. Keep indexes generated rather than editing their rows.
The normal repository check validates every record and the derived index offline.

The convention depends on a human or agent writing the record at meaningful milestones. A crash, forceful
host shutdown or an agent ignoring instructions may prevent the final note. No portable host-independent
end hook is claimed. Mechanical gates can reject a malformed note, but cannot prove its prose is true,
detect every unrecorded insight or force a model to follow instructions.
