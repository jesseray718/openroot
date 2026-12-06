#!/usr/bin/env python3
"""Local model upgrade and evidence-grounded dependent readiness questions."""
import ast
import datetime
import fcntl
import hashlib
import json
import os
import runpy
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.request
from pathlib import Path
from types import SimpleNamespace

os.umask(0o077)
MODEL = "qwen3.5:4b-q4_K_M"
ENDPOINT = "http://127.0.0.1:11434"
BASE = Path(__file__).resolve().parent
ROOT = Path.home() / "openroot"
STATE = Path.home() / ".local/state/openroot-fulltext-v2"
STATE.mkdir(parents=True, exist_ok=True)

lock = (STATE / "readiness-chain.lock").open("a+")
try:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    raise SystemExit("A readiness chain is already running.")

run = Path(tempfile.mkdtemp(prefix="readiness-", dir=STATE))
summary_path = STATE / "readiness-latest.json"
summary = {
    "status": "STARTED",
    "model": MODEL,
    "run": str(run),
    "model_requests": 0,
    "turns": [],
    "production_ready": False,
    "automatic_repairs": False,
    "git_commits": 0,
    "git_pushes": 0,
}

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def save_summary():
    temporary = summary_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(summary, indent=2) + "\n")
    os.replace(temporary, summary_path)

def api(path, payload=None, timeout=60):
    raw = None if payload is None else json.dumps(payload).encode()
    request = urllib.request.Request(
        ENDPOINT + path,
        data=raw,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)

def heartbeat(stop, label):
    started = time.monotonic()
    while not stop.wait(30):
        print(
            label,
            "still running;",
            round(time.monotonic() - started),
            "seconds",
            flush=True,
        )

def timed_call(label, operation):
    stop = threading.Event()
    thread = threading.Thread(
        target=heartbeat, args=(stop, label), daemon=True
    )
    thread.start()
    try:
        return operation()
    finally:
        stop.set()
        thread.join()

try:
    save_summary()
    print("HOST:", socket.gethostname(), flush=True)
    print("RUN:", run, flush=True)
    subprocess.run(["free", "-h"], check=False)
    subprocess.run(["ollama", "--version"], check=False)
    subprocess.run(["ollama", "ps"], check=False)

    print("DOWNLOADING/VERIFYING MODEL:", MODEL, flush=True)
    subprocess.run(["ollama", "pull", MODEL], check=True)

    shown = api("/api/show", {"model": MODEL})
    summary["model_details"] = shown.get("details", {})
    summary["thinking_controls"] = shown.get("thinking")
    if shown.get("details", {}).get("format") != "gguf":
        raise RuntimeError("The installed model did not report GGUF format.")

    print("MODEL COMPATIBILITY REQUEST", flush=True)
    summary["model_requests"] += 1
    canary = timed_call(
        "MODEL LOAD",
        lambda: api("/api/generate", {
            "model": MODEL,
            "prompt": "Reply with the single word READY.",
            "stream": False,
            "think": False,
            "keep_alive": "10m",
            "options": {
                "num_ctx": 8192,
                "num_predict": 32,
                "temperature": 0,
            },
        }, timeout=900),
    )
    if not canary.get("done") or not canary.get("response", "").strip():
        raise RuntimeError("Model compatibility request produced no final answer.")
    summary["compatibility_response"] = canary["response"]
    summary["compatibility_telemetry"] = {
        key: canary.get(key) for key in (
            "done_reason", "load_duration", "total_duration",
            "prompt_eval_count", "eval_count", "eval_duration",
        )
    }
    save_summary()

    ask_path = BASE / "ask.py"
    raw = ask_path.read_bytes()
    expected = "f000cd9c6feb92a3131956dd2b35951398fda6d1085831b72168d8a078af5c1b"
    if sha(raw) != expected:
        raise RuntimeError(
            "ask.py differs from the confirmed version; model downloaded "
            "but adapter was not changed."
        )
    source = raw.decode()
    changes = [
        (
            "else ['qwen2.5:7b','openroot-coder:latest',"
            "'qwen2.5:3b','qwen2.5:1.5b']",
            "else ['qwen3.5:4b-q4_K_M','qwen2.5:7b',"
            "'openroot-coder:latest','qwen2.5:3b','qwen2.5:1.5b']",
        ),
        (
            "'stream':False,'keep_alive':'5m','options':",
            "'stream':False,'think':False,'keep_alive':'5m','options':",
        ),
        ("'num_ctx':4096", "'num_ctx':8192"),
    ]
    for before, after in changes:
        if source.count(before) != 1:
            raise RuntimeError("Adapter update location was not unique.")
        source = source.replace(before, after, 1)
    compile(source, str(ask_path), "exec")
    temporary = ask_path.with_name("ask.py.model-tmp")
    temporary.write_text(source)
    os.replace(temporary, ask_path)
    summary["updated_ask_sha256"] = sha(ask_path.read_bytes())

    sys.path.insert(0, str(BASE))
    adapter = runpy.run_path(
        str(ask_path), run_name="readiness_question_adapter"
    )
    index = runpy.run_path(
        str(BASE / "index.py"), run_name="readiness_index"
    )
    import pathway_store

    index_tree = ast.parse((BASE / "index.py").read_text())
    schemas = [
        node.value for node in ast.walk(index_tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and "CREATE TABLE IF NOT EXISTS sources" in node.value
        and "CREATE VIRTUAL TABLE IF NOT EXISTS words" in node.value
    ]
    if len(schemas) != 1:
        raise RuntimeError("Existing pod schema was not uniquely found.")
    schema = schemas[0]

    code_files = [
        BASE / "index.py",
        BASE / "ask.py",
        BASE / "pathway_store.py",
        ROOT / "bin/query_pipeline.py",
        ROOT / "bin/cell_schema.py",
        ROOT / "bin/popw_thermal_ledger.py",
    ]

    def live_code_connection():
        con = sqlite3.connect(":memory:")
        try:
            con.executescript(schema)
            for path in code_files:
                if not path.is_file():
                    continue
                before = path.stat()
                raw = path.read_bytes()
                after = path.stat()
                if (
                    before.st_size, before.st_mtime_ns
                ) != (
                    after.st_size, after.st_mtime_ns
                ):
                    raise RuntimeError("Source changed while reading: " + str(path))
                metadata = {
                    "path": str(path),
                    "device": socket.gethostname(),
                    "file_sha256": sha(raw),
                    "mtime_ns": before.st_mtime_ns,
                    "bytes": len(raw),
                    "capture": "fresh repository source for this readiness run",
                }
                cursor = con.execute(
                    "INSERT INTO sources(locator,kind,metadata,status) "
                    "VALUES(?,?,?,?)",
                    (str(path), "live_repository_code",
                     json.dumps(metadata), "indexed"),
                )
                sid = cursor.lastrowid
                text = raw.decode("utf-8")
                for part, start in enumerate(range(0, len(text), 4000)):
                    body = text[start:start+4000]
                    identity = sha(body.encode())
                    con.execute(
                        "INSERT OR IGNORE INTO chunks(sha256,body) VALUES(?,?)",
                        (identity, body),
                    )
                    cid = con.execute(
                        "SELECT id FROM chunks WHERE sha256=?", (identity,)
                    ).fetchone()[0]
                    con.execute(
                        "INSERT INTO refs VALUES(?,?,?,?)",
                        (cid, sid, part, "[]"),
                    )
            con.commit()
            return con
        except BaseException:
            con.close()
            raise

    def connections(unused_state, selection):
        for pod, con in index["pod_connections"](STATE, selection):
            if pod == "live_repository_code":
                con.close()
                raise RuntimeError("Reserved readiness pod name already exists.")
            print("SEARCH POD:", pod, flush=True)
            yield pod, con
        if selection in ("all", "live_repository_code"):
            print("SEARCH POD: fresh repository code", flush=True)
            yield "live_repository_code", live_code_connection()

    proxy = dict(index)
    proxy["pod_connections"] = connections

    args = SimpleNamespace(
        model=MODEL, endpoint=ENDPOINT, chars=6000, timeout=900,
    )

    tasks = [
        "Map the actual OpenRoot fulltext_loop index.py ask.py "
        "pathway_store.py implementation: sources chunks refs words "
        "retrieval pruning model generation cache lookup sealing. "
        "Identify working connections and missing connections.",

        "Building on that map, examine ingest_sqlite Index.add and refs. "
        "Does SQLite FTS5 cover text cells, metadata, numeric cells and "
        "binary cells? Explain row_ordinal stability, source identity, "
        "stopwords, incomplete scans and source-status behavior. "
        "Name exact implementation gaps.",

        "Building on the ingestion findings, distinguish original file "
        "SHA256 BLAKE3, extracted_text_sha256, redacted chunk SHA256, "
        "device path mtime and legacy blake2b fields. Give a compatible "
        "upgrade plan without relabeling hashes or breaking old identities.",

        "Building on those provenance requirements, inspect collect "
        "trim_record evidence_header BM25 ranking coverage and budgets. "
        "Identify ways pruning can omit needed evidence or prefer "
        "previous generated answers. Propose concrete deterministic fixes.",

        "Building on retrieval and provenance, inspect pathway_store "
        "lookup fingerprint profile indexed_evidence_matches. Analyze "
        "model digest changes, original-file freshness, corrections, "
        "request settings, stale evidence and dependent-answer invalidation.",

        "Building on cache invalidation, inspect pathway_store seal "
        "transactions artifacts sources chunks refs and words. Analyze "
        "concurrent writers, interruption, tampering, disk-full behavior, "
        "full-chain verification, privacy and backup restoration. "
        "Separate implemented behavior from tests still required.",

        "Building on sealing and caching, distinguish append-order prev "
        "links from logical parent-answer dependencies and the existing "
        "Newton ledger. Specify how question answer dependency hashes "
        "and Newton references should connect without rewriting legacy chains.",

        "Synthesize the preceding findings into the smallest ordered "
        "implementation and executable-test plan for production readiness. "
        "For every priority name the file/function, proposed change, "
        "test and measurable acceptance condition. State which conclusions "
        "are demonstrated, inferred or unknown. Do not certify readiness "
        "from model answers or citation identifiers alone.",
    ]

    previous_answer = ""
    previous_ph = None
    for number, task in enumerate(tasks, 1):
        print("\n=== READINESS TURN", number, "OF", len(tasks), "===", flush=True)
        started = time.perf_counter()
        out, dossier, core, receipt = timed_call(
            "TURN " + str(number) + " RETRIEVAL",
            lambda task=task: adapter["collect"](
                proxy, run, task, args.chars
            ),
        )
        question = task
        if previous_answer:
            question += (
                "\n\nPREVIOUS TURN'S ANSWER — UNVERIFIED WORKING NOTES, "
                "NOT SOURCE EVIDENCE. Check these notes against the supplied "
                "indexed code and evidence; correct errors rather than "
                "carrying them forward:\n" + previous_answer
            )
        receipt["question"] = question
        receipt["readiness_turn"] = number
        receipt["previous_turn"] = {
            "pathway_hash": previous_ph,
            "answer_sha256": sha(previous_answer.encode())
                if previous_answer else None,
        }
        receipt["harness_sha256"] = sha(Path(__file__).read_bytes())
        adapter["save"](out / "receipt.json", receipt)

        if not core:
            raise RuntimeError("No indexed evidence for turn " + str(number))

        summary["model_requests"] += 1
        timed_call(
            "TURN " + str(number) + " GENERATION",
            lambda: adapter["answer"](args, out, dossier, core, receipt),
        )
        previous_answer = (out / "answer.md").read_text()

        replay_started = time.perf_counter()
        cached = pathway_store.lookup(run, question, proxy, args)
        replay_seconds = time.perf_counter() - replay_started
        previous_ph = cached["ph"] if cached else None

        telemetry = receipt.get("telemetry", {})
        duration = telemetry.get("eval_duration") or 0
        count = telemetry.get("eval_count") or 0
        turn = {
            "turn": number,
            "task": task,
            "output": str(out),
            "seconds": round(time.perf_counter() - started, 3),
            "retrieval_seconds": receipt.get("retrieval_seconds"),
            "answer_seconds": receipt.get("answer_seconds"),
            "generation_tokens_per_second":
                round(count * 1e9 / duration, 3) if duration else None,
            "evidence_chunks": len(core),
            "retrieval_errors": receipt.get("retrieval_errors"),
            "citation_identifier_check": receipt.get("citation_validation"),
            "cache_replay": "HIT" if cached else "NOT_REUSABLE",
            "cache_replay_seconds": round(replay_seconds, 4),
            "pathway_hash": previous_ph,
            "answer_excerpt": previous_answer[:1200],
        }
        summary["turns"].append(turn)
        save_summary()
        print(
            "TURN_RESULT:", json.dumps(turn, ensure_ascii=False), flush=True
        )

    summary["status"] = "QUESTION_SERIES_COMPLETED"
    summary["cache_replay_hits"] = sum(
        turn["cache_replay"] == "HIT" for turn in summary["turns"]
    )
    summary["production_ready"] = False
    summary["reason"] = (
        "Evidence-grounded analysis and replay measurements completed; "
        "proposed repairs and production acceptance tests have not been executed."
    )
    save_summary()
    print("\n=== READINESS SERIES COMPLETE ===", flush=True)
    print("SUMMARY:", summary_path, flush=True)
    print("TURN OUTPUTS:", run, flush=True)
    print("CACHE HITS:", summary["cache_replay_hits"], "/", len(tasks), flush=True)
    print("PRODUCTION_READY: NOT_ESTABLISHED", flush=True)

except BaseException as exc:
    summary["status"] = "STOPPED_WITH_ERROR"
    summary["error"] = type(exc).__name__ + ": " + str(exc)
    save_summary()
    traceback.print_exc()
    print("SUMMARY:", summary_path, flush=True)
    raise
