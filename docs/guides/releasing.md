# Release workflow

AstroFairy releases use Git tags and GitHub Releases in the public
[AstroFairy repository](https://github.com/Etoileint/AstroFairy). The standard skill folder is the
primary distribution; a portable ZIP and optional Python wheel/sdist accompany it. Publishing here
does not publish to PyPI or list a plugin in a marketplace.

## Prepare

1. Read the current repository instructions and obtain maintainer authorization to publish.
2. Check the remote branch, existing tags and releases. Never replace an existing released version.
3. Set the literal version in `skills/fairy/scripts/astrofairy/_version.py` and run
   `python dev/sync_metadata.py`. Use `v` plus the Python version as the Git tag, for example
   `v0.1.0a1`; plugin SemVer is generated under the [version contract](../adr/0007-package-to-plugin-version-contract.md).
4. Update both READMEs and add release notes under `docs/releases/`. Describe observed support,
   requirements, limitations and material changes. Alpha/beta/rc versions are GitHub prereleases.
5. Preserve frozen reviews, source manifests and original evaluation records. Append corrections
   and release decisions separately. Permission to release an alpha does not certify every
   long-term validation objective.
6. Run `python dev/check.py`. If a GitHub workflow changes, validate it with
   [actionlint](https://github.com/rhysd/actionlint) as well; Python tests do not validate workflow YAML.
   Link to repository reports for supporting evidence. Show ignored local paths as code so that a
   clean checkout has working links. Check the staged source from a clean Git export as well.
   Inspect the exact candidate diff and file list for unintended files,
   private data and credentials. Commit through the configured hooks; never bypass them.
7. Preserve hash-bound inputs and frozen records as exact bytes. The canonical check recomputes
   effective Git attributes for those independently discovered surfaces; a missing rule, late override,
   filter or encoding transform fails. Authored source outside these surfaces keeps the default LF policy.
   After changing attributes, restage the intended files and compare the actual index blobs with the
   reviewed source. Once committed, bind the latest checkpoint to that Git object with
   `python -m dev.notes verify-state NOTE_ID --commit FULL_COMMIT_OBJECT_ID`.
   Do not replace an upstream CRLF original with a normalized copy to make a hash check pass.

## Verify a frozen candidate

Use the repository-owned verifier, not a script retained in a previous session's ignored directory.
Prepare the project's pinned build environment. The source must be a full immutable Git commit object ID;
the output must be a new descendant of this checkout's `.evaluation/` directory. These are preparation and
observation commands: none pushes, creates tags, uploads, merges or publishes.

```sh
python -m dev.release build --commit FULL_COMMIT_OBJECT_ID --out .evaluation/release-candidate
python -m dev.release verify --workspace .evaluation/release-candidate
python -m dev.release smoke --workspace .evaluation/release-candidate
python -m dev.release install --workspace .evaluation/release-candidate --node /path/to/node --skills-cli /path/to/skills/bin/cli.mjs --python /path/to/prepared/python
python -m dev.release report --workspace .evaluation/release-candidate
```

Use explicit prepared Node, skills CLI and Python paths; record their actual versions. The Python runtime
used by installation probes must have the frozen runtime/delivery dependencies. It is not claimed to be a
fresh dependency install; the smoke stage separately uses three fresh virtual environments. Windows can
use the equivalent executable paths. Networked dependency and installer operations are explicit; the normal
repository check remains offline and does not acquire models.

The build freezes two Git exports, validates paths and bytes against Git blobs and rejects projections
changed by export attributes. The clean export supplies installer input. The build export uses the standard
PyPA frontend, pinned setuptools MANIFEST processing and existing portable packager. Exact expected files,
metadata, entry points, licenses, wheel RECORD and source byte mappings are checked; SHA256SUMS covers the
three artifacts. Unknown packaging profiles fail rather than silently relax. The current profile supports
this pure-Python package with literal package-data/license files; changing distribution shape requires
reviewing the profile, not bypassing its failure.

Smoke installs wheel/sdist/portable ZIP into separate fresh environments outside the checkout, runs actual
task/delivery checks and independent BagIt validation. Every imported runtime must originate in its
fresh artifact directory and normalize to the frozen package version; wheel/sdist distribution metadata
must agree as well. A copied portable skill has no applicable project installation metadata.
Equivalent supported PEP 440 source spellings retain the version contract rather than failing raw-string
comparison. Source-copy installation exercises the existing
installer probe across its declared target layouts and verifies the complete copied skill against source.
This proves scripted layout/runtime behavior, not each native application's model adherence.

Each run records commands, cwd, raw output, exit status and exact source/artifact identities. Failures retain
logs. `report` verifies the candidate again and describes historical observations; changed candidate bytes
make an older run stale, and missing raw evidence makes it unverifiable. No absent stage is assumed passed.
A successful receipt is not a fresh rerun, CI certification or maintainer publication permission.

## Publish an authorized candidate

1. Review the exact diff, candidate evidence and remaining limits. Push the approved commit and require its
   GitHub Check workflow to succeed. Create an annotated version tag on that exact commit and push it;
   never replace an existing released version.
2. After the tag exists remotely, verify its actual installer URL and copied runtime:

   ```sh
   python -m dev.release install --workspace .evaluation/release-candidate --node /path/to/node --skills-cli /path/to/skills/bin/cli.mjs --python /path/to/prepared/python --tag
   ```

   This requires the remote annotated tag to resolve to the frozen source. It uses the actual version-tag
   URL; substituting a commit URL does not prove fixed-tag installation.
3. With applicable publication authorization, create a draft GitHub Release for that tag. Stage the exact
   candidate wheel, sdist, fairy.zip and SHA256SUMS; include the full source commit and observed limits in
   the body. Download all four into a separate directory and compare them:

   ```sh
   python -m dev.release downloads --workspace .evaluation/release-candidate --directory /path/to/downloaded-attachments
   ```

   Byte equality does not prove where the directory came from. Retain the actual API/HTTPS acquisition
   record, draft identity and CI observations as separate evidence. Checksums are not external signatures.
4. Require the tag's CI and downloaded draft checks, then publish the approved prerelease without marking it
   latest stable. Publicly download into another directory and repeat the comparison. Confirm public
   visibility, exact tag/source and the release body's identities. Never overwrite a published tag/asset.
5. Write the dated publication audit and developer note, update STATUS.md and register evidence acquisition
   routes in the [catalog](../development/evidence.md). Keep large/raw execution material ignored and transfer
   it with explicit inventories and byte identities; a local path is not a public download.

## After release

Collect real-user tasks and feedback with appropriate permission. Record the application, version,
task constraints, actual artifacts, receipt, resource accounting and observed limitations. Use these
to prioritize follow-up work; do not infer general quality or economics from a few examples.
Development stores have no backward-compatibility promise: retain old data and backups separately,
and use an approved fresh home when the store format changes. Fix release defects in a new version.
