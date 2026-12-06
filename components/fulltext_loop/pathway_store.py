"""SQLite pathway bridge for the recovered full-text question adapter."""
import hashlib
import json
import sqlite3
import sys
import time
from pathlib import Path

def canonical(value):
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def fingerprint():
    base = Path(__file__).resolve().parent
    return {
        name: sha((base / name).read_bytes())
        for name in ("ask.py", "index.py", "pathway_store.py")
    }

def profile(args):
    return {
        "requested_model": args.model,
        "endpoint": args.endpoint,
        "characters": args.chars,
    }

def file_digest(path):
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            digest.update(block)
            size += len(block)
    return {"sha256": digest.hexdigest(), "bytes": size}

def database(state):
    return state / "pathways.pod.sqlite3"

def indexed_evidence_matches(core, module, state):
    connections = {}
    try:
        for pod, con in module["pod_connections"](state, "all"):
            connections.setdefault(pod, []).append(con)
        for item in core:
            candidates = connections.get(item["pod"], [])
            if len(candidates) != 1:
                return False
            con = candidates[0]
            identity = item["chunk_sha256"]
            rows = con.execute(
                "SELECT id,body FROM chunks WHERE sha256=?", (identity,)
            ).fetchall()
            if len(rows) != 1:
                return False
            cid, body = rows[0]
            if not isinstance(body, str) or sha(body.encode()) != identity:
                return False
            current = module["refs"](con, cid)
            normalize = lambda refs: sorted(canonical(x) for x in refs)
            if normalize(current) != normalize(item["locations"]):
                return False
        return bool(core)
    finally:
        for group in connections.values():
            for con in group:
                con.close()

def lookup(state, question, module, args):
    path = database(state)
    if not path.is_file():
        return None
    con = None
    try:
        con = sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)
        con.execute("PRAGMA query_only=ON")
        row = con.execute(
            "SELECT ph,record FROM pathways WHERE question_sha256=? "
            "ORDER BY rowid DESC LIMIT 1",
            (sha(question.encode()),)
        ).fetchone()
        if row is None:
            return None
        ph, text = row
        record = json.loads(text)
        if sha(canonical(record).encode()) != ph:
            raise ValueError("cached record hash mismatch")
        if record["question"] != question:
            raise ValueError("cached question mismatch")
        if record["implementation"] != fingerprint():
            return None
        if record["request_profile"] != profile(args):
            return None
        if sha(record["answer"].encode()) != record["answer_sha256"]:
            raise ValueError("cached answer hash mismatch")
        if not indexed_evidence_matches(record["core"], module, state):
            print("PATHWAY_CACHE: MISS (indexed evidence changed)", flush=True)
            return None
        return {"ph": ph, "record": record}
    except Exception as exc:
        print("PATHWAY_CACHE: NOT_REUSED:", str(exc), file=sys.stderr)
        return None
    finally:
        if con is not None:
            con.close()

def seal(state, out, core, receipt, args):
    validation = receipt.get("citation_validation", {})
    if (
        not core
        or validation.get("status") != "IDENTIFIERS_VALID"
        or receipt.get("retrieval_errors")
        or receipt.get("telemetry", {}).get("done_reason") == "length"
    ):
        print(
            "PATHWAY_CACHE: answer retained, not cached "
            "(citations, retrieval completeness, or output length)",
            flush=True
        )
        return None

    names = (
        "full-dossier.jsonl", "core.json", "core.txt",
        "prompt.txt", "answer.md", "receipt.json",
    )
    artifacts = {
        name: file_digest(out / name)
        for name in names if (out / name).is_file()
    }
    answer = (out / "answer.md").read_text()
    record = {
        "version": 1,
        "hash_algorithm": "sha256",
        "created_ns": time.time_ns(),
        "question": receipt["question"],
        "question_sha256": sha(receipt["question"].encode()),
        "answer": answer,
        "answer_sha256": sha(answer.encode()),
        "model": receipt.get("model"),
        "implementation": fingerprint(),
        "request_profile": profile(args),
        "core": core,
        "receipt": receipt,
        "artifacts": artifacts,
        "evidence_scope": "indexed bodies and source-reference metadata",
        "original_file_freshness_verified": False,
        "claim_support_verified": False,
    }
    state.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(database(state), timeout=30)
    try:
        con.executescript(POD_SCHEMA)
        con.executescript("""
            CREATE TABLE IF NOT EXISTS pathways(
                ph TEXT PRIMARY KEY,
                question_sha256 TEXT NOT NULL,
                record TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS pathway_question
                ON pathways(question_sha256);
        """)
        con.execute("BEGIN IMMEDIATE")
        tail = con.execute(
            "SELECT ph,record FROM pathways ORDER BY rowid DESC LIMIT 1"
        ).fetchone()
        if tail and sha(canonical(json.loads(tail[1])).encode()) != tail[0]:
            raise ValueError("existing pathway tip hash mismatch")
        record["prev"] = tail[0] if tail else None
        text = canonical(record)
        ph = sha(text.encode())
        con.execute(
            "INSERT INTO pathways VALUES(?,?,?)",
            (ph, record["question_sha256"], text),
        )

        def add_source(label, segments, metadata):
            locator = "pathway:" + ph + "/" + label
            cursor = con.execute(
                "INSERT INTO sources(locator,kind,metadata,status) "
                "VALUES(?,?,?,?)",
                (locator, "query_pathway", canonical(metadata), "indexed"),
            )
            sid = cursor.lastrowid
            for part, body in enumerate(segments):
                identity = sha(body.encode())
                con.execute(
                    "INSERT OR IGNORE INTO chunks(sha256,body) VALUES(?,?)",
                    (identity, body),
                )
                cid = con.execute(
                    "SELECT id FROM chunks WHERE sha256=?", (identity,)
                ).fetchone()[0]
                con.execute(
                    "INSERT INTO refs(cid,sid,part,secret_refs) VALUES(?,?,?,?)",
                    (cid, sid, part, "[]"),
                )

        add_source("sealed-record", [text], {"pathway_hash": ph})
        for name, digest in artifacts.items():
            observed = hashlib.sha256()
            observed_size = 0
            def segments():
                nonlocal observed_size
                with (out / name).open("rb") as stream:
                    for raw in stream:
                        observed.update(raw)
                        observed_size += len(raw)
                        yield raw.decode("utf-8")
            add_source(
                name, segments(),
                {"pathway_hash": ph, "artifact": name, **digest},
            )
            if (
                observed.hexdigest() != digest["sha256"]
                or observed_size != digest["bytes"]
            ):
                raise ValueError("artifact changed while sealing: " + name)
        con.commit()
        return ph
    except BaseException:
        con.rollback()
        raise
    finally:
        con.close()

POD_SCHEMA = "\n            PRAGMA journal_mode=WAL;\n            CREATE TABLE IF NOT EXISTS sources(id INTEGER PRIMARY KEY,locator TEXT UNIQUE,kind TEXT,metadata TEXT,status TEXT);\n            CREATE TABLE IF NOT EXISTS chunks(id INTEGER PRIMARY KEY,sha256 TEXT UNIQUE,body TEXT);\n            CREATE TABLE IF NOT EXISTS refs(cid INTEGER,sid INTEGER,part INTEGER,secret_refs TEXT,UNIQUE(cid,sid,part));\n            CREATE INDEX IF NOT EXISTS refs_cid ON refs(cid);\n            CREATE INDEX IF NOT EXISTS refs_sid ON refs(sid);\n            CREATE VIRTUAL TABLE IF NOT EXISTS words USING fts5(body,content='chunks',content_rowid='id',tokenize='unicode61 remove_diacritics 0',detail=full);\n            CREATE TRIGGER IF NOT EXISTS chunk_ai AFTER INSERT ON chunks BEGIN INSERT INTO words(rowid,body) VALUES(new.id,new.body); END;\n            "
