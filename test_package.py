from pathlib import Path
import tempfile, zipfile, json, shutil
from package import pack, load, restore, verify
from workspace import Workspace, write
ROOT=Path(__file__).resolve().parent

def reject(fn, label):
    try: fn()
    except (ValueError, KeyError, zipfile.BadZipFile): print('PASS',label)
    else: raise AssertionError(label)

with tempfile.TemporaryDirectory() as td:
    d=Path(td); w=Workspace(d/'original')
    w.register('metric',ROOT/'examples/metric_example.json')
    plugins=[ROOT/'plugins/metric.py']
    before=w.verify(plugins)
    assert before['metric.triangle']['status']=='FINITE_PASS'
    assert before['metric.always_zero']['status']=='COUNTEREXAMPLE'
    print('PASS initial verification and counterexample')
    revision=json.loads((ROOT/'examples/metric_example.json').read_text(encoding='utf-8'))
    revision['claims']['metric.always_zero']['assert']={'op':'eq','args':[{'var':'x'},{'var':'x'}]}
    write(d/'revision.json',revision); w.register('metric',d/'revision.json',True)
    after=w.verify(plugins)
    assert after['metric.always_zero']['status']=='FINITE_PASS'
    p=d/'portable.sl.zip'; pack(w.root,p,plugins)
    m,entries=load(p)
    assert any(n.startswith('history/') for n in entries)
    print('PASS revision history in package')
    reject(lambda:verify(p), 'explicit plugin trust required')
    assert verify(p,True)['matches_snapshot']
    print('PASS fresh package replay')
    restored=d/'other'; restore(p,restored)
    assert Workspace(restored).verify(list((restored/'plugins').glob('*.py'))) == after
    print('PASS independent directory restore and replay')
    reject(lambda:restore(p,restored),'no destination overwrite')
    bad=d/'bad.zip'
    with zipfile.ZipFile(bad,'w') as z:
        for n,b in entries.items(): z.writestr(n,b+b' ' if n.startswith('modules/') else b)
        z.writestr('manifest.json',json.dumps(m))
    reject(lambda:load(bad),'tampered payload rejected')
    with zipfile.ZipFile(bad,'w') as z:
        z.writestr('../escape.py','raise Exception()'); z.writestr('manifest.json','{}')
    reject(lambda:load(bad),'path traversal rejected')
    with zipfile.ZipFile(bad,'w') as z:
        for n,b in entries.items(): z.writestr(n,b)
        z.writestr('manifest.json',json.dumps(m)); z.writestr('unexpected.txt','x')
    reject(lambda:load(bad),'unexpected archive member rejected')
    # Old snapshots are not accepted as proof; stale results must be detected.
    changed=json.loads(entries['verification.json']); changed['metric.triangle']['cases']=1
    write(w.root/'verification.json',changed); pack(w.root,bad,plugins)
    assert verify(bad,True)['matches_snapshot'] is False
    print('PASS stale result detected by fresh calculation')
    # Pure JSON can be replayed without a plugin trust flag.
    w2=Workspace(d/'pure'); w2.register('backup',ROOT/'examples/backup.json'); w2.verify()
    pack(w2.root,d/'pure.zip'); assert verify(d/'pure.zip')['matches_snapshot']
    print('PASS pure JSON package without plugin permission')
