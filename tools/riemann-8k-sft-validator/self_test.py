"""Self-test for validate.py: imports the tool, runs it on sample and (if present) data.jsonl."""
import json
from pathlib import Path
import tempfile

import validate


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def main():
    # Sample generation: >=10 distinct rows with sources.
    rows = validate.generate_sample_rows(12)
    check(len(rows) >= 10, "sample must have >=10 rows")
    check(len({r["id"] for r in rows}) >= 10, "sample ids must be distinct")
    check(all(r["source"].startswith("https://") for r in rows), "sample sources")
    report = validate.validate_records(rows)
    check(report["ok"], "sample should validate: " + json.dumps(report["errors"]))
    # Lean heuristic: good vs bad.
    check(validate.check_lean_snippet("theorem t : True := trivial") == [], "good lean should pass")
    bad = validate.check_lean_snippet("theorem t : True := (trivial")
    check(bad, "unbalanced lean should fail")
    bad2 = validate.check_lean_snippet("True := trivial")
    check(bad2, "lean without declaration should fail")
    check(validate.check_lean_snippet("") != [], "empty lean should fail")
    # Schema: missing field + duplicate id.
    badrec = [{"id": "x", "instruction": "i"}]
    check(not validate.validate_records(badrec)["ok"], "missing fields should fail")
    dup = validate.validate_records(rows + [rows[0]])
    check(not dup["ok"], "duplicate id should fail")
    # File round-trip in a temp dir.
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "sample.jsonl"
        validate.write_jsonl(rows, p)
        frep = validate.validate_file(p)
        check(frep["ok"] and frep["count"] == 12, "file round-trip")
        check(len(frep["sha256"]) == 64, "sha256 length")
    # Host data.jsonl when present: >=10 distinct rows with sources.
    data = Path(__file__).resolve().parent / "data.jsonl"
    if data.exists():
        records, errs = validate.load_jsonl(data)
        check(not errs, "data.jsonl JSON errors: " + "; ".join(errs))
        check(len(records) >= 10, "data.jsonl must have >=10 rows")
        check(len({str(r.get('id')) for r in records if isinstance(r, dict)}) >= 10, "data.jsonl distinct ids")
        check(all(isinstance(r, dict) and r.get("source") for r in records), "data.jsonl sources")
        drep = validate.validate_records(records)
        print("data.jsonl rows=" + str(drep["count"]) + " ok=" + str(drep["ok"]))
    else:
        print("data.jsonl not present; sample checks only")
    print("self_test: all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
