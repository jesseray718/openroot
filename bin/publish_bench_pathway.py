#!/usr/bin/env python3
import json
from pathlib import Path

D = Path.home() / 'openroot' / 'corpus' / 'bench'
SRC = D / 'llm_bench_chain.jsonl'

def dump(o): return json.dumps(o, sort_keys=True, separators=(',', ':')) + '\n'

def main():
    rows = [json.loads(l) for l in SRC.read_text().splitlines() if l.strip()]
    made = []
    for row in rows:
        r = row['receipt']
        path = D / ('pathway_llm_bench-%s-%s.jsonl' % (r['ts_utc'], row['entry_hash'][:12]))
        if path.exists():
            continue
        ref = {'entry_hash': row['entry_hash'], 'prev_hash': row['prev_hash']}
        lines = [
            {'event': 'LLM_BENCH_SEALED', **ref, 'schema': r['schema'], 'model': r['model'],
             'model_digest': r['model_digest'], 'cpu': r['cpu'], 'cores': r['cores'], 'epistemic_basis': r['epistemic_basis']},
            {'event': 'LLM_BENCH_MEM_BEFORE', **ref, **r['mem_before']},
        ]
        for k, v in r['single_model'].items():
            lines.append({'event': 'LLM_BENCH_SINGLE', **ref, 'case': k, 'basis': 'measured',
                          **{kk: vv for kk, vv in v.items() if kk != 'mem_loaded'},
                          'mem_available_mib': v['mem_loaded']['mem_available_mib']})
        for k, v in r['partition'].items():
            lines.append({'event': 'LLM_BENCH_PARTITION', **ref, 'case': k, 'basis': 'measured', 'data': v})
        path.write_text(''.join(dump(l) for l in lines))
        made.append(path.name)
    print('published %d new file(s)' % len(made))
    for n in made:
        print(' ', n)

if __name__ == '__main__':
    main()
