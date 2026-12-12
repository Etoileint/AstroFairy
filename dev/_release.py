from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tarfile
import tempfile
import uuid
import zipfile
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any

from packaging.version import Version

from dev._records import (
    ROOT,
    atomic_write,
    blob,
    commit_id,
    digest_bytes,
    digest_file,
    evaluation_path,
    git,
    git_files,
    json_bytes,
    json_value,
    new_output,
    read_object,
    relative_name,
    repository_id,
    tool_environment,
)
from dev._release_artifacts import Profile, tar_members, verify_artifacts, zip_members


class Runs:
    def __init__(self, workspace: Path, stage: str, commit: str) -> None:
        self.workspace = workspace
        self.path = workspace / "runs" / (stage + "-" + uuid.uuid4().hex)
        self.path.mkdir(parents=True)
        self.record: dict[str, Any] = {
            "format": 1,
            "stage": stage,
            "source_commit": commit,
            "state": "running",
            "commands": [],
        }
        self.save()

    def save(self) -> None:
        atomic_write(self.path / "receipt.json", json_bytes(self.record))

    def run(
        self,
        arguments: list[str],
        directory: Path,
        *,
        data: dict[str, Any] | None = None,
        environment: dict[str, str] | None = None,
        stdout: Path | None = None,
    ) -> bytes:
        number = str(len(self.record["commands"])).zfill(3)
        stdout = stdout or self.path / (number + ".stdout")
        stderr = self.path / (number + ".stderr")
        row: dict[str, Any] = {
            "argv": arguments,
            "cwd": str(directory),
            "started": datetime.now(UTC).isoformat(),
            "state": "launch_attempt",
            "exit": None,
            "stdout": stdout.relative_to(self.workspace).as_posix(),
            "stderr": stderr.relative_to(self.workspace).as_posix(),
        }
        self.record["commands"].append(row)
        self.save()
        try:
            with stdout.open("xb") as output, stderr.open("xb") as errors:
                done = subprocess.run(
                    arguments,
                    cwd=directory,
                    env=environment or tool_environment(),
                    input=None if data is None else json_bytes(data),
                    stdout=output,
                    stderr=errors,
                    timeout=600,
                    check=False,
                )
        except BaseException as exc:
            row.update(state="incomplete", ended=datetime.now(UTC).isoformat(), exception=type(exc).__name__)
            self.record.update(state="failed", exception=type(exc).__name__)
            self.save()
            raise
        row.update(state="completed", exit=done.returncode, ended=datetime.now(UTC).isoformat())
        self.save()
        if done.returncode:
            raise ValueError("Command failed; inspect " + str(stderr))
        return stdout.read_bytes()

    def finish(self, result: dict[str, Any]) -> dict[str, Any]:
        if any(row["state"] != "completed" or row["exit"] != 0 for row in self.record["commands"]):
            raise ValueError("A release stage has incomplete command observations")
        paths = {row[key] for row in self.record["commands"] for key in ("stdout", "stderr")}
        paths |= {
            p.relative_to(self.workspace).as_posix()
            for p in self.path.rglob("*")
            if p.is_file() and p.name != "receipt.json"
        }
        evidence = [{"path": name, **digest_file(self.workspace / name)} for name in sorted(paths)]
        self.record.update(
            state="passed",
            result=result,
            ended=datetime.now(UTC).isoformat(),
            evidence=evidence,
            bindings={
                "source_manifest": digest_file(self.workspace / "source.json"),
                "candidate": digest_file(self.workspace / "candidate.json"),
            },
        )
        self.save()
        return self.record

    def fail(self, exc: BaseException) -> None:
        self.record.update(state="failed", exception=type(exc).__name__, ended=datetime.now(UTC).isoformat())
        self.save()


def _inventory(commit: str, *, root: Path) -> list[dict[str, Any]]:
    rows = []
    for name, (mode, object_id) in git_files(commit, root=root).items():
        if mode == "120000":
            raise ValueError("Release source exports require ordinary files: " + name)
        rows.append(
            {"path": name, "mode": mode, "object_id": object_id, **digest_bytes(blob(object_id, root=root))}
        )
    return sorted(rows, key=lambda row: row["path"])


def export_source(commit: str, workspace: Path, run: Runs, *, root: Path = ROOT) -> Profile:
    entries = _inventory(commit, root=root)
    archive_path = workspace / "source.tar"
    run.run(["git", "archive", "--format=tar", commit], root, stdout=archive_path)
    with tarfile.open(archive_path) as archive:
        exported = tar_members(archive)
        if set(exported) != {r["path"] for r in entries}:
            raise ValueError("Git archive omitted or added source paths; review export attributes")
        for row in entries:
            if digest_bytes(exported[row["path"]]) != {k: row[k] for k in ("bytes", "sha256")}:
                raise ValueError("Git export changed authoritative blob bytes: " + row["path"])
        for name in ("source", "installer-source"):
            destination = workspace / name
            destination.mkdir()
            archive.extractall(destination, filter="data")
    profile = Profile(workspace / "source", frozenset(exported))
    manifest = {
        "format": 1,
        "source_commit": commit,
        "files": entries,
        "source_archive": digest_file(archive_path),
        "name": profile.name,
        "version": profile.version,
    }
    atomic_write(workspace / "source.json", json_bytes(manifest))
    return profile


def _ordinary_tree(directory: Path, *, ignored: set[str] | None = None) -> set[str]:
    if directory.is_symlink() or directory.is_junction():
        raise ValueError("Release directories must not redirect")
    result = set()
    for parent, folders, files in os.walk(directory, followlinks=False):
        for name in [*folders, *files]:
            path = Path(parent) / name
            if path.is_symlink() or path.is_junction():
                raise ValueError("Release source contains a redirected path")
        for name in files:
            relative = (Path(parent) / name).relative_to(directory).as_posix()
            if ignored is None or not any(
                relative == item or relative.startswith(item + "/") for item in ignored
            ):
                result.add(relative)
    return result


def load_source(workspace: Path, *, root: Path = ROOT) -> tuple[dict[str, Any], Profile]:
    workspace = workspace_path(workspace, root=root)
    for name in ("source.json", "source.tar", "source", "installer-source"):
        path = workspace / name
        if path.is_symlink() or path.is_junction():
            raise ValueError("Frozen source paths must not redirect")
    manifest = read_object(workspace / "source.json")
    if (
        set(manifest) != {"format", "source_commit", "files", "source_archive", "name", "version"}
        or manifest["format"] != 1
    ):
        raise ValueError("Unsupported frozen source manifest")
    commit = commit_id(manifest["source_commit"], root=root)
    entries = _inventory(commit, root=root)
    if entries != manifest["files"] or digest_file(workspace / "source.tar") != manifest["source_archive"]:
        raise ValueError("Frozen source inventory differs from Git authority")
    profile = Profile(workspace / "source", frozenset(r["path"] for r in entries))
    ignored = {"build", profile.where + "/" + profile.name + ".egg-info"}
    expected = {r["path"] for r in entries}
    if (
        _ordinary_tree(profile.source, ignored=ignored) != expected
        or _ordinary_tree(workspace / "installer-source") != expected
    ):
        raise ValueError("Frozen source contains unexpected or missing files")
    for folder in (profile.source, workspace / "installer-source"):
        for row in entries:
            if digest_file(folder / relative_name(row["path"])) != {k: row[k] for k in ("bytes", "sha256")}:
                raise ValueError("Frozen source member changed: " + row["path"])
    if manifest["name"] != profile.name or manifest["version"] != profile.version:
        raise ValueError("Frozen project identity changed")
    return manifest, profile


def build(commit: str, output: Path, *, root: Path = ROOT) -> dict[str, Any]:
    commit_id(commit, root=root)
    workspace = new_output(output, root=root)
    run = Runs(workspace, "build", commit)
    try:
        profile = export_source(commit, workspace, run, root=root)
        profile.toolchain()
        artifacts = workspace / "artifacts"
        artifacts.mkdir()
        environment = tool_environment()
        environment.update(
            PYTHONDONTWRITEBYTECODE="1",
            PYTHONHASHSEED="0",
            SOURCE_DATE_EPOCH=git("show", "-s", "--format=%ct", commit, root=root).decode().strip(),
        )
        run.run(
            [sys.executable, "-B", "-m", "build", "--no-isolation", "--outdir", str(artifacts)],
            profile.source,
            environment=environment,
        )
        run.run(
            [
                sys.executable,
                "-B",
                str(profile.source / "dev/package_skill.py"),
                "--out",
                str(artifacts / "fairy.zip"),
            ],
            profile.source,
            environment=environment,
        )
        mappings = verify_artifacts(profile, artifacts)
        rows = [{"name": name, **digest_file(artifacts / name)} for name in sorted(profile.artifacts)]
        atomic_write(
            artifacts / "SHA256SUMS",
            "".join(row["sha256"] + "  " + row["name"] + "\n" for row in rows).encode("utf-8"),
        )
        rows.append({"name": "SHA256SUMS", **digest_file(artifacts / "SHA256SUMS")})
        candidate = {
            "format": 1,
            "source_commit": commit,
            "name": profile.name,
            "version": profile.version,
            "source_manifest_sha256": digest_file(workspace / "source.json")["sha256"],
            "artifacts": rows,
        }
        atomic_write(workspace / "artifact-source-map.json", json_bytes(mappings))
        atomic_write(workspace / "candidate.json", json_bytes(candidate))
        verify(workspace, root=root)
        run.finish({"candidate": candidate, "source_mappings": len(mappings)})
        return candidate
    except BaseException as exc:
        run.fail(exc)
        raise


def verify(workspace: Path, *, root: Path = ROOT) -> tuple[dict[str, Any], Profile]:
    workspace = workspace_path(workspace, root=root)
    manifest, profile = load_source(workspace, root=root)
    if (workspace / "candidate.json").is_symlink():
        raise ValueError("Candidate manifests must not redirect")
    candidate = read_object(workspace / "candidate.json")
    if (
        set(candidate)
        != {"format", "source_commit", "name", "version", "source_manifest_sha256", "artifacts"}
        or candidate["format"] != 1
        or candidate["source_commit"] != manifest["source_commit"]
        or candidate["name"] != profile.name
        or candidate["version"] != profile.version
        or candidate["source_manifest_sha256"] != digest_file(workspace / "source.json")["sha256"]
    ):
        raise ValueError("Candidate identity differs from its frozen source")
    directory = workspace / "artifacts"
    _ordinary_tree(directory)
    verify_artifacts(profile, directory)
    names = {row["name"] for row in candidate["artifacts"]}
    if len(names) != len(candidate["artifacts"]) or names != set(profile.artifacts) | {"SHA256SUMS"}:
        raise ValueError("Candidate inventory is incomplete or duplicated")
    for row in candidate["artifacts"]:
        if set(row) != {"name", "bytes", "sha256"} or digest_file(directory / relative_name(row["name"])) != {
            k: row[k] for k in ("bytes", "sha256")
        }:
            raise ValueError("Candidate artifact identity changed")
    rows = sorted((r for r in candidate["artifacts"] if r["name"] != "SHA256SUMS"), key=lambda r: r["name"])
    if (directory / "SHA256SUMS").read_bytes() != "".join(
        r["sha256"] + "  " + r["name"] + "\n" for r in rows
    ).encode():
        raise ValueError("SHA256SUMS differs from its exact artifact inventory")
    return candidate, profile


def _python(prefix: Path) -> str:
    return str(prefix / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))


def _check_runtime_identity(observed: dict[str, Any], prefix: Path, version: str, *, installed: bool) -> None:
    path = observed.get("path")
    if not isinstance(path, str) or not Path(path).resolve().is_relative_to(prefix.resolve()):
        raise ValueError("Artifact import did not originate in its fresh environment")
    for key in ("runtime_version", "metadata_version") if installed else ("runtime_version",):
        value = observed.get(key)
        if not isinstance(value, str) or str(Version(value)) != version:
            raise ValueError("Installed runtime and distribution versions differ from the frozen candidate")
    if not installed and observed.get("metadata_version") is not None:
        raise ValueError("A copied portable skill has no installed project distribution metadata")


def smoke(workspace: Path, *, root: Path = ROOT, temp_root: Path | None = None) -> dict[str, Any]:
    workspace = workspace_path(workspace, root=root)
    candidate, profile = verify(workspace, root=root)
    run = Runs(workspace, "artifacts", candidate["source_commit"])
    try:
        results = []
        with tempfile.TemporaryDirectory(prefix="astrofairy-release-", dir=temp_root) as temporary:
            directory = Path(temporary).resolve()
            if directory.is_relative_to(root.resolve()):
                raise ValueError("Artifact execution must run outside the checkout")
            for kind, name in zip(("wheel", "sdist", "skill"), profile.artifacts, strict=True):
                work = directory / kind
                work.mkdir()
                prefix = work / "venv"
                run.run([sys.executable, "-B", "-m", "venv", str(prefix)], work)
                python = _python(prefix)
                run.run(
                    [
                        python,
                        "-B",
                        "-m",
                        "pip",
                        "install",
                        "--disable-pip-version-check",
                        "--require-hashes",
                        "--only-binary=:all:",
                        "-r",
                        str(profile.source / "skills/fairy/scripts/requirements-runtime.lock"),
                    ],
                    work,
                )
                run.run(
                    [
                        python,
                        "-B",
                        "-m",
                        "pip",
                        "install",
                        "--disable-pip-version-check",
                        "--no-index",
                        "--find-links",
                        str(profile.source / "skills/fairy/scripts/wheels"),
                        "--require-hashes",
                        "-r",
                        str(profile.source / "skills/fairy/scripts/requirements-delivery.lock"),
                    ],
                    work,
                )
                launcher = None
                artifact = workspace / "artifacts" / name
                if kind == "skill":
                    with zipfile.ZipFile(artifact) as portable_zip:
                        for member, data in zip_members(portable_zip).items():
                            target = work / "portable" / member
                            target.parent.mkdir(parents=True, exist_ok=True)
                            target.write_bytes(data)
                    launcher = work / "portable/fairy/scripts/fairy.py"
                else:
                    if kind == "sdist":
                        run.run(
                            [
                                python,
                                "-B",
                                "-m",
                                "pip",
                                "install",
                                "--disable-pip-version-check",
                                "-r",
                                str(profile.source / "requirements-dev.lock"),
                            ],
                            work,
                        )
                    run.run(
                        [
                            python,
                            "-B",
                            "-m",
                            "pip",
                            "install",
                            "--no-deps",
                            "--no-build-isolation",
                            str(artifact),
                        ],
                        work,
                    )
                package = profile.project["tool"]["setuptools"]["dynamic"]["version"]["attr"].split(".")[0]
                runtime_identity = json_value(
                    run.run(
                        [
                            python,
                            "-I",
                            "-B",
                            "-c",
                            (
                                "import importlib,importlib.metadata,json,sys;"
                                "sys.path.insert(0,sys.argv[2]) if sys.argv[2] else None;"
                                "p=importlib.import_module(sys.argv[1]);"
                                "print(json.dumps({'path':p.__file__,'runtime_version':p.__version__,"
                                "'metadata_version':None if sys.argv[2] else "
                                "importlib.metadata.version(sys.argv[1])}))"
                            ),
                            package,
                            str(launcher.parent) if launcher is not None else "",
                        ],
                        work,
                    )
                )
                _check_runtime_identity(
                    runtime_identity,
                    launcher.parent if launcher is not None else prefix,
                    profile.version,
                    installed=launcher is None,
                )
                run.run([python, "-B", "-m", "pip", "check"], work)
                trace = run.path / (kind + "-cli.json")
                command = [
                    python,
                    "-I",
                    "-B",
                    str(profile.source / "dev/smoke_task.py"),
                    "--cwd",
                    str(work),
                    "--home",
                    str(work / "state"),
                    "--trace",
                    str(trace),
                ]
                if launcher is not None:
                    command += ["--launcher", str(launcher)]
                run.run(command, work)
                results.append(
                    {
                        "kind": kind,
                        "trace": trace.relative_to(workspace).as_posix(),
                        "outside_checkout": True,
                        "runtime_identity": runtime_identity,
                    }
                )
        verify(workspace, root=root)
        return run.finish(
            {
                "artifacts": results,
                "scope": (
                    "Fresh artifact installs and actual task/BagIt checks; "
                    "no model weights or native host certification"
                ),
            }
        )
    except BaseException as exc:
        run.fail(exc)
        raise


def install(
    workspace: Path, node: Path, cli: Path, python: Path, *, tagged: bool = False, root: Path = ROOT
) -> dict[str, Any]:
    workspace = workspace_path(workspace, root=root)
    candidate, profile = verify(workspace, root=root)
    stage = "tag-install" if tagged else "source-install"
    run = Runs(workspace, stage, candidate["source_commit"])
    try:
        repository = repository_id(root=profile.source)
        tag = "v" + profile.version
        source = str(workspace / "installer-source")
        if tagged:
            refs = (
                run.run(
                    [
                        "git",
                        "ls-remote",
                        "--tags",
                        "https://github.com/" + repository + ".git",
                        "refs/tags/" + tag,
                        "refs/tags/" + tag + "^{}",
                    ],
                    root,
                )
                .decode()
                .splitlines()
            )
            identities = dict(line.split("\t", 1)[::-1] for line in refs)
            if (
                set(identities) != {"refs/tags/" + tag, "refs/tags/" + tag + "^{}"}
                or identities["refs/tags/" + tag + "^{}"] != candidate["source_commit"]
            ):
                raise ValueError("The remote annotated tag does not resolve to this candidate")
            source = "https://github.com/" + repository + "/tree/" + tag
        spec = importlib.util.spec_from_file_location(
            "frozen_release_installer", profile.source / "dev/check_installation.py"
        )
        if spec is None or spec.loader is None:
            raise ValueError("Frozen installer probe could not be loaded")
        module: Any = importlib.util.module_from_spec(spec)
        write_bytecode = sys.dont_write_bytecode
        try:
            sys.dont_write_bytecode = True
            spec.loader.exec_module(module)
        finally:
            sys.dont_write_bytecode = write_bytecode
        environment = tool_environment()
        environment.update(DISABLE_TELEMETRY="1", DO_NOT_TRACK="1")

        def observed(
            arguments: list[str], directory: Path, env: dict[str, str], data: dict[str, Any] | None = None
        ) -> Any:
            return json_value(run.run(arguments, directory, environment=env, data=data))

        module.run = observed
        expected = {
            name.removeprefix("skills/fairy/"): (workspace / "installer-source" / name).read_bytes()
            for name in profile.files
            if name.startswith("skills/fairy/")
        }
        copies = []
        with tempfile.TemporaryDirectory(prefix="astrofairy-installer-") as temporary:
            directory = Path(temporary).resolve()
            if directory.is_relative_to(root.resolve()):
                raise ValueError("Installer execution must run outside the checkout")
            for agent in module.AGENTS:
                project = directory / agent
                result = module.probe(
                    node.resolve(),
                    cli.resolve(),
                    project,
                    agent,
                    environment,
                    python=python.absolute(),
                    source=source,
                )
                record = result["installation"][0]
                copied = Path(record["path"])
                if (
                    not copied.resolve().is_relative_to(project.resolve())
                    or copied.is_symlink()
                    or copied.is_junction()
                ):
                    raise ValueError("The installer copy is outside its approved project")
                names = _ordinary_tree(copied)
                names = {n for n in names if "__pycache__" not in PurePosixPath(n).parts}
                if names != set(expected) or any(
                    (copied / n).read_bytes() != data for n, data in expected.items()
                ):
                    raise ValueError("Copied skill differs from the frozen source")
                if record["mode"] != "copy" or (tagged and record["ref"] != tag):
                    raise ValueError("Installer source identity or mode differs")
                if Path(result["runtime_cwd"]).resolve().is_relative_to(root.resolve()):
                    raise ValueError("Installer task did not run outside the checkout")
                atomic_write(run.path / (agent + ".json"), json_bytes(result))
                copies.append(
                    {
                        "agent": agent,
                        "files": len(names),
                        "delivery": result["delivery"]["state"],
                        "bag_validation": result["bag_validation"],
                    }
                )
        verify(workspace, root=root)
        cli_metadata = read_object(cli.resolve().parents[1] / "package.json")
        node_version = run.run([str(node.resolve()), "--version"], root).decode().strip()
        return run.finish(
            {
                "source": source,
                "tagged": tagged,
                "copies": copies,
                "tools": {
                    "node": node_version,
                    "skills_cli": cli_metadata["version"],
                    "cli": digest_file(cli.resolve()),
                },
                "scope": (
                    "Installer layouts and actual copied runtime tasks; no native application certification"
                ),
            }
        )
    except BaseException as exc:
        run.fail(exc)
        raise


def workspace_path(path: Path, *, root: Path = ROOT) -> Path:
    directory = evaluation_path(path, root=root)
    if not directory.is_dir():
        raise ValueError("Use an existing candidate workspace below this checkout's .evaluation directory")
    return directory


def verify_downloads(workspace: Path, directory: Path, *, root: Path = ROOT) -> dict[str, Any]:
    workspace = workspace_path(workspace, root=root)
    candidate, _profile = verify(workspace, root=root)
    run = Runs(workspace, "downloads", candidate["source_commit"])
    try:
        if {p.name for p in directory.iterdir()} != {row["name"] for row in candidate["artifacts"]}:
            raise ValueError("Downloaded attachment set differs from the candidate")
        for row in candidate["artifacts"]:
            path = directory / row["name"]
            if path.is_symlink() or digest_file(path) != {k: row[k] for k in ("bytes", "sha256")}:
                raise ValueError("Downloaded attachment bytes differ")
        return run.finish(
            {
                "directory": str(directory),
                "files": candidate["artifacts"],
                "scope": (
                    "Downloaded bytes only; release visibility, CI and authorization are separate checks"
                ),
            }
        )
    except BaseException as exc:
        run.fail(exc)
        raise


def report(workspace: Path, *, root: Path = ROOT) -> dict[str, Any]:
    workspace = workspace_path(workspace, root=root)
    candidate, _profile = verify(workspace, root=root)
    runs = []
    for path in sorted((workspace / "runs").glob("*/receipt.json")):
        record = read_object(path)
        if record["source_commit"] != candidate["source_commit"]:
            raise ValueError("Execution record is bound to another source")
        state = record["state"]
        if state == "passed":
            if record.get("bindings") != {
                "source_manifest": digest_file(workspace / "source.json"),
                "candidate": digest_file(workspace / "candidate.json"),
            }:
                state = "stale"
            else:
                required = {row[key] for row in record["commands"] for key in ("stdout", "stderr")}
                declared = [row["path"] for row in record.get("evidence", [])]
                if (
                    not required <= set(declared)
                    or len(declared) != len(set(declared))
                    or any(row["state"] != "completed" or row["exit"] != 0 for row in record["commands"])
                ):
                    state = "unverifiable"
                for evidence in record.get("evidence", []):
                    name = relative_name(evidence["path"])
                    target = workspace / name
                    if (
                        not target.resolve().is_relative_to(workspace.resolve())
                        or not target.is_file()
                        or digest_file(target) != {k: evidence[k] for k in ("bytes", "sha256")}
                    ):
                        state = "unverifiable"
                        break
                if not record.get("evidence") and record["commands"]:
                    state = "unverifiable"
        runs.append(
            {"stage": record["stage"], "state": state, "receipt": path.relative_to(workspace).as_posix()}
        )
    return {
        "candidate": candidate,
        "observations": runs,
        "meaning": (
            "Artifact bytes reverified now; historical execution receipts are observations, "
            "not fresh reruns or publication permission"
        ),
    }
