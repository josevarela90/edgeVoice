"""Export tracked source files from local Git snapshots, without changing the worktrees."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('base', nargs='?', type=Path, default=Path.home()/'m5')
parser.add_argument('--out', type=Path, default=Path('private/sources'))
args = parser.parse_args()
found = 0
for name in ('voice_terminal','ws_server','atoms3_network','tts-lab'):
    repo = (args.base/name).resolve()
    if not (repo/'.git').exists():
        print(name, 'sin repositorio Git propio')
        continue

    def git(*cmd):
        return subprocess.check_output(['git','-C',str(repo),*cmd])

    rev = git('rev-parse','HEAD').decode().strip()
    dest = args.out/name/rev
    if dest.exists():
        print(name, 'destino existente, omitido')
        continue
    files = {}
    for entry in git('ls-tree','-rz',rev).split(b'\0'):
        if not entry:
            continue
        meta, raw = entry.split(b'\t',1)
        mode, kind, oid = meta.decode().split()
        path = Path(raw.decode())
        if mode not in ('100644','100755') or path.is_absolute() or '..' in path.parts:
            continue
        if set(path.parts) & {'build','venv','.venv','managed_components','models','captures'}:
            continue
        if any(x in str(path).lower() for x in ('credential','secret','password','wifi_config','private_key')):
            continue
        if path.suffix not in ('.py','.cpp','.c','.h','.hpp','.md','.sh','.cmake','.toml') and path.name not in ('CMakeLists.txt','requirements.txt','idf_component.yml','dependencies.lock'):
            continue
        data = git('cat-file','blob',oid)
        target = dest/path
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as f:
            f.write(data)
        files[str(path)] = hashlib.sha256(data).hexdigest()
    dest.mkdir(parents=True, exist_ok=True)
    manifest = dict(commit=rev, dirty=bool(git('status','--porcelain')), files=files)
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2))
    print(name, rev, len(files), 'archivos, cambios locales excluidos:', manifest['dirty'])
    found += 1
if not found:
    raise SystemExit('Sin nuevas copias')
