"""AUD-R13: check E12 editorial candidates without running candidate code."""
import copy
import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAT = "products/python/finance_python_core_catalog.v1.0.0.json"
BASE = "13e5a083a774a9702ada183a776bdfcd60ab4ca1"
DIGEST = "3de9bcc9ec25f7bc1d96311a09785ff8c6d3059897404ddceefe7d0ef7e9b4d8"
FIELDS = (("finance", "when_not_to_use"), ("assurance", "limitations"))


def baseline():
    raw = (ROOT / CAT).read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raw = subprocess.check_output(["git", "-C", str(ROOT), "show", BASE + ":efx/" + CAT])
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Unexpected reference catalog")
    return json.loads(raw)


def check(candidate):
    ref = baseline()
    if len(candidate["items"]) != 38 or len(ref["items"]) != 38:
        raise ValueError("Expected 38 items")
    for before, after in zip(ref["items"], candidate["items"], strict=True):
        for group, key in FIELDS:
            values = after[group][key]
            if not isinstance(values, list) or not values or not all(
                    isinstance(v, str) and v.strip() for v in values):
                raise ValueError(f"{before['canonical_id']}: invalid {key}")
            if len(set(values)) != len(values) or not set(before[group][key]) <= set(values):
                raise ValueError(f"{before['canonical_id']}: duplicate or removed {key}")
            before[group][key] = values
    if json.dumps(ref, sort_keys=True) != json.dumps(candidate, sort_keys=True):
        raise ValueError("Out-of-scope change outside editorial fields")


class EditorialTests(unittest.TestCase):
    def setUp(self):
        self.sample = baseline()
        for item in self.sample["items"]:
            for group, key in FIELDS:
                item[group][key].append("Synthetic test")

    def test_editorial_only(self):
        check(self.sample)

    def test_reject_scope_and_content_errors(self):
        for path, value in [
            (("python", "code_example"), "changed"),
            (("finance", "when_not_to_use"), [" "]),
            (("assurance", "limitations"), ["duplicate"] * 2),
            (("assurance", "limitations"), "invalid"),
        ]:
            with self.subTest(path=path, value=value), self.assertRaises(ValueError):
                trial = copy.deepcopy(self.sample)
                trial["items"][0][path[0]][path[1]] = value
                check(trial)

    def test_preserve_existing_limits(self):
        row = next(x for x in self.sample["items"] if len(x["assurance"]["limitations"]) > 1)
        row["assurance"]["limitations"].pop(0)
        with self.assertRaises(ValueError):
            check(self.sample)

    def test_current_catalog(self):
        raw = (ROOT / CAT).read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        manifest = (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
        self.assertEqual([line for line in manifest if line.endswith("  " + CAT)],
                         [digest + "  " + CAT])
        archive = json.loads((ROOT / "archive/origem.json").read_bytes())
        self.assertEqual({v["path"]: k for k, v in archive.items()},
                         {line[66:]: line[:64] for line in manifest if line})
        if digest != DIGEST:
            self.assertEqual(archive[digest]["original_sha256"], DIGEST)
            check(json.loads(raw))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--candidate":
        check(json.loads(Path(sys.argv[2]).read_bytes()))
        print("38/38 editorial checks passed")
    else:
        unittest.main()
