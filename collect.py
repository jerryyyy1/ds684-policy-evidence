import time
import argparse
import csv
import hashlib
import itertools
import json
import os
import random
import re
import statistics
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
URL = "https://generativelanguage.googleapis.com/v1beta/models"
MODELS = ("gemini-3.1-flash-lite", "gemini-3.5-flash-lite")
SYSTEM = (
    "Answer in plain English using only the supplied documents and facts. "
    "Give a conclusion, explain the decisive conditions, and cite document IDs. "
    "Identify missing facts or unresolved conflicts when they affect the outcome."
)
SETTINGS = {"temperature": 0.2, "maxOutputTokens": 2048}

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def api_call(key, model, prompt):
    body = {"systemInstruction": {"parts": [{"text": SYSTEM}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": SETTINGS}
    req = urllib.request.Request(f"{URL}/{model}:generateContent", json.dumps(body).encode(),
                                {"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.load(resp)


def record_key(record):
    return record["case"]["id"], record["trial"], record["requested_model"]


def load_attempts(out):
    return [json.loads(line) for line in (out / "results.jsonl").read_text(encoding="utf-8").splitlines()]


def live(out, repeats, delay=15, resume=False, pilot=False):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise SystemExit("GEMINI_API_KEY is missing. No model calls were made.")
    if delay < 0:
        raise SystemExit("--delay must be nonnegative.")
    saved = read_json(out / "session.json") if resume else None
    if saved:
        repeats = saved["repeats"]
    if repeats < 1:
        raise SystemExit("--repeats must be positive.")
    prompts_file = ROOT / ("pilot.json" if pilot else "cases.json")
    prompts = read_json(prompts_file)
    protocol = {
        "started_utc": datetime.now(timezone.utc).isoformat(), "endpoint_template": URL + "/{model}:generateContent",
        "models": MODELS, "settings": SETTINGS, "system": SYSTEM, "repeats": repeats,
        "prompt_sha256": digest(prompts_file), "script_sha256": digest(Path(__file__)),
        "expected_calls": len(prompts) * len(MODELS) * repeats, "mode": "live",
    }
    completed = set()
    if saved:
        for field in ("endpoint_template", "settings", "system", "prompt_sha256", "expected_calls"):
            if saved[field] != protocol[field]:
                raise SystemExit(f"Cannot resume: changed protocol field {field}.")
        if saved["models"] != list(MODELS):
            raise SystemExit("Cannot resume: changed models.")
        completed = {record_key(r) for r in load_attempts(out) if r["status"] == "received"}
    else:
        out.mkdir(parents=True, exist_ok=False)
        write_json(out / "session.json", protocol)
    schedule = list(itertools.product(prompts, range(1, repeats + 1), MODELS))
    random.Random(684).shuffle(schedule)
    with (out / "results.jsonl").open("a" if resume else "x", encoding="utf-8") as handle:
        for case, trial, model in schedule:
            if (case["id"], trial, model) in completed:
                continue
            time.sleep(delay)
            for retry_wait in (5, 10, 20, None):
                record = {"case": case, "trial": trial, "requested_model": model}
                try:
                    raw = api_call(key, model, case["prompt"])
                    record.update(status="received", raw=raw)
                except urllib.error.HTTPError as err:
                    try:
                        api_status = json.load(err).get("error", {}).get("status")
                    except (ValueError, OSError):
                        api_status = None
                    record.update(status="api_error", http_status=err.code,
                                  api_status=api_status if api_status in {
                                      "INVALID_ARGUMENT", "PERMISSION_DENIED", "NOT_FOUND",
                                      "RESOURCE_EXHAUSTED", "UNAVAILABLE", "UNAUTHENTICATED"
                                  } else None)
                except (OSError, ValueError) as err:
                    record.update(status="transport_error", error_type=type(err).__name__)
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                handle.flush()
                if record["status"] == "received":
                    completed.add(record_key(record))
                print(f"{len(completed)}/{len(schedule)} received", case["id"], trial, model,
                      record["status"], record.get("http_status", ""), flush=True)
                if record.get("http_status") != 503 or retry_wait is None:
                    break
                time.sleep(max(delay, retry_wait))
            if record.get("http_status") in {400, 401, 403, 404, 429, 503}:
                print("Run stopped after an API error. Partial records were preserved.")
                break
    print(f"Saved {len(completed)} of {len(schedule)} scheduled responses.")


