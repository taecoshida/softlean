"""Finite mathematical claim checker. No eval or external dependencies."""
import json, hashlib, itertools, argparse, importlib.util, inspect, sys
from pathlib import Path

def digest(x): return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def powers(xs): return [list(c) for n in range(len(xs)+1) for c in itertools.combinations(xs,n)]
class Undefined(ValueError): pass
class LimitExceeded(ValueError): pass
MAX_CASES=1000000

def boolean(x):
 if type(x) is not bool: raise TypeError('expected Boolean')
 return x

def equal(a,b):
 if isinstance(a,bool) or isinstance(b,bool): return type(a) is type(b) and a==b
 if isinstance(a,list) and isinstance(b,list): return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
 if isinstance(a,dict) and isinstance(b,dict): return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
 return a==b

# Arity validation is structural: even an unreachable branch must be well formed.
ARITY={"powerset":1,"len":1,"eq":2,"le":2,"not":1,"implies":2,"if":3,"subset":2,"union":2,"intersection":2,"get":2,"closure":2,"fiber":2,"iterate":3}
VARIADIC={"and","or","list","product","add","range"}

def checked_get(seq,index):
 if not isinstance(seq,(list,str)): raise TypeError('get requires a list or string')
 if type(index) is not int: raise TypeError('index must be an integer')
 if index<0 or index>=len(seq): raise Undefined('index outside domain: '+str(index))
 return seq[index]

def literal_has_object(x):
 return isinstance(x,dict) or isinstance(x,list) and any(literal_has_object(v) for v in x)

class Engine:
 def __init__(self, modules, plugins=()):
  self.operators={}; self.plugin_hashes={}
  for path in plugins:
   path=Path(path); spec=importlib.util.spec_from_file_location("sl_plugin_"+digest(str(path)),path); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
   for name, fn in mod.OPERATORS.items():
    if not name.startswith("ext.") or name in self.operators or not callable(fn): raise ValueError("invalid plugin operator "+name)
    self.operators[name]=fn; self.plugin_hashes[name]=hashlib.sha256(path.read_bytes()).hexdigest()
  self.defs={}; self.claims={}
  for m in modules:
   for key, dest in [('definitions',self.defs),('claims',self.claims)]:
    for name, obj in m.get(key,{}).items():
     if name in self.defs or name in self.claims: raise ValueError('duplicate '+name)
     dest[name]=obj
  self.results={}; self.active=set()
 def validate_expr(self,e,bound,seen):
  if isinstance(e,list):
   if literal_has_object(e): raise ValueError('object inside literal array; use explicit list operator for expressions')
   return
  if not isinstance(e,dict): return
  if set(e)=={'var'}:
   if e['var'] not in bound: raise ValueError('unbound variable '+str(e['var']))
   return
  if set(e)=={'call','args'}:
   d=self.defs[e['call']]; args=e['args']; params=d['params']
   if not isinstance(args,list) or len(args)!=len(params): raise ValueError('definition arity')
   if len(set(params))!=len(params): raise ValueError('duplicate definition parameter')
   for a in args:self.validate_expr(a,bound,seen)
   if e['call'] not in seen:
    seen.add(e['call']);self.validate_expr(d['body'],set(params),seen)
   return
  if set(e) not in ({'op','args'},{'op'}): raise ValueError('invalid expression keys')
  op=e['op'];args=e.get('args',[])
  if not isinstance(args,list): raise TypeError('args must be an array')
  if op in ARITY:
   if len(args)!=ARITY[op]: raise ValueError(op+' arity')
  elif op=='range':
   if not 1<=len(args)<=3: raise ValueError('range arity')
  elif op not in VARIADIC and op not in self.operators: raise ValueError('unknown operator '+str(op))
  for a in args:self.validate_expr(a,bound,seen)
 def validate_claim(self,c):
  if not isinstance(c,dict) or not {'forall','assert'}<=set(c) or set(c)-{'forall','assert','assume','argument','depends'}: raise ValueError('invalid claim keys')
  if not isinstance(c.get('depends',[]),list) or not all(isinstance(x,str) for x in c.get('depends',[])): raise ValueError('depends must be an array of claim names')
  bound=set();seen=set()
  if not isinstance(c['forall'],list): raise TypeError('forall must be an array')
  for v,domain in c['forall']:
   if not isinstance(v,str) or not v or v in bound: raise ValueError('invalid or duplicate quantified variable')
   self.validate_expr(domain,bound,seen);bound.add(v)
  self.validate_expr(c.get('assume',True),bound,seen); self.validate_expr(c['assert'],bound,seen)
 def expr(self,e,env):
  # Literal arrays have already been checked once by validate_claim.
  if not isinstance(e,dict): return e
  if set(e) not in ({'var'},{'call','args'},{'op','args'},{'op'}): raise ValueError('invalid expression keys')
  if 'var' in e: return env[e['var']]
  if 'call' in e:
   d=self.defs[e['call']]; args=[self.expr(x,env) for x in e['args']]
   if len(args)!=len(d['params']): raise ValueError('arity')
   return self.expr(d['body'],dict(zip(d['params'],args)))
  op=e['op']; args=e.get('args',[])
  if op=='and': return all(boolean(self.expr(x,env)) for x in args)
  if op=='or': return any(boolean(self.expr(x,env)) for x in args)
  if op=='implies':
   if len(args)!=2: raise ValueError('implies arity')
   return not boolean(self.expr(args[0],env)) or boolean(self.expr(args[1],env))
  if op=='if':
   if len(args)!=3: raise ValueError('if arity')
   return self.expr(args[1] if boolean(self.expr(args[0],env)) else args[2],env)
  a=[self.expr(x,env) for x in args]
  if op=='list': return a
  if op=='powerset': return powers(a[0])
  if op=='product': return [list(x) for x in itertools.product(*a)]
  if op=='range': return list(range(*a))
  if op=='len': return len(a[0])
  if op=='eq': return equal(a[0],a[1])
  if op=='le': return a[0]<=a[1]
  if op=='add': return sum(a)
  if op=='not': return not boolean(a[0])
  if op=='subset': return set(a[0])<=set(a[1])
  if op=='union': return sorted(set(a[0])|set(a[1]))
  if op=='intersection': return sorted(set(a[0])&set(a[1]))
  if op=='get': return checked_get(a[0],a[1])
  if op=='closure':
   s=set(a[0]); rules=a[1]
   while True:
    t=s|{r[1] for r in rules if set(r[0])<=s}
    if t==s: return sorted(s)
    s=t
  if op=='fiber': return [i for i,x in enumerate(a[0]) if equal(x,a[1])]
  if op=='iterate':
   x=a[1]
   if type(a[2]) is not int or a[2]<0: raise Undefined('iteration count outside domain')
   for _ in range(a[2]): x=checked_get(a[0],x)
   return x
  if op in self.operators: return self.operators[op](*a)
  raise ValueError('unknown operator '+op)
 def refs(self,obj):
  out=set()
  if isinstance(obj,dict):
   if 'call' in obj: out.add(obj['call'])
   for v in obj.values(): out|=self.refs(v)
  elif isinstance(obj,list):
   for v in obj: out|=self.refs(v)
  return out
 def ops(self,obj):
  out=set()
  if isinstance(obj,dict):
   if "op" in obj: out.add(obj["op"])
   for v in obj.values(): out|=self.ops(v)
  elif isinstance(obj,list):
   for v in obj: out|=self.ops(v)
  return out
 def fingerprint(self,name):
  c=self.claims[name]; found={}; todo=list(self.refs(c))
  while todo:
   n=todo.pop()
   if n not in found: found[n]=self.defs[n]; todo.extend(self.refs(found[n]))
  return digest([hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),c,found,{op:self.plugin_hashes[op] for op in self.ops([c,found]) if op in self.plugin_hashes},[self.fingerprint(x) for x in c.get('depends',[])]])
 def verify(self,name,cache=None):
  if name in self.results:return self.results[name]
  if name in self.active: raise ValueError('dependency cycle: '+name)
  c=self.claims[name]; self.active.add(name); env={}; count=0; fp=None; phase='dependency'
  try:
   phase='validation'
   self.validate_claim(c)
   phase='dependency'
   deps=[self.verify(x,cache) for x in c.get('depends',[])]
   if any(x['status']!='FINITE_PASS' for x in deps): result={'status':'BLOCKED','cases':0,'blocked_by':[d for d,r in zip(c.get('depends',[]),deps) if r['status']!='FINITE_PASS']}
   else: fp=self.fingerprint(name)
   if any(x['status']!='FINITE_PASS' for x in deps): pass
   elif cache and name in cache and cache[name]['fingerprint']==fp and cache[name]['status'] in ('FINITE_PASS','COUNTEREXAMPLE'):
    result=dict(cache[name]); result['cached']=True
   else:
    env={}; count=0; witness=None; phase='domain'
    def walk(i):
     nonlocal count,witness,phase
     if i==len(c['forall']):
      phase='assume'
      assumption=self.expr(c.get('assume',True),env)
      if type(assumption) is not bool: raise ValueError('assume must be Boolean')
      if not assumption: return True
      if count>=MAX_CASES: raise LimitExceeded('case limit')
      count+=1
      phase='assert'
      v=self.expr(c['assert'],env)
      if type(v) is not bool: raise ValueError('assert must be Boolean')
      if not v: witness=dict(env); return False
      return True
     var,domain=c['forall'][i]
     phase='domain'
     values=self.expr(domain,env)
     if not isinstance(values,list): raise TypeError('quantified domain must be a list')
     for val in values:
      env[var]=val
      if not walk(i+1): return False
     env.pop(var,None)
     return True
    passed=walk(0)
    result={'status':('FINITE_PASS' if count else 'VACUOUS') if passed else 'COUNTEREXAMPLE','cases':count,'witness':witness,'cached':False}
   result.update(fingerprint=fp,scope=c['forall'],argument=c.get('argument'),formal_proof='NOT_CHECKED',empirical='NOT_CHECKED')
   self.results[name]=result; return result
  except Exception as exc:
   status='UNDEFINED' if isinstance(exc,Undefined) else 'LIMIT' if isinstance(exc,LimitExceeded) else 'ERROR'
   result={'status':status,'cases':count,'witness':None,'cached':False,'error':{'type':type(exc).__name__,'message':str(exc),'phase':phase,'assignment':dict(env)},'fingerprint':fp,'scope':c.get('forall') if isinstance(c,dict) else None,'argument':c.get('argument') if isinstance(c,dict) else None,'formal_proof':'NOT_CHECKED','empirical':'NOT_CHECKED'}
   self.results[name]=result; return result
  finally:self.active.remove(name)

def main():
 p=argparse.ArgumentParser(); p.add_argument('modules',nargs='+'); p.add_argument('--out',default='verification.json'); p.add_argument('--reuse',action='store_true'); p.add_argument('--plugin',action='append',default=[]); a=p.parse_args()
 engine=Engine([json.loads(Path(x).read_text()) for x in a.modules],a.plugin); path=Path(a.out)
 cache=json.loads(path.read_text()) if a.reuse and path.exists() else None
 for n in engine.claims: engine.verify(n,cache)
 path.write_text(json.dumps(engine.results,ensure_ascii=False,indent=2)); print('\n'.join(f'{n}: {r["status"]} ({r["cases"]}, cached={r.get("cached",False)})' for n,r in engine.results.items()))
 return 1 if any(r['status'] in ('ERROR','UNDEFINED','LIMIT') for r in engine.results.values()) else 0
if __name__=='__main__':sys.exit(main())
