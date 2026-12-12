from __future__ import annotations

import base64
import configparser
import csv
import email
import hashlib
import io
import stat
import tarfile
import tomllib
import zipfile
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path, PurePosixPath
from typing import Any, cast, override

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from setuptools import find_namespace_packages, find_packages  # type: ignore[import-untyped]
from setuptools._distutils.filelist import FileList
from setuptools._distutils.text_file import TextFile

from dev._records import digest_bytes, relative_name
from dev.sync_metadata import package_version


@dataclass(frozen=True)
class Profile:
    source: Path
    files: frozenset[str]

    @property
    def project(self) -> dict[str, Any]:
        return tomllib.loads((self.source / "pyproject.toml").read_text(encoding="utf-8"))

    @property
    def name(self) -> str:
        return canonicalize_name(self.project["project"]["name"]).replace("-", "_")

    @property
    def version(self) -> str:
        return str(package_version(self.source))

    @property
    def base(self) -> str:
        return self.name + "-" + self.version

    @property
    def artifacts(self) -> tuple[str, str, str]:
        return self.base + "-py3-none-any.whl", self.base + ".tar.gz", "fairy.zip"

    @property
    def where(self) -> str:
        values = self.project["tool"]["setuptools"]["packages"]["find"]["where"]
        if len(values) != 1:
            raise ValueError("The release profile requires one declared package root")
        return relative_name(values[0])

    def toolchain(self) -> None:
        requirements = [
            Requirement(line)
            for line in (self.source / "requirements-dev.lock").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
        for name in ("build", "setuptools", "wheel"):
            matches = [r for r in requirements if canonicalize_name(r.name) == name]
            if len(matches) != 1 or version(name) not in matches[0].specifier:
                raise ValueError("Prepare the frozen development toolchain: " + name)

    def packages(self) -> list[str]:
        configuration = self.project["tool"]["setuptools"]["packages"]["find"]
        find = find_namespace_packages if configuration.get("namespaces", True) else find_packages
        return cast(
            "list[str]",
            find(
                where=str(self.source / self.where),
                include=configuration.get("include", ["*"]),
                exclude=configuration.get("exclude", []),
            ),
        )

    def runtime(self) -> set[str]:
        result = set()
        data = self.project["tool"]["setuptools"].get("package-data", {})
        for package in self.packages():
            directory = package.replace(".", "/")
            prefix = self.where + "/" + directory + "/"
            for name in self.files:
                if (
                    name.startswith(prefix)
                    and "/" not in name.removeprefix(prefix)
                    and name.endswith((".py", ".pyi", "/py.typed"))
                ):
                    result.add(name.removeprefix(self.where + "/"))
            for name in data.get(package, []) + data.get("*", []):
                # This project's package data is explicit; unknown selectors fail closed.
                relative_name(name)
                if any(character in name for character in "*?["):
                    raise ValueError("The release profile requires literal package-data members")
                full = prefix + name
                if full not in self.files:
                    raise ValueError("Declared package data is absent: " + full)
                result.add(directory + "/" + name)
        if not result:
            raise ValueError("No runtime members were declared")
        return result

    def licenses(self) -> set[str]:
        result = set()
        for name in self.project["project"]["license-files"]:
            relative_name(name)
            if name not in self.files:
                raise ValueError("The release profile requires explicit, present license files")
            result.add(name)
        return result

    def sdist(self) -> set[str]:
        self.toolchain()
        listing = FileList()
        listing.set_allfiles([str(Path(name)) for name in sorted(self.files)])
        defaults = {self.where + "/" + name for name in self.runtime()} | self.licenses()
        defaults |= {
            name
            for name in (
                "README",
                "README.txt",
                "README.rst",
                "README.md",
                "pyproject.toml",
                "setup.py",
                "setup.cfg",
                "MANIFEST.in",
            )
            if name in self.files
        }
        listing.files = [str(Path(name)) for name in sorted(defaults)]
        reader = TextFile(
            file=io.StringIO((self.source / "MANIFEST.in").read_text(encoding="utf-8")),
            strip_comments=True,
            skip_blanks=True,
            join_lines=True,
            lstrip_ws=True,
            rstrip_ws=True,
            collapse_join=True,
        )
        try:
            while line := reader.readline():
                listing.process_template_line(line)
        finally:
            reader.close()
        result = {Path(name).as_posix() for name in listing.files}
        if not result <= self.files:
            raise ValueError("Source manifest selected files outside the frozen source")
        return result

    def skill(self) -> set[str]:
        result = set()
        for name in self.files:
            if not name.startswith("skills/fairy/"):
                continue
            path = PurePosixPath(name.removeprefix("skills/"))
            if any(
                part.startswith(".") or part.endswith(".egg-info") or part in {"tests", "__pycache__"}
                for part in path.parts
            ):
                continue
            if path.suffix != ".pyc":
                result.add(path.as_posix())
        return result


def zip_members(archive: zipfile.ZipFile) -> dict[str, bytes]:
    result = {}
    seen = set()
    for item in archive.infolist():
        if item.orig_filename != item.filename:
            raise ValueError("ZIP member name changed during decoding")
        name = relative_name(item.filename.rstrip("/"))
        if name in seen:
            raise ValueError("Duplicate ZIP member: " + name)
        seen.add(name)
        kind = stat.S_IFMT(item.external_attr >> 16)
        if kind not in {0, stat.S_IFREG, stat.S_IFDIR}:
            raise ValueError("Unsupported ZIP entry type: " + name)
        if not item.is_dir():
            result[name] = archive.read(item)
    return result


def tar_members(archive: tarfile.TarFile, *, prefix: str = "") -> dict[str, bytes]:
    result = {}
    seen = set()
    for item in archive.getmembers():
        name = relative_name(item.name.rstrip("/"))
        if name in seen:
            raise ValueError("Duplicate tar member: " + name)
        seen.add(name)
        if not item.isfile() and not item.isdir():
            raise ValueError("Unsupported tar entry type: " + name)
        if prefix and name != prefix.rstrip("/") and not name.startswith(prefix):
            raise ValueError("Archive member is outside the distribution root")
        if item.isfile():
            stream = archive.extractfile(item)
            if stream is None:
                raise ValueError("Unreadable tar member")
            result[name.removeprefix(prefix)] = stream.read()
    return result


def check_metadata(data: bytes, profile: Profile) -> None:
    metadata = email.message_from_bytes(data)
    project = profile.project["project"]
    expected = {
        "Name": project["name"],
        "Version": profile.version,
        "Requires-Python": project["requires-python"],
        "License-Expression": project["license"],
    }
    if any(metadata[key] != value for key, value in expected.items()):
        raise ValueError("Distribution metadata differs from the frozen project")
    if {Requirement(r) for r in metadata.get_all("Requires-Dist", [])} != {
        Requirement(r) for r in project["dependencies"]
    }:
        raise ValueError("Distribution dependencies differ from the frozen project")
    if set(metadata.get_all("License-File", [])) != profile.licenses():
        raise ValueError("Distribution license declarations differ")
    readme = (profile.source / project["readme"]).read_bytes().replace(b"\r\n", b"\n").rstrip()
    payload = metadata.get_payload(decode=True)
    if not isinstance(payload, bytes) or payload.replace(b"\r\n", b"\n").rstrip() != readme:
        raise ValueError("Distribution description differs from the frozen README")


class EntryConfig(configparser.ConfigParser):
    @override
    def optionxform(self, optionstr: str) -> str:
        return optionstr


def check_entries(data: bytes, profile: Profile) -> None:
    parser = EntryConfig(interpolation=None)
    parser.read_string(data.decode("utf-8"))
    expected = {"console_scripts": profile.project["project"]["scripts"]}
    if {s: dict(parser[s]) for s in parser.sections()} != expected:
        raise ValueError("Distribution entry points differ from the project")


def verify_artifacts(profile: Profile, directory: Path) -> list[dict[str, Any]]:
    expected_files = set(profile.artifacts)
    actual = {p.name for p in directory.iterdir()}
    if actual not in (expected_files, expected_files | {"SHA256SUMS"}):
        raise ValueError("Unexpected or missing distribution files")
    mappings = []

    def source_members(
        label: str, members: dict[str, bytes], expected: set[str], source_prefix: str = ""
    ) -> None:
        if set(members) != expected:
            raise ValueError(
                "Distribution member set differs: " + label + " " + str(sorted(set(members) ^ expected))
            )
        for name, data in sorted(members.items()):
            source = source_prefix + name
            if data != (profile.source / source).read_bytes():
                raise ValueError("Distribution bytes differ: " + source)
            mappings.append({"artifact": label, "member": name, "source": source, **digest_bytes(data)})

    with zipfile.ZipFile(directory / profile.artifacts[0]) as archive:
        members = zip_members(archive)
    dist = profile.base + ".dist-info/"
    metadata_names = {
        dist + name for name in ("METADATA", "WHEEL", "RECORD", "entry_points.txt", "top_level.txt")
    }
    metadata_names |= {dist + "licenses/" + name for name in profile.licenses()}
    runtime = profile.runtime()
    if set(members) != runtime | metadata_names:
        raise ValueError("Wheel contains an unexpected or missing runtime/metadata member")
    check_metadata(members[dist + "METADATA"], profile)
    check_entries(members[dist + "entry_points.txt"], profile)
    expected_top = {name.split(".", 1)[0] for name in profile.packages()}
    if set(members[dist + "top_level.txt"].decode("utf-8").split()) != expected_top:
        raise ValueError("Wheel top-level package inventory differs")
    wheel = email.message_from_bytes(members[dist + "WHEEL"])
    if (
        wheel["Wheel-Version"] != "1.0"
        or wheel["Root-Is-Purelib"] != "true"
        or wheel.get_all("Tag") != ["py3-none-any"]
    ):
        raise ValueError("Unsupported wheel profile")
    rows = list(csv.reader(io.StringIO(members[dist + "RECORD"].decode("utf-8"))))
    if (
        any(len(row) != 3 for row in rows)
        or len(rows) != len(members)
        or {row[0] for row in rows} != set(members)
    ):
        raise ValueError("Wheel RECORD is incomplete or duplicated")
    for name, digest, size in rows:
        if name == dist + "RECORD":
            if digest or size:
                raise ValueError("Wheel RECORD must omit its own digest and size")
            continue
        algorithm, separator, encoded = digest.partition("=")
        if not separator or algorithm not in {"sha256", "sha384", "sha512"}:
            raise ValueError("Wheel RECORD requires a strong declared digest")
        observed = (
            base64.urlsafe_b64encode(hashlib.new(algorithm, members[name]).digest())
            .rstrip(b"=")
            .decode("ascii")
        )
        if encoded != observed or size != str(len(members[name])):
            raise ValueError("Wheel RECORD member identity differs")
    for name in profile.licenses():
        if members[dist + "licenses/" + name] != (profile.source / name).read_bytes():
            raise ValueError("Wheel license bytes differ")
    source_members("wheel", {n: members[n] for n in runtime}, runtime, profile.where + "/")

    with zipfile.ZipFile(directory / "fairy.zip") as archive:
        portable = zip_members(archive)
    source_members("skill", portable, profile.skill(), "skills/")
    if portable.get("fairy/LICENSE") != (profile.source / "LICENSE").read_bytes():
        raise ValueError("Portable skill license differs from the project license")
    with tarfile.open(directory / profile.artifacts[1], mode="r:gz") as source_archive:
        members = tar_members(source_archive, prefix=profile.base + "/")
    egg = profile.where + "/" + profile.name + ".egg-info/"
    generated = {"PKG-INFO", "setup.cfg"} | {
        egg + n
        for n in (
            "PKG-INFO",
            "SOURCES.txt",
            "entry_points.txt",
            "top_level.txt",
            "dependency_links.txt",
            "requires.txt",
        )
    }
    dependencies = {Requirement(r) for r in profile.project["project"]["dependencies"]}
    if not dependencies:
        generated.remove(egg + "requires.txt")
    declared = profile.sdist()
    if set(members) != declared | generated:
        raise ValueError("Source distribution member set differs from MANIFEST and metadata profile")
    check_metadata(members["PKG-INFO"], profile)
    check_metadata(members[egg + "PKG-INFO"], profile)
    check_entries(members[egg + "entry_points.txt"], profile)
    if set(members[egg + "SOURCES.txt"].decode("utf-8").splitlines()) != set(members) - {
        "PKG-INFO",
        "setup.cfg",
    }:
        raise ValueError("SOURCES inventory differs from source distribution members")
    configuration = configparser.ConfigParser(interpolation=None)
    configuration.read_string(members["setup.cfg"].decode("utf-8"))
    if configuration.sections() != ["egg_info"] or dict(configuration["egg_info"]) != {
        "tag_build": "",
        "tag_date": "0",
    }:
        raise ValueError("Unexpected generated build configuration")
    if members[egg + "dependency_links.txt"].strip():
        raise ValueError("Unexpected generated dependency links")
    if {
        Requirement(r)
        for r in members.get(egg + "requires.txt", b"").decode("utf-8").splitlines()
        if r.strip()
    } != dependencies:
        raise ValueError("Source dependency inventory differs")
    if set(members[egg + "top_level.txt"].decode("utf-8").split()) != expected_top:
        raise ValueError("Source top-level package inventory differs")
    source_members("sdist", {n: members[n] for n in declared}, declared)
    return mappings
