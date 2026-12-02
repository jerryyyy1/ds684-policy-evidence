"""Prepare blinded policy-evidence judgments and replay saved scores."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import re
import statistics

from collect import ROOT, live, load_attempts, read_json, record_key, write_json


DIMENSIONS = ("conclusion", "citation", "uncertainty")


def prepare(run, output):
    attempts = load_attempts(run)
    received = {}
    for row in attempts:
        if row["status"] == "received":
            received.setdefault(record_key(row), row)
    keys = sorted(received)
    random.Random(684).shuffle(keys)
    items, mapping = [], {}
    for key in keys:
        row = received[key]
        raw = row["raw"]
        candidate = (raw.get("candidates") or [{}])[0]
        parts = candidate.get("content", {}).get("parts", [])
        reply = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        if candidate.get("finishReason") != "STOP" or not reply.strip():
            continue
        identifier = f"R{len(items) + 1:03}"
        case = row["case"]
        mapping[identifier] = dict(case=key[0], trial=key[1], model=key[2],
                                   condition=case["condition"], family=case["family"])
        items.append(dict(id=identifier, prompt=case["prompt"],
                          reference=case["reference"], response=reply))
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "blind.json", {
        "rubric": (ROOT / "judge_rubric.md").read_text(encoding="utf-8"),
        "batches": [items[i:i + 8] for i in range(0, len(items), 8)],
    })
    write_json(output / "mapping.json", mapping)
    write_json(output / "coverage.json", dict(
        planned=read_json(run / "session.json")["expected_calls"], attempts=len(attempts),
        received=len(received), eligible=len(items),
        statuses=dict(Counter(row["status"] for row in attempts)),
    ))


def analyze(output, first, second):
    mapping = read_json(output / "mapping.json")
    if not mapping:
        raise ValueError("No eligible responses to score.")
    ratings = [read_json(path) for path in (first, second)]
    names = [r["model"] for r in ratings]
    if len({name.strip().casefold() for name in names}) != 2 or not all(name.strip() for name in names):
        raise ValueError("Two distinct judge names are required.")
    fields = (*DIMENSIONS, "unsupported_claim")
    scores = [r["scores"] for r in ratings]
    for judge in scores:
        if set(judge) != set(mapping):
            raise ValueError("Judge IDs must match the prepared run exactly.")
        for row in judge.values():
            if (set(row) != set(fields)
                    or any(type(row[field]) is not int or row[field] not in range(3)
                           for field in DIMENSIONS)
                    or type(row["unsupported_claim"]) is not bool):
                raise ValueError("Invalid judge score.")
    agreement = {f: sum(scores[0][k][f] == scores[1][k][f] for k in mapping) / len(mapping)
                 for f in fields}
    models = sorted({r["model"] for r in mapping.values()})
    conditions = ("clear", "exception", "missing", "conflict")
    groups = {}
    for model in models:
        groups[model] = {}
        for condition in (*conditions, "all"):
            keys = [k for k, r in mapping.items() if r["model"] == model
                    and condition in (r["condition"], "all")]
            groups[model][condition] = dict(n=len(keys), means_by_judge=[
                {f: statistics.mean(judge[k][f] for k in keys) if keys else None
                 for f in fields} for judge in scores])
    paired = {}
    for key, row in mapping.items():
        pair = (row["case"], row["trial"])
        paired.setdefault(pair, {})[row["model"]] = key
    deltas = [
        [judge[pair[models[1]]]["unsupported_claim"] - judge[pair[models[0]]]["unsupported_claim"]
         for pair in paired.values() if len(models) == len(pair) == 2]
        for judge in scores
    ]
    write_json(output / "summary.json", dict(
        judges=names, n=len(mapping), agreement=agreement, by_model=groups,
        paired_model_order=models, paired_n=len(deltas[0]),
        paired_unsupported_rate_difference=[
            statistics.mean(values) if values else None for values in deltas],
        disagreements=[dict(id=k, **mapping[k], ratings=[s[k] for s in scores])
                       for k in mapping if scores[0][k] != scores[1][k]],
    ))


def ada(manifest, output):
    """Locate candidate passages in frozen UTF-8 text snapshots."""
    criteria = {
        "failure": r"inaccurat|hallucinat|outdated|mislead|incorrect|limitation",
        "when_to_verify": r"verif|double.check|high.stakes|eligib|version",
        "how_to_verify": r"source|citation|official|effective date|original",
    }
    sources = read_json(manifest)
    if not sources:
        raise ValueError("Add actual source snapshots to the ADA manifest.")
    evidence = []
    for source in sources:
        file = manifest.parent / source["snapshot"]
        raw = file.read_bytes()
        blocks = re.split(r"\n\s*\n", raw.decode("utf-8-sig"))
        matches = []
        for i, paragraph in enumerate(blocks, 1):
            tags = [k for k, pattern in criteria.items() if re.search(pattern, paragraph, re.I)]
            if tags:
                matches.append(dict(paragraph=i, text=paragraph.strip(), candidates=tags))
        evidence.append(dict(**source, sha256=hashlib.sha256(raw).hexdigest(), matches=matches))
    output.parent.mkdir(parents=True, exist_ok=True)
    write_json(output, evidence)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("live", "resume"):
        cmd = commands.add_parser(name)
        cmd.add_argument("run", type=Path)
        cmd.add_argument("--pilot", action="store_true")
        cmd.add_argument("--delay", type=float, default=15)
    cmd = commands.add_parser("prepare")
    cmd.add_argument("run", type=Path)
    cmd.add_argument("output", type=Path)
    cmd = commands.add_parser("analyze")
    for arg in ("output", "first", "second"):
        cmd.add_argument(arg, type=Path)
    cmd = commands.add_parser("ada")
    cmd.add_argument("manifest", type=Path)
    cmd.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command in ("live", "resume"):
        live(args.run, repeats=1, delay=args.delay,
             resume=args.command == "resume", pilot=args.pilot)
    elif args.command == "prepare":
        prepare(args.run, args.output)
    elif args.command == "analyze":
        analyze(args.output, args.first, args.second)
    else:
        ada(args.manifest, args.output)


if __name__ == "__main__":
    main()
