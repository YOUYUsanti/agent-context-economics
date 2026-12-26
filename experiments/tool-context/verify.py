"""Read only aggregate measurements. Replay the public maps locally, with no model calls."""
import csv,json,math,sys
from pathlib import Path
from board import Board
from profiles import initial_tools

HERE=Path(__file__).resolve().parent
if not __debug__:raise SystemExit("Run without -O so the assertions execute.")

def check(rows):
    keys={(r['task'],r['arm']):r for r in rows}
    assert len(rows)==len(keys)==40
    for r in rows:
        assert int(r['input'])+int(r['output'])==int(r['total'])
        assert int(r['thinking'])+int(r['visible'])==int(r['output'])
        assert int(r['cache'])==0 and int(r['declared'])=={'lean':3,'full':18}[r['arm']]
        assert 0<=float(r['score'])<=float(r['possible'])
        z=keys[r['task'],'lean' if r['arm']=='full' else 'full']
        assert (z['group'],z['possible'])==(r['group'],r['possible'])
    return keys

def show(label,rows):
    a,b=[[r for r in rows if r['arm']==name] for name in ('full','lean')]
    assert [r['task'] for r in a]==[r['task'] for r in b]
    print('\n',label,len(a),'pairs')
    for k in ('input','thinking','visible','total','seconds'):
        x,y=[math.fsum(float(r[k]) for r in z) for z in (a,b)]
        print(f'{k:12} {x:11.2f} -> {y:11.2f}   {(1-y/x)*100:7.2f}% saved',sum(float(v[k])<float(u[k]) for u,v in zip(a,b)),'lower')
    if len({r['group'] for r in rows})==1:
        print('scores',*(round(math.fsum(float(r['score']) for r in z),5) for z in (a,b)))

def demo():
    g=[dict(type='namespace',name='books',description='Read-only public books',tools=[dict(name=k,type='function',description=k,inputSchema={'type':'object'}) for k in ['lookup','recent']])]
    result=initial_tools(g,eager={('books','lookup')})
    assert [t['deferLoading'] for t in result[0]['tools']]==[False,True]
    for tool in result[0]['tools']:del tool['deferLoading']
    assert result==g and result is not g
    try:initial_tools(g,eager={('books','unknown')})
    except ValueError:pass
    else:raise AssertionError('Unknown eager function')
    with (HERE/'pairs.csv').open(encoding='utf8',newline='') as f:rows=list(csv.DictReader(f))
    table=check(rows)
    main=[r for r in rows if r['group']!='calibration']
    assert len(main)==36
    for g,count in [('short',8),('proof',6),('planning',4),('calibration',2)]:
        part=[r for r in rows if r['group']==g]
        assert len(part)==2*count
        show(g,part)
    show('pooled, excluding calibration',main)
    show('excluding both pairs flagged on disk', [r for r in main if r['config_files_changed']=='0'])
    puzzles=json.loads((HERE/'puzzles.json').read_bytes())['maps']
    assert set(puzzles)=={r['task'] for r in rows if r['group'] in ('planning','calibration')}
    for key,q in puzzles.items():
        m=Board(q['grid'])
        opt=m.certify()
        assert opt[:2]==(q['p'],q['s']) and m.play(q['reference'],opt)['score']==100
        for name in ('full','lean'):
            r=table[key,name];res=m.play(q[name],opt)
            assert res['won'] and not res['illegal'] and not res['extra']
            assert (res['pushes'],res['steps'])==(int(r['pushes']),int(r['steps']))
            assert math.isclose(res['score'],float(r['score']),abs_tol=1e-8)
        print(key,'optimum',opt[:2],'full/lean steps',len(q['full']),len(q['lean']),flush=True)
    x=json.loads((HERE/'codex-offline.json').read_bytes())
    assert x['all']==x['again']
    assert [x[g]['descriptions'] for g in ('all','mixed','group')]==[24,4,0]
    assert all(x[g]['titles']==4 for g in ('all','mixed','group'))
    print('Codex profile, estimated incremental first-request tokens')
    print({g:x[g]['total']-x['empty']['total'] for g in ('all','mixed','group')})
    print('OK. Arithmetic and puzzle replay only. No model runs or proof grading.')
if __name__=='__main__':demo()
