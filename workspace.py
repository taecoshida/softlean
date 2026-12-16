"""Local trusted workspace interface; Python 3 standard library."""
import argparse, json, shutil, hashlib, sys, zipfile
from pathlib import Path
from softlean import Engine

def read(p): return json.loads(p.read_text(encoding='utf-8'))
def write(p,x):
 p.parent.mkdir(parents=True,exist_ok=True)
 tmp=p.with_suffix(p.suffix+'.tmp'); tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(p)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def safe_name(n):
 if not n or not all(c.isalnum() or c in '_-' for c in n): raise ValueError('invalid module name')
 return n
class Workspace:
 def __init__(self,root): self.root=Path(root)
 def files(self): return sorted((self.root/'modules').glob('*.json'))
 def engine(self,plugins=()): return Engine([read(p) for p in self.files()],plugins)
 def register(self,name,source,replace=False):
  p=self.root/'modules'/(safe_name(name)+'.json'); obj=read(Path(source))
  if not isinstance(obj,dict) or not set(obj)<= {'definitions','claims'}: raise ValueError('invalid module')
  if p.exists() and not replace: raise ValueError('module exists; use revise')
  if replace and not p.exists(): raise ValueError('module not found')
  Engine([read(q) for q in self.files() if q!=p]+[obj])
  if p.exists():
   hist=self.root/'history'/name/(sha(p)+'.json'); hist.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(p,hist)
  write(p,obj)
 def verify(self,plugins=(),reuse=False):
  if not self.files(): raise ValueError('empty workspace')
  e=self.engine(plugins); p=self.root/'verification.json'; cache=read(p) if reuse and p.exists() else None
  for n in e.claims: e.verify(n,cache)
  write(p,e.results); return e.results
 def export(self,target):
  paths=self.files()+sorted((self.root/'history').glob('*/*.json'))
  if (self.root/'verification.json').exists(): paths.append(self.root/'verification.json')
  manifest={str(p.relative_to(self.root)):sha(p) for p in paths}
  with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
   for p in paths:z.write(p,str(p.relative_to(self.root)))
   z.writestr('manifest.json',json.dumps({'format':1,'files':manifest},indent=2))
  return manifest

def main():
 p=argparse.ArgumentParser();p.add_argument('--workspace',required=True); s=p.add_subparsers(dest='cmd',required=True)
 for cmd in ('import','revise'):
  a=s.add_parser(cmd);a.add_argument('name');a.add_argument('source')
 a=s.add_parser('verify');a.add_argument('--plugin',action='append',default=[]);a.add_argument('--reuse',action='store_true')
 a=s.add_parser('inspect');a.add_argument('claim')
 a=s.add_parser('export');a.add_argument('target')
 s.add_parser('list');a=p.parse_args();w=Workspace(a.workspace)
 if a.cmd in ('import','revise'):w.register(a.name,a.source,a.cmd=='revise');result={'status':'REGISTERED','module':a.name}
 elif a.cmd=='verify':
  r=w.verify(a.plugin,a.reuse);result={n:{k:v.get(k) for k in ('status','cases','cached','witness','error','blocked_by')} for n,v in r.items()}
 elif a.cmd=='inspect':
  # Stored results are historical snapshots, not fresh verification.
  result={'historical':True,'result':read(w.root/'verification.json')[a.claim]}
 elif a.cmd=='export':result=w.export(a.target)
 else:result=[x.stem for x in w.files()]
 print(json.dumps(result,ensure_ascii=False,indent=2))
 return 1 if a.cmd=='verify' and any(v['status'] in ('ERROR','UNDEFINED','LIMIT') for v in r.values()) else 0
if __name__=='__main__':sys.exit(main())
