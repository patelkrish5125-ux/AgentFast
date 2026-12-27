"""Install the global AgentFast skill."""
import argparse,shutil,subprocess,tempfile,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--workflow',action='store_true',help='Add fallback slash workflow to current project')

p.add_argument('--remove',action='store_true')
p.add_argument('--upgrade',action='store_true',help='Replace an existing AgentFast-managed skill with a backup')
args=p.parse_args()
base=Path(__file__).resolve().parent
dest=Path.home()/'.gemini/config/skills/agentfast'
flow=Path.cwd()/'.agents/workflows/agentfast.md'
if args.workflow:
    if args.remove:
        if flow.exists() and not flow.is_symlink() and flow.read_bytes()==(base/'workflows/agentfast.md').read_bytes(): flow.unlink()
    else:
        flow.parent.mkdir(parents=True,exist_ok=True)
        source=(base/'workflows/agentfast.md').read_bytes()
        if flow.exists():
            if flow.is_symlink() or flow.read_bytes()!=source: raise SystemExit('Custom workflow preserved')
        else:
            with flow.open('xb') as f: f.write(source)
    print(flow)
elif args.remove:
    if not dest.is_symlink() and (dest/'.installed-agentfast').is_file():
        backup=Path(tempfile.mkdtemp(prefix='agentfast-backup-',dir=Path.home()))/'agentfast'
        dest.rename(backup)
        print('Skill moved to',backup)

else:
    if dest.is_symlink(): raise SystemExit('Unexpected skill symlink')
    if dest.exists() and (not args.upgrade or not (dest/'.installed-agentfast').is_file()):
        raise SystemExit('Existing skill preserved. For an AgentFast-managed installation run install.py --upgrade.')
    dest.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix='agentfast-stage-',dir=dest.parent.parent))
    new=stage/'agentfast'
    backup=None
    try:
        shutil.copytree(base/'skill',new,ignore=shutil.ignore_patterns('__pycache__'))
        (new/'.installed-agentfast').write_text('1.0.0\n',encoding='utf-8')
        if dest.exists():
            backup=dest.parent.parent/'agentfast-backups'/f'backup-{time.time_ns()}'
            backup.parent.mkdir(exist_ok=True)
            dest.rename(backup)
        try: new.rename(dest)
        except OSError:
            if backup and not dest.exists(): backup.rename(dest)
            raise
    finally: shutil.rmtree(stage,ignore_errors=True)
    print('Installed AgentFast 1.0.0 at',dest)
    if backup: print('Previous skill backed up to',backup)
