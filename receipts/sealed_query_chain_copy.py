#!/usr/bin/env python3
"""sealed_query_chain_v0.py — Minimal prototype demonstrating convergent sealed query chains.

Usage:
    python3 sealed_query_chain_v0.py ask "your question here"
    python3 sealed_query_chain_v0.py show          # Display current chain state
    python3 sealed_query_chain_v0.py verify        # Verify chain integrity
    python3 sealed_query_chain_v0.py stats         # Show convergence statistics

This implements the core concept:
  Q_n -> FTS5 retrieval -> seal result -> append to immutable chain
  Next instance reads full chain before answering -> appends own contribution
  Convergence emerges through accumulated verified constraints
"""
import json, sqlite3, os, hashlib, sys, argparse
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
CHAIN_FILE = os.path.dirname(os.path.abspath(__file__)) + "/query_chain.jsonl"
HUB_PATH = HOME + "/bin/universal_pipeline/state/openroot_all_fts_hub.sqlite3"

STOP_WORDS = {'the','and','for','are','with','this','that','from','have','been','were',
              'they','their','what','when','where','which','about','would','could','should',
              'will','there','these','those','into','over','under','through','during','after',
              'before','above','below','between','among','within','without'}

def sha_text(t):
    return hashlib.sha256(t.encode()).hexdigest()

def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))

def get_last_hash():
    """Get previous hash or GENESIS seed."""
    if not os.path.exists(CHAIN_FILE):
        return "GENESIS"
    lines = [l for l in open(CHAIN_FILE) if l.strip()]
    if not lines:
        return "GENESIS"
    last = json.loads(lines[-1])
    return last.get("record_sha256", "GENESIS")

def retrieve_from_hub(question, max_results=5):
    """Query federated FTS5 hub for relevant passages."""
    words = question.lower().split()
    meaningful = [w.strip('.,!?;:"') for w in words if len(w) > 3 and w not in STOP_WORDS]
    
    if not meaningful:
        return []
    
    # Build OR query for top terms
    query = " OR ".join(f'"{t}"' for t in meaningful[:5])
    
    try:
        con = sqlite3.connect(f"file:{HUB_PATH}?mode=ro&immutable=1", uri=True)
        rows = con.execute(
            "SELECT pod_path, locator, text FROM global_fts_docs WHERE global_fts_docs MATCH ? LIMIT ?",
            (query, max_results)
        ).fetchall()
        con.close()
        
        results = []
        for pod_path, locator, text in rows:
            excerpt = text[:300].replace('\n', ' ')
            results.append({
                "pod": os.path.basename(pod_path)[:40],
                "locator": locator,
                "excerpt": excerpt
            })
        return results
    except Exception as e:
        return [{"error": str(e)}]

def synthesize_answer(question, retrieved_passages):
    """Simple deterministic synthesis (placeholder for LLM integration later).
    
    For prototype: concatenate excerpts with attribution. Production would use
    local model or cached precompiled packets for zero-recompute response.
    """
    if not retrieved_passages or "error" in (retrieved_passages[0] if retrieved_passages else {}):
        return f"No matching passages found for: {question}"
    
    parts = [f"Regarding '{question}':"]
    for p in retrieved_passages[:3]:
        parts.append(f"  [{p['pod']}|{p['locator']}] {p['excerpt'][:200]}...")
    parts.append(f"Total passages consulted: {len(retrieved_passages)}")
    
    return "\n".join(parts)

def seal_and_append(question, answer, retrievals):
    """Create sealed record and append to immutable chain."""
    prev_hash = get_last_hash()
    now = datetime.now(timezone.utc).isoformat()
    
    record = {
        "schema": "sealed_query_record_v0",
        "seq": None,  # Will compute below
        "timestamp_utc": now,
        "question": question,
        "answer_synthesis": answer,
        "retrieval_evidence": retrievals[:5],  # Keep top 5 citations
        "prev_hash": prev_hash,
        "node_id": "optiplex3060-primary",  # Identifies contributing instance
        "record_sha256": ""  # Placeholder, computed below
    }
    
    # Compute sequence number based on existing records
    seq = 0
    if os.path.exists(CHAIN_FILE):
        seq = sum(1 for l in open(CHAIN_FILE) if l.strip())
    record["seq"] = seq
    
    # Canonical serialization then hash
    blob = canonical(record)
    record["record_sha256"] = sha_text(blob)
    
    # Append atomically
    with open(CHAIN_FILE, "a") as cf:
        cf.write(canonical(record) + "\n")
    
    return record

def verify_chain_integrity():
    """Walk entire chain backward verifying parent-child linkage."""
    if not os.path.exists(CHAIN_FILE):
        return {"valid": False, "reason": "Chain file does not exist"}
    
    lines = [l for l in open(CHAIN_FILE) if l.strip()]
    if not lines:
        return {"valid": True, "records": 0, "message": "Empty chain is trivially valid"}
    
    errors = []
    prev_expected = "GENESIS"
    
    for idx, line in enumerate(lines, 1):
        try:
            rec = json.loads(line)
        except json.JSONDecodeError as e:
            errors.append(f"Row {idx}: Invalid JSON: {e}")
            continue
        
        # Check prev_hash matches expected
        actual_prev = rec.get("prev_hash")
        if actual_prev != prev_expected:
            errors.append(f"Row {idx}: prev_hash mismatch (expected {prev_expected[:16]}..., got {str(actual_prev)[:16]}...)")
        
        # Recompute record hash (exclude self-referential field)
        rec_copy = dict(rec)
        stored_hash = rec_copy.pop("record_sha256", None)
        recomputed = sha_text(canonical(rec_copy))
        if stored_hash and stored_hash != recomputed:
            errors.append(f"Row {idx}: record_sha256 mismatch (stored vs recomputed differ)")
        
        prev_expected = rec.get("record_sha256", "?")
    
    if errors:
        return {"valid": False, "errors": errors[:10], "total_errors": len(errors)}
    else:
        return {"valid": True, "records": len(lines), "final_head": prev_expected}

def show_chain_stats():
    """Display convergence metrics and chain topology."""
    if not os.path.exists(CHAIN_FILE):
        return {"status": "No chain yet created"}
    
    records = [json.loads(l) for l in open(CHAIN_FILE) if l.strip()]
    unique_questions = set(r.get("question", "") for r in records)
    unique_nodes = set(r.get("node_id", "") for r in records)
    
    # Detect disagreements (same question, different answers)
    q_to_answers = {}
    for r in records:
        q = r.get("question", "")
        a = r.get("answer_synthesis", "")
        if q not in q_to_answers:
            q_to_answers[q] = []
        q_to_answers[q].append(a)
    
    disputed = sum(1 for qa in q_to_answers.values() if len(set(qa)) > 1)
    
    return {
        "total_records": len(records),
        "unique_questions": len(unique_questions),
        "contributing_nodes": list(unique_nodes),
        "disputed_questions": disputed,
        "convergence_ratio": (len(unique_questions) - disputed) / max(len(unique_questions), 1),
        "genesis_hash": "GENESIS" if records else None,
        "current_head": records[-1].get("record_sha256", "?") if records else None
    }

def main():
    parser = argparse.ArgumentParser(description="Sealed Query Chain Prototype")
    subparsers = parser.add_subparsers(dest="command")
    
    ask_parser = subparsers.add_parser("ask", help="Ask a question and seal result")
    ask_parser.add_argument("question", nargs="+", help="Question text")
    
    subparsers.add_parser("show", help="Display current chain contents")
    subparsers.add_parser("verify", help="Verify chain integrity")
    subparsers.add_parser("stats", help="Show convergence statistics")
    
    args = parser.parse_args()
    
    if args.command == "ask":
        question = " ".join(args.question)
        print(f"Querying hub for: {question}")
        
        # Retrieve relevant passages
        retrievals = retrieve_from_hub(question)
        print(f"Retrieved {len(retrievals)} passages from federated FTS5 hub")
        
        # Synthesize answer deterministically
        answer = synthesize_answer(question, retrievals)
        
        # Seal and append
        record = seal_and_append(question, answer, retrievals)
        
        print(f"\nSEALED RECORD #{record['seq']}:")
        print(f"  Question: {question}")
        print(f"  Answer preview: {answer[:150]}...")
        print(f"  Prev hash: {record['prev_hash'][:24]}...")
        print(f"  Record SHA256: {record['record_sha256']}")
        print(f"  Node ID: {record['node_id']}")
        print(f"\nChain appended successfully. Use 'verify' to validate integrity.")
        
    elif args.command == "show":
        if not os.path.exists(CHAIN_FILE):
            print("Chain empty. Ask a question first.")
            return
        records = [json.loads(l) for l in open(CHAIN_FILE) if l.strip()]
        print(f"=== SEALED QUERY CHAIN ({len(records)} records) ===\n")
        for r in records:
            print(f"[{r['seq']}] Q: {r['question'][:60]}...")
            print(f"     Hash: {r['record_sha256'][:24]}... | Prev: {r['prev_hash'][:16]}...")
            print()
            
    elif args.command == "verify":
        result = verify_chain_integrity()
        if result["valid"]:
            print(f"&#x2705; CHAIN VALID: {result.get('records', 0)} records verified")
            print(f"   Current head: {result.get('final_head', '?')}")
        else:
            print(f"&#x274c; CHAIN INVALID: {result.get('total_errors', '?')} errors found")
            for err in result.get("errors", []):
                print(f"   - {err}")
                
    elif args.command == "stats":
        stats = show_chain_stats()
        print("=== CONVERGENCE STATISTICS ===")
        for k, v in stats.items():
            print(f"  {k}: {v}")
            
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
