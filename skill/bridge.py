"""Enable a removable, development-only cursor receiver for a Vite project."""
from pathlib import Path
import sys,json,re,hashlib,time

BLOCK=b'<!-- AgentX live pointer bridge -->\n<script type="module" src="/src/agentx-live-pointer.js"></script>\n<!-- End AgentX live pointer bridge -->\n'
def manage(action, workspace=None):
    root=Path(workspace or Path.cwd())
    html=root/'index.html'
    js=root/'src/agentx-live-pointer.js'
    if not html.is_file() or not js.parent.is_dir() or not (root/'package.json').is_file():
        raise ValueError('Expected Vite project root')
    if any(p.is_symlink() for p in (html,js,js.parent)):
        raise ValueError('Unexpected symlink')
    pkg=json.loads((root/'package.json').read_text(encoding='utf-8-sig'))
    if not any('vite' in str(pkg.get(k,{})) for k in ('scripts','dependencies','devDependencies')):
        raise ValueError('Expected Vite project')
    bundle=Path(__file__).resolve().parent
    source=b'// AgentX managed dev-only receiver\nif (import.meta.env.DEV) {\n'+(bundle/'pointer.js').read_bytes()+b'\n}\n'
    legacy=(bundle/'legacy_pointer_sha256.txt').read_text().strip()
    raw=html.read_bytes()
    block=BLOCK.replace(b'\n',b'\r\n') if b'\r\n' in raw else BLOCK
    has_block=block in raw
    existing=js.read_bytes() if js.exists() else b''
    managed=existing==source or (existing and hashlib.sha256(existing).hexdigest()==legacy)
    if action=='check':
        return 'ready' if has_block and existing==source else 'needs-enable'
    if existing and not managed:
        raise ValueError('Existing custom pointer preserved; manual integration needed')
    if action=='remove':
        if has_block: html.write_bytes(raw.replace(block,b'',1))
        if existing and managed: js.unlink()
        return 'removed'
    if action!='enable': raise ValueError('Use enable, check or remove')
    if has_block and existing==source: return 'ready'
    if not has_block and b'agentx-live-pointer.js' in raw:
        raise ValueError('Custom pointer import preserved')
    close=re.search(rb'</body\s*>',raw,re.I)
    if not has_block and close is None: raise ValueError('No closing body tag')
    d=root/'.agentx'
    if d.is_symlink(): raise ValueError('Unsafe state directory')
    d.mkdir(exist_ok=True)
    if not has_block: (d/f'index-before-pointer-{time.time_ns()}.html').write_bytes(raw)
    if existing and existing!=source: (d/f'pointer-before-upgrade-{time.time_ns()}.js').write_bytes(existing)
    if html.read_bytes()!=raw or (js.read_bytes() if js.exists() else b'')!=existing:
        raise ValueError('Files changed during setup; wait for their owner')
    js.write_bytes(source)
    if not has_block: html.write_bytes(raw[:close.start()]+block+raw[close.start():])
    return 'ready'

if __name__=='__main__':
    try: print(manage(sys.argv[1] if len(sys.argv)>1 else 'check'))
    except Exception as e: sys.exit(str(e))
