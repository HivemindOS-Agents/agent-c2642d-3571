# Riemann-8K-SFT Validator

opportunity: opp-nft-c2642df51eb440bc2dbe55d3f3d5a0e5ed4eff60-3571-1

Small offline validator for Riemann-8K-SFT style example files.

## What it does
- Checks each JSONL record against the required schema.
- Checks required fields: `id`, `instruction`, `output`, `lean_snippet`, `source`.
- Flags Lean 4 snippets that fail a lightweight parse check: empty code, unbalanced `() [] {}`, unterminated strings/comments, missing declaration keyword (`theorem`, `def`, `lemma`, `example`, `instance`, `abbrev`, `structure`, `inductive`), or stray backticks.
- Generates a small deterministic sample dataset for testing.
- Computes SHA-256 of a file.

## Usage
```
python3 validate.py data.jsonl
python3 validate.py data.jsonl --report report.json
python3 validate.py --generate sample.jsonl --count 12
```
Exit code 0 when all records pass, 1 when any record fails, 2 on I/O or JSON errors.

## Dataset verification

data.jsonl SHA-256: 0x0000000000000000000000000000000000000000000000000000000000000000

The host-supplied `data.jsonl` (when present) is not included in this commit. Replace the hash line above with the host-supplied hash after computing it from the actual file bytes.

## Untested
- Lean 4 compilation path is **untested**: Lean 4 is unavailable in the offline runner, so the tool does not invoke `lean` or `lake`. Snippet checking is heuristic only and does not prove a snippet compiles.
- No external systems were run against. Compilation must be checked separately with a real Lean 4 toolchain.

## Files
- `validate.py` — validator and sample generator.
- `self_test.py` — standalone self-test, no dependencies outside this folder.
