"""Portable packages for trusted local finite verification. No automatic execution on inspection."""
import argparse, hashlib, json, re, sys, tempfile, zipfile
from pathlib import Path
from workspace import Workspace, read, write

ROOT=Path(__file__).resolve().parent
MAX=32*1024*1024

def sha(b): return hashlib.sha256(b).hexdigest()
def valid(n):
    return bool(re.fullmatch(r'(?:modules/[A-Za-z0-9_-]+\.json|history/[A-Za-z0-9_-]+/[0-9a-f]{64}\.json|plugins/[A-Za-z0-9_-]+\.py|verification\.json)',n))
def pack(workspace,target,plugins=()):
    w=Workspace(workspace); entries={}
    if not w.files(): raise ValueError('empty workspace')
    for p in w.files()+sorted((w.root/'history').glob('*/*.json')):
        entries[p.relative_to(w.root).as_posix()]=p.read_bytes()
    for p in map(Path,plugins):
        n='plugins/'+p.name
        if n in entries: raise ValueError('duplicate plugin filename')
        entries[n]=p.read_bytes()
    if (w.root/'verification.json').is_file(): entries['verification.json']=(w.root/'verification.json').read_bytes()
    if not all(map(valid,entries)): raise ValueError('invalid entry name')
    if sum(map(len,entries.values()))>MAX: raise ValueError('package too large')
    manifest={'format':'softlean-package/1','kernel_sha256':sha((ROOT/'softlean.py').read_bytes()),'files':{n:sha(b) for n,b in sorted(entries.items())}}
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(entries.items()): z.writestr(n,b)
        z.writestr('manifest.json',json.dumps(manifest,indent=2))
    return manifest

def load(path):
    with zipfile.ZipFile(path) as z:
        infos=z.infolist(); names=[i.filename for i in infos]
        if len(names)!=len(set(names)) or len(names)>10000 or sum(i.file_size for i in infos)>MAX: raise ValueError('duplicate or oversized archive')
        if 'manifest.json' not in names or not all(n=='manifest.json' or valid(n) for n in names): raise ValueError('invalid archive member')
        m=json.loads(z.read('manifest.json'))
        if m.get('format')!='softlean-package/1' or set(m['files'])!=set(names)-{'manifest.json'}: raise ValueError('manifest mismatch')
        entries={n:z.read(n) for n in m['files']}
        if any(sha(b)!=m['files'][n] for n,b in entries.items()): raise ValueError('hash mismatch')
        if not any(n.startswith('modules/') for n in entries): raise ValueError('empty package')
    return m,entries

def restore(path,dest):
    m,entries=load(path); dest=Path(dest)
    if dest.exists(): raise ValueError('destination must not exist')
    dest.mkdir(parents=True)
    for n,b in entries.items():
        p=dest/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(b)
    return m

def verify(path,trust=False):
    m,entries=load(path)
    if m['kernel_sha256']!=sha((ROOT/'softlean.py').read_bytes()): raise ValueError('kernel version mismatch')
    if any(n.startswith('plugins/') for n in entries) and not trust: raise ValueError('plugins execute Python: inspect source first, then pass --trust-plugins')
    with tempfile.TemporaryDirectory() as td:
        dest=Path(td)/'restored'; restore(path,dest)
        r=Workspace(dest).verify(sorted((dest/'plugins').glob('*.py')))
        old=json.loads(entries['verification.json']) if 'verification.json' in entries else None
        keys=('status','cases','witness')
        compact=lambda x:{n:{k:v.get(k) for k in keys} for n,v in x.items()}
        errors={n:v['error'] for n,v in r.items() if v['status'] in ('ERROR','UNDEFINED','LIMIT')}
        return {'fresh':True,'matches_snapshot':None if old is None else compact(old)==compact(r),'claims':compact(r),'errors':errors,'verification_complete':not errors}

def main():
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('pack'); a.add_argument('workspace'); a.add_argument('target'); a.add_argument('--plugin',action='append',default=[])
    a=s.add_parser('inspect'); a.add_argument('package')
    a=s.add_parser('restore'); a.add_argument('package'); a.add_argument('destination')
    a=s.add_parser('verify'); a.add_argument('package'); a.add_argument('--trust-plugins',action='store_true')
    a=p.parse_args()
    try:
        if a.cmd=='pack': r=pack(a.workspace,a.target,a.plugin)
        elif a.cmd=='inspect': r=load(a.package)[0]
        elif a.cmd=='restore': r=restore(a.package,a.destination)
        else: r=verify(a.package,a.trust_plugins)
        print(json.dumps(r,indent=2,ensure_ascii=False))
        if r.get('verification_complete') is False: return 1
        if r.get('matches_snapshot') is False: return 2
        return 0
    except Exception as e: print(f'ERROR: {e}',file=sys.stderr); return 1
if __name__=='__main__': sys.exit(main())
