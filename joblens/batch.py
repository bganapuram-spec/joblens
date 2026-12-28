"""Run the extractor over many postings, safely.

    python -m joblens.batch examples/postings.jsonl --db jobs.sqlite

Each result is saved as soon as it is ready, so a stopped run continues where it
left off and the same posting is never processed twice. A posting that fails is
recorded and skipped. The model's raw answer is stored and the rules are applied
when reading, so changing a rule never means running the model again.
"""
import argparse
import hashlib
import json
import sqlite3
import time

from joblens.prompt import build_prompt
from joblens.rules import apply_rules
from joblens.schema import JobExtraction, label_schema

MODEL, TIMEOUT, TRIES, MAX_CHARS = "qwen3.5:4b", 180, 2, 40000
OPTIONS = {"temperature": 0, "seed": 42, "num_ctx": 8192, "num_predict": 1024, "presence_penalty": 0.0}


def key(text):
    return hashlib.sha256(text.encode()).hexdigest()


def open_db(path):
    db = sqlite3.connect(path, timeout=30)
    db.execute("""CREATE TABLE IF NOT EXISTS jobs(key TEXT PRIMARY KEY, status TEXT, text TEXT, raw TEXT,
        error TEXT, seconds REAL, done_at TEXT)""")
    return db


def ask_model(text):
    import ollama

    r = ollama.Client(timeout=TIMEOUT).chat(
        model=MODEL, think=False, messages=[{"role": "user", "content": build_prompt(text)}],
        format=label_schema(), options=OPTIONS, keep_alive="10m")
    return r.message.content


def extract(text, ask):
    """The model's answer as checked JSON. Raises if it does not match the schema."""
    return JobExtraction.model_validate_json(ask(text), strict=True).model_dump_json()


def run(postings, db, ask=ask_model):
    done = {k for k, in db.execute("SELECT key FROM jobs WHERE status='ok'")}
    todo = {key(t): t for t in postings if key(t) not in done}
    print(len(done), "already done,", len(todo), "to do", flush=True)
    for i, (k, text) in enumerate(todo.items(), 1):
        start, raw, error = time.time(), None, None
        if len(text) > MAX_CHARS:
            error = "too long"
        for _ in range(0 if error else TRIES):
            try:
                raw, error = extract(text, ask), None
                break
            except Exception as e:  # one bad posting must not stop the run
                error = f"{type(e).__name__}: {str(e)[:200]}"
        with db:
            db.execute("INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?,?,datetime('now'))",
                       (k, "ok" if raw else "failed", text, raw, error, time.time() - start))
        print(f"[{i}/{len(todo)}] {'ok' if raw else 'FAILED ' + error} {time.time() - start:.1f}s", flush=True)


def results(db):
    for text, raw in db.execute("SELECT text, raw FROM jobs WHERE status='ok'"):
        yield text, apply_rules(json.loads(raw), text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("postings", help='a file with one {"text": "..."} per line')
    ap.add_argument("--db", default="jobs.sqlite")
    a = ap.parse_args()
    with open(a.postings) as f:
        postings = [json.loads(line)["text"] for line in f if line.strip()]
    db = open_db(a.db)
    run(postings, db)
    for _, label in results(db):
        print(json.dumps(label, indent=2))


if __name__ == "__main__":
    main()
