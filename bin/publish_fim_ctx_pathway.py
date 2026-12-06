import hashlib, json
from pathlib import Path
D = Path.home() / 'openroot' / 'corpus' / 'bench'
def dump(o): return json.dumps(o, sort_keys=True, separators=(',', ':')) + '\n'
def h(o): return hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
made = []
for f in sorted(D.glob('fim_ctx_receipt-*.json')):
    r = json.loads(f.read_text()); eh = r['entry_hash']
    if h({k: v for k, v in r.items() if k != 'entry_hash'}) != eh:
        print('REFUSED (hash mismatch):', f.name); continue
    path = D / ('pathway_fim_ctx-%s-%s.jsonl' % (f.stem.split('-', 1)[1], eh[:12]))
    if path.exists():
        continue
    ref = {'entry_hash': eh, 'prev_hash': r['prev_hash']}
    lines = [{'event': 'FIM_CTX_SEALED', **ref, 'basis': r['basis'], 'source': r['source'], 'cpu': r['hardware']['cpu'],
              'cores': r['hardware']['cores'], 'fim_model': r['fim_server']['model'], 'fim_args': r['fim_server']['args'], 'units': r['units']}]
    for k, v in r['results'].items():
        lines.append({'event': 'FIM_CTX_RESULT', **ref, 'case': k, 'basis': r['basis'], 'data': v})
    path.write_text(''.join(dump(l) for l in lines)); made.append(path.name)
print('published %d new file(s)' % len(made))
for n in made: print(' ', n)
