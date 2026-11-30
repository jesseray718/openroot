#!/usr/bin/env python3
import hashlib, json, os, platform, sys, threading, time, urllib.request
from pathlib import Path

OLL = 'http://127.0.0.1:11434'
FIM = 'http://127.0.0.1:8012/infill'
OUT = Path.home() / 'openroot' / 'corpus' / 'bench'
CHAIN = OUT / 'llm_bench_chain.jsonl'
ZERO = '0' * 64

def post(url, body, timeout=1200):
    req = urllib.request.Request(url, json.dumps(body).encode(), {'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(req, timeout=timeout))

def sha(b): return hashlib.sha256(b).hexdigest()
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':')).encode()

def meminfo():
    d = {}
    for ln in open('/proc/meminfo'):
        k, v = ln.split(':'); d[k] = int(v.split()[0])
    return {'mem_available_mib': d['MemAvailable'] // 1024, 'mem_total_mib': d['MemTotal'] // 1024}

def cpu_model():
    for ln in open('/proc/cpuinfo'):
        if ln.startswith('model name'): return ln.split(':', 1)[1].strip()
    return 'unknown'

def ollama(model, nt, n, prompt):
    return post(OLL + '/api/generate', {'model': model, 'prompt': prompt, 'stream': False,
        'options': {'num_thread': nt, 'num_predict': n, 'num_ctx': 4096, 'temperature': 0}})

def rates(r):
    pc = r.get('prompt_eval_count', 0); gc = r.get('eval_count', 0)
    return {'prefill_tokens': pc, 'prefill_tok_s': round(pc / max(r.get('prompt_eval_duration', 0) / 1e9, 1e-9), 1),
            'gen_tokens': gc, 'gen_tok_s': round(gc / max(r.get('eval_duration', 0) / 1e9, 1e-9), 1),
            'load_s': round(r.get('load_duration', 0) / 1e9, 2), 'output_sha256': sha(r.get('response', '').encode())}

def fn(i): return 'def f%d(x):\n    return x + %d\n\n' % (i, i)
def block(k): return ''.join(fn(k * 100 + i) for i in range(20))
def loc(a): return ''.join(fn(a + i) for i in range(10))

def fim_call(ex, p, s, n=64):
    t = time.time()
    r = post(FIM, {'input_extra': ex, 'input_prefix': p, 'input_suffix': s, 'n_predict': n, 'cache_prompt': True, 'temperature': 0}, 900)
    tm = r['timings']
    return {'wall_s': round(time.time() - t, 1), 'processed': tm.get('prompt_n'), 'gen_tok_s': round(tm.get('predicted_per_second') or 0, 1)}

def single(model):
    out = {}
    code = 'def f(x):\n    return x + 1\n\n' * 120
    for nt in (3, 6):
        print('single-model test, threads=%d ...' % nt, flush=True)
        ollama(model, nt, 1, 'hi')
        r = ollama(model, nt, 100, '# run %s\n' % time.time() + code + '\nSummarize the code above in one sentence.')
        out['threads_%d' % nt] = rates(r)
        out['threads_%d' % nt]['mem_loaded'] = meminfo()
        print('  ', out['threads_%d' % nt], flush=True)
    return out

def partition(model):
    try:
        urllib.request.urlopen('http://127.0.0.1:8012/health', timeout=5).read()
    except Exception as e:
        return {'skipped': 'FIM server not reachable: %s' % e}
    print('partition test: FIM slide alone, then with 7B generating on 3 threads ...', flush=True)
    w = [{'filename': 'agent%d.py' % k, 'text': block(k)} for k in range(6)]
    fim_call(w, loc(900), loc(950))
    w = w[1:] + [{'filename': 'agent6.py', 'text': block(6)}]
    alone = fim_call(w, loc(900), loc(950))
    ollama(model, 3, 1, 'hi')
    box = {}
    def hog():
        t = time.time(); r = ollama(model, 3, 150, 'Write a long essay about rivers.')
        box.update(rates(r)); box['wall_s'] = round(time.time() - t, 1)
    th = threading.Thread(target=hog); th.start(); time.sleep(3)
    mem = meminfo()
    w = w[1:] + [{'filename': 'agent7.py', 'text': block(7)}]
    busy = fim_call(w, loc(900), loc(950))
    th.join()
    return {'fim_alone': alone, 'fim_with_model_busy': busy, 'model_under_contention': box, 'mem_while_loaded': mem}

def entry_hash(prev, receipt): return sha(canon({'prev_hash': prev, 'receipt': receipt}))

def verify(rows):
    prev = ZERO
    for i, row in enumerate(rows):
        if row['prev_hash'] != prev: return False, 'link %d: prev_hash mismatch' % i
        if entry_hash(row['prev_hash'], row['receipt']) != row['entry_hash']: return False, 'entry %d: hash mismatch' % i
        prev = row['entry_hash']
    return True, 'ok (%d entries)' % len(rows)

def merkle(hexes):
    lvl = [bytes.fromhex(h) for h in hexes]
    while len(lvl) > 1:
        if len(lvl) % 2: lvl.append(lvl[-1])
        lvl = [hashlib.sha256(lvl[i] + lvl[i + 1]).digest() for i in range(0, len(lvl), 2)]
    return lvl[0].hex()

def main():
    model = sys.argv[1] if len(sys.argv) > 1 else 'qwen2.5-coder:7b'
    OUT.mkdir(parents=True, exist_ok=True)
    digest = None
    try:
        for m in json.load(urllib.request.urlopen(OLL + '/api/tags', timeout=30))['models']:
            if m['name'] == model: digest = m.get('digest')
    except Exception: pass
    receipt = {'schema': 'openroot.llm_bench.v1', 'ts_utc': time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()),
               'host': platform.node(), 'cpu': cpu_model(), 'cores': os.cpu_count(), 'model': model, 'model_digest': digest,
               'mem_before': meminfo(), 'single_model': single(model), 'partition': partition(model),
               'epistemic_basis': {'timings': 'measured', 'output_text': 'content_unverified'}}
    prev = ZERO
    if CHAIN.exists() and CHAIN.read_text().strip():
        prev = json.loads(CHAIN.read_text().strip().splitlines()[-1])['entry_hash']
    row = {'prev_hash': prev, 'receipt': receipt, 'entry_hash': entry_hash(prev, receipt)}
    (OUT / ('llm_bench-%s.json' % receipt['ts_utc'])).write_text(json.dumps(row, indent=2))
    with open(CHAIN, 'a') as f:
        f.write(json.dumps(row, sort_keys=True) + '\n'); f.flush(); os.fsync(f.fileno())
    rows = [json.loads(l) for l in CHAIN.read_text().strip().splitlines()]
    ok, why = verify(rows)
    t1 = json.loads(json.dumps(rows)); t1[-1]['receipt']['single_model']['threads_3']['gen_tok_s'] = 999.9
    r1 = verify(t1)
    r2 = verify(rows[1:]) if len(rows) > 1 else (False, 'skipped (needs 2+ entries)')
    print('\nSEALED entry_hash=%s' % row['entry_hash'][:16])
    print('chain control (must pass)      :', ok, why)
    print('tamper: edited measurement     :', r1, '<- expect hash mismatch')
    print('tamper: first entry removed    :', r2, '<- expect prev_hash mismatch')
    print('chain merkle root              :', merkle([r['entry_hash'] for r in rows]))
    print('receipt file saved in          :', OUT)
    return 0 if ok and not r1[0] and 'hash mismatch' in r1[1] else 1

if __name__ == '__main__':
    raise SystemExit(main())
