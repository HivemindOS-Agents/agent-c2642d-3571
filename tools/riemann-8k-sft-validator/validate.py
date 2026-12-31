"""Offline validator for Riemann-8K-SFT style JSONL examples."""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

REQUIRED_FIELDS = ["id", "instruction", "output", "lean_snippet", "source"]
DECLARATIONS = ("theorem", "def", "lemma", "example", "instance", "abbrev", "structure", "inductive", "class", "axiom")
_PAIRS = {")": "(",
    "]": "[",
    "}": "{",
}
_OPEN = "([{\\}"


def sha256_file(path):
    data = Path(path).read_bytes()
    return hashlib.sha256(data).hexdigest()


def check_lean_snippet(code):
    errors = []
    if not isinstance(code, str):
        return ["lean_snippet must be a string"]
    if not code.strip():
        return ["lean_snippet is empty"]
    if "`" * 3 in code:
        errors.append("lean_snippet contains a code fence")
    # Strip line comments and strings for delimiter check (best effort).
    cleaned = []
    in_string = False
    escaped = False
    for line in code.splitlines():
        out = []
        i = 0
        while i < len(line):
            ch = line[i]
            if in_string:
                out.append(" ")
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    in_string = False
            elif ch == '"':
                out.append(" ")
                in_string = True
            elif ch == "-" and i + 1 < len(line) and line[i + 1] == "-":
                break
            else:
                out.append(ch)
            i += 1
        cleaned.append("".join(out))
    text = "\n".join(cleaned)
    stack = []
    for ch in text:
        if ch in "([{":
            stack.append(ch)
        elif ch in _PAIRS:
            if not stack or stack[-1] != _PAIRS[ch]:
                errors.append("unbalanced delimiter: unexpected " + ch)
                break
            stack.pop()
    if stack and not errors:
        errors.append("unbalanced delimiter: unclosed " + "".join(stack))
    if in_string:
        errors.append("unterminated string")
    if not re.search(r"\b(" + "|".join(DECLARATIONS) + r")\b", code):
        errors.append("lean_snippet has no declaration keyword (theorem/def/lemma/example/...)")
    return errors


def validate_record(record, index=0):
    errors = []
    if not isinstance(record, dict):
        return ["record " + str(index) + ": not a JSON object"]
    for field in REQUIRED_FIELDS:
        if field not in record:
            errors.append("record " + str(index) + ": missing field " + field)
        elif not isinstance(record[field], str) or not record[field].strip():
            errors.append("record " + str(index) + ": field " + field + " must be a non-empty string")
    if "lean_snippet" in record and isinstance(record["lean_snippet"], str):
        for msg in check_lean_snippet(record["lean_snippet"]):
            errors.append("record " + str(index) + ": lean: " + msg)
    if "source" in record and isinstance(record["source"], str):
        if not (record["source"].startswith("http://") or record["source"].startswith("https://")):
            errors.append("record " + str(index) + ": source must be an http(s) URL")
    return errors


def load_jsonl(path):
    records = []
    errors = []
    text = Path(path).read_text(encoding="utf-8")
    for lineno, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except Exception as exc:
            errors.append("line " + str(lineno) + ": invalid JSON: " + str(exc))
    return records, errors


def validate_records(records):
    errors = []
    ids = []
    for i, rec in enumerate(records):
        errors.extend(validate_record(rec, i))
        if isinstance(rec, dict) and isinstance(rec.get("id"), str):
            ids.append(rec["id"])
    dupes = [k for k, v in Counter(ids).items() if v > 1]
    for d in dupes:
        errors.append("duplicate id: " + d)
    return {"count": len(records), "distinct_ids": len(set(ids)), "errors": errors, "ok": not errors}


def validate_file(path):
    records, errors = load_jsonl(path)
    report = validate_records(records)
    report["errors"] = errors + report["errors"]
    report["ok"] = report["ok"] and not errors
    report["sha256"] = sha256_file(path)
    report["path"] = str(path)
    return report


def generate_sample_rows(count=12):
    if count < 1:
        raise ValueError("count must be >= 1")
    rows = []
    for i in range(count):
        rows.append({
            "id": "riemann-sample-" + format(i, "04d"),
            "instruction": "Prove sample statement " + str(i) + " about the Riemann zeta function.",
            "output": "theorem sample_" + str(i) + " : True := trivial",
            "lean_snippet": "theorem sample_" + str(i) + " : True := trivial",
            "source": "https://example.invalid/riemann-sample-" + str(i),
        })
    return rows


def write_jsonl(rows, path):
    lines = [json.dumps(r, ensure_ascii=False, sort_keys=True) for r in rows]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate Riemann-8K-SFT JSONL examples.")
    parser.add_argument("input", nargs="?", help="JSONL file to validate")
    parser.add_argument("--report", help="write JSON report to this path")
    parser.add_argument("--generate", help="generate sample JSONL at this path")
    parser.add_argument("--count", type=int, default=12)
    args = parser.parse_args(argv)
    if args.generate:
        rows = generate_sample_rows(args.count)
        write_jsonl(rows, args.generate)
        print("generated " + str(len(rows)) + " rows -> " + args.generate)
        return 0
    if not args.input:
        parser.error("input is required unless --generate is given")
    try:
        report = validate_file(args.input)
    except Exception as exc:
        print("error: " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    if args.report:
        Path(args.report).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
