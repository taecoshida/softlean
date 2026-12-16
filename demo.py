from pathlib import Path
import tempfile, json
from workspace import Workspace
from package import pack,verify
root=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as td:
    w=Workspace(Path(td)/'demo')
    for p in sorted((root/'examples').glob('*.json')): w.register(p.stem,p)
    plugins=sorted((root/'plugins').glob('*.py'))
    r=w.verify(plugins)
    pack(w.root,root/'examples.sl.zip',plugins)
    result=verify(root/'examples.sl.zip',True)
    assert result['matches_snapshot']
    print(json.dumps(result,ensure_ascii=False,indent=2))
