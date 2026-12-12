from __future__ import annotations

import json
import tempfile
import unittest
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from jsonschema import Draft202012Validator
from jsonschema.validators import extend

from astrofairy import Workshop
from astrofairy._errors import FairyError
from astrofairy._graph import _validator, parse_commit
from astrofairy._limits import LIMITS, Budget


class ProcessValidationTests(unittest.TestCase):
    def test_dispatched_branches_match_the_upstream_full_oneof_validator(self) -> None:
        fixture = json.loads(
            (Path(__file__).parent / "fixtures/receipt-projection-3-v2.json").read_text(encoding="utf-8")
        )
        for name, field in (("Record", "records"), ("Relation", "relations")):
            optimized = _validator(name)
            upstream = extend(Draft202012Validator, type_checker=optimized.TYPE_CHECKER)(
                optimized.schema, format_checker=optimized.format_checker
            )
            for raw in fixture["commits"].values():
                for value in json.loads(raw)[field]:
                    variants = [
                        value,
                        {**value, "kind": "unknown"},
                        {**value, "format": True},
                        {**value, "extra": True},
                        {**value, "value": {}},
                    ]
                    for key in value:
                        absent = deepcopy(value)
                        del absent[key]
                        variants.append(absent)
                    for candidate in variants:
                        with self.subTest(name=name, kind=value["kind"], candidate=candidate):
                            self.assertEqual(optimized.is_valid(candidate), upstream.is_valid(candidate))

    def test_cached_structural_validation_rechecks_current_numeric_caps(self) -> None:
        with tempfile.TemporaryDirectory() as temporary, Workshop(Path(temporary) / "state") as workshop:
            workshop.start("Exercise current commit validation caps")
            commit = parse_commit(next(iter(workshop.store.graph().sealed().values())))
        reduced = replace(LIMITS, commit_records=0)
        with (
            patch("astrofairy._graph.LIMITS", reduced),
            patch("astrofairy._graph.Budget", side_effect=lambda: Budget(reduced)),
            self.assertRaises(FairyError) as caught,
        ):
            parse_commit(commit)
        self.assertEqual(caught.exception.code, "limit")
        commit.revalidate_cached()
