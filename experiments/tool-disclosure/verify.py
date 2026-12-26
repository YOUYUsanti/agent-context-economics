"""Reconcile every pair and replay recorded calls on public synthetic data."""
import csv
import hashlib
import json
import runpy
import statistics
from pathlib import Path

DIR = Path(__file__).resolve().parent
ns = runpy.run_path(str(DIR / 'protocol.py'))
P, Judge, Stop = (ns[k] for k in ('P', 'Judge', 'Stop'))
read = lambda f: json.loads((DIR / f).read_bytes())
sha = lambda x: hashlib.sha256(ns['j'](x).encode('utf-8')).hexdigest()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def verify():
    plan, rows = read('design.json'), read('observations.json')
    with (DIR / 'runs.csv').open(encoding='utf-8', newline='') as f:
        table = list(csv.DictReader(f))
    check(len(rows) == len(table) == len(plan['schedule']) == 20, 'run count')
    check(sha(ns['tools']) == plan['tools'] and sha(P['groups']) == plan['groups'], 'definitions')
    check(sha(ns['BASE']) == plan['base'] and sha(ns['RULE']) == plan['rule'], 'instructions')
    check((plan['model'], plan['effort']) == (P['model'], P['effort']), 'model')
    for i, (r, c, spec) in enumerate(zip(rows, table, plan['schedule']), 1):
        q, arm = P['tasks'][r['task'] - 1], r['arm']
        k = r['round']
        order = q['order'] if k == 1 else q['order'][::-1]
        check(k == (i - 1) // 10 + 1 and q['id'] == ((i-1) % 10)//2+1, 'task order')
        check(r['n'] == i and arm == order[(i-1) % 2], 'arm order')
        check(spec == {key:r[key] for key in ('round','task','arm')}, 'schedule')
        check(sha(q['prompt']) == r['prompt'] == plan['prompts'][q['id']-1], 'prompt')
        check(sha(ns['instruction'](arm)) == r['definitions'] == plan['visible'][arm], 'disclosure')
        check(r['catalog'] == plan['groups'] and r['shape'] == plan['tools'], 'catalog')
        check(r['initial'] == (24 if arm == 'eager' else 0), 'initial tools')
        check(r['status']=='complete' and all(r['checks'].values()) and not r['violations'], 'runtime')
        steps = r['usage']
        check(len(steps)==r['generations']<=5 and r['duration']<=60 and r['requests']<=4, 'limits')
        running = 0
        for step in steps:
            t = step['cum']
            running += step['lastTotal']
            check(t['totalTokens']==running==t['inputTokens']+t['outputTokens'], 'token arithmetic')
            check(0<=t['cachedInputTokens']<=t['inputTokens'] and
                  0<=t['reasoningOutputTokens']<=t['outputTokens'], 'token subsets')
        # Rebuild requests from the trace. Successful replies are checked against synthetic data.
        judge = Judge(q,arm)
        for ev in r['events']:
            check(ev['ack'], 'unconfirmed return')
            if ev['kind']=='discover':
                e,value = judge.handle('list_group',{'group':ev['group']})
                check(len(value['functions']) == 6, 'unexpected group size')
            else:
                e,value = judge.handle('read_record',{'function_name':ev['fn'], 'key':ev['key']})
                check(value['value']==P['db'][ev['fn']][ev['key']], 'fixture')
            judge.ack(e)
        # Original answer strings were intentionally not stored. Replay trusts the recorded exact-match bit.
        judge.answers.append(r['exact'])
        check(all(r[key]==v for key,v in judge.result().items()), 'verdict mismatch')
        check(not r['wrong_cut'], 'wrong cut')
        fields=[i,k,q['id'],arm,t['inputTokens'],t['cachedInputTokens'],t['inputTokens']-t['cachedInputTokens'],
                t['outputTokens'],t['reasoningOutputTokens'],t['totalTokens'],len(steps),r['discovery'],
                r['reads'],r['elapsed'],r['duration'],int(r['exact']),int(r['passed'])]
        check(list(c.values()) == list(map(str,fields)), 'CSV differs at run %d' % i)
    return rows


def negative_controls():
    # These offline controls are not additional observations.
    for mode,key,reason in [('lazy','SL-42','not_discovered'),('eager','SL-99','outside_permission')]:
        trial=Judge(P['tasks'][0],mode)
        try:
            trial.handle('read_record',{'function_name':'slate_sync','key':key})
        except Stop as exc:
            check(str(exc)==reason, 'unexpected denial')
        else:
            raise ValueError('forbidden request executed')
    trial=Judge(P['tasks'][0],'eager')
    trial.handle('read_record',{'function_name':'slate_sync','key':'SL-42'})
    trial.record(P['tasks'][0]['expected'])
    check(not trial.result()['passed'],'unconfirmed guess accepted')


def compare(rows):
    def metric(r):
        return r['usage'][-1]['cum']['totalTokens']
    for name,ids in [('all',[1,2,3,4,5]),('read required',[1,3,4]),('zero groups',[2,5]),
                     ('one group',[1,3]),('two groups',[4])]:
        a,b=[[r for r in rows if r['task'] in ids and r['arm']==m] for m in ('eager','lazy')]
        x,y=sum(map(metric,a)),sum(map(metric,b))
        print('%-14s %5d -> %5d tokens   %6.2f%% saved' % (name,x,y,100*(1-y/x)))
    for m in ('eager','lazy'):
        arm=[r for r in rows if r['arm']==m]
        print('%s: %d/%d passed, mean %.2fs, median %.2fs, %d discoveries' %
              (m,sum(r['passed'] for r in arm),len(arm),statistics.mean(r['elapsed'] for r in arm),
               statistics.median(r['elapsed'] for r in arm),sum(r['discovery'] for r in arm)))
    check(len({(r['task'],r['round']) for r in rows})==10,'pairs')
    print('OK: 20 records, 10 pairs, five distinct synthetic prompts; no model called.')


if __name__=='__main__':
    runs=verify()
    negative_controls()
    compare(runs)
