"""Regression tests for v1.2a; no third-party code is executed."""
import json, tempfile, subprocess, sys
from pathlib import Path
from softlean import Engine
from workspace import Workspace, write
from package import pack, verify

def op(name,*args):return {'op':name,'args':list(args)}
def claim(expr,forall=(),**kw):return {'forall':list(forall),'assert':expr,**kw}
v={'var':'x'}
claims={
 'good':claim(True),
 'literal_error':claim(op('eq',[v],[0]),[['x',[0]]]),
 'explicit_list':claim(op('eq',op('list',v),[0]),[['x',[0]]]),
 'negative_index':claim(op('eq',op('get',[4,5],v),5),[['x',[-1]]]),
 'positive_oob':claim(op('eq',op('get',[4,5],2),5)),
 'guard':claim(op('implies',op('le',0,v),op('eq',op('get',[4],v),4)),[['x',[-1,0]]]),
 'lazy_and':claim(op('not',op('and',False,op('eq',op('get',[],0),1)))),
 'lazy_or':claim(op('or',True,op('eq',op('get',[],0),1))),
 'lazy_if':claim(op('eq',op('if',False,op('get',[],0),7),7)),
 'unknown_in_dead_branch':claim(op('implies',False,op('typo'))),
 'arity':claim(op('eq',1,1,2)),
 'bool_int':claim(op('not',op('eq',True,1))),
 'bool_nested':claim(op('not',op('eq',[True],[1]))),
 'not_bool':claim(op('not',1)),
 'missing_var':claim(op('eq',v,0)),
 'wrong_field':claim(True,assum=False),
 'nonlist_domain':claim(True,[['x',42]]),
 'blocked':claim(True,depends=['negative_index']),
 'cycle_a':claim(True,depends=['cycle_b']),
 'cycle_b':claim(True,depends=['cycle_a']),
 'missing_dependency':claim(True,depends=['absent']),
 'counterexample':claim(False,[['x',[0,1]]]),
 'vacuous':claim(True,[['x',[]]]),
 'negative_iterate':claim(op('eq',op('iterate',[0],0,-1),0)),
 'later':claim(True),
}
expected={n:'FINITE_PASS' for n in claims}
expected.update(literal_error='ERROR',negative_index='UNDEFINED',positive_oob='UNDEFINED',unknown_in_dead_branch='ERROR',arity='ERROR',not_bool='ERROR',missing_var='ERROR',wrong_field='ERROR',nonlist_domain='ERROR',blocked='BLOCKED',cycle_a='BLOCKED',cycle_b='ERROR',missing_dependency='ERROR',counterexample='COUNTEREXAMPLE',vacuous='VACUOUS',negative_iterate='UNDEFINED')
e=Engine([{'claims':claims}]); [e.verify(n) for n in claims];actual={n:r['status'] for n,r in e.results.items()};assert actual==expected,(actual,expected)
assert e.results['negative_index']['error']['assignment']=={'x':-1}
assert e.results['counterexample']['witness']=={'x':0}
assert e.results['blocked']['blocked_by']==['negative_index']
for n in claims:print('PASS',n,actual[n])
with tempfile.TemporaryDirectory() as td:
 d=Path(td);w=Workspace(d/'w');write(d/'m.json',{'claims':claims});w.register('m',d/'m.json');w.verify();p=d/'test.sl.zip';pack(w.root,p)
 r=verify(p);assert r['matches_snapshot'] and not r['verification_complete'];assert 'negative_index' in r['errors'];print('PASS package replay distinguishes match from complete verification')
 run=subprocess.run([sys.executable,'package.py','verify',str(p)],capture_output=True,text=True);assert run.returncode==1;print('PASS package CLI returns nonzero for evaluation failures')
 try:Workspace(d/'missing').verify()
 except ValueError:print('PASS empty workspace rejected')
 else:raise AssertionError('empty workspace accepted')

# Lower the limit in a test only, without allocating a million assignments.
import softlean
old_limit=softlean.MAX_CASES
try:
 softlean.MAX_CASES=2
 e=Engine([{'claims':{'limit':claim(True,[['x',[0,1,2]]]),'malformed':[], 'after':claim(True)}}])
 for n in e.claims:e.verify(n)
 assert e.results['limit']['status']=='LIMIT' and e.results['limit']['cases']==2
 assert e.results['malformed']['status']=='ERROR' and e.results['after']['status']=='FINITE_PASS'
 print('PASS case limit and malformed claim isolation')
finally:softlean.MAX_CASES=old_limit
