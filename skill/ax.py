"""AgentX local task board. Run in the target project root."""
import sqlite3,json,sys,time,os,tempfile,hashlib,re
from pathlib import Path
from contextlib import contextmanager

def require(ok,msg):
    if not ok: raise ValueError(msg)

def root():
    return Path.cwd()/'.agentx'

@contextmanager
def transaction():
    d=root()
    require(not d.is_symlink(),'Unsafe state directory')
    d.mkdir(exist_ok=True)
    for name in ['board.db','live.json']:
        require(not (d/name).is_symlink(),'Unsafe state file')
    db=sqlite3.connect(d/'board.db',timeout=20)
    try:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS board(id INTEGER PRIMARY KEY, data TEXT)')
        row=db.execute('SELECT data FROM board WHERE id=1').fetchone()
        state=json.loads(row[0]) if row else {}
        yield state
        data=json.dumps(state)
        if not row or row[0]!=data or not (d/'live.json').exists():
            db.execute('INSERT OR REPLACE INTO board VALUES(1,?)',(data,))
            db.commit()
            # Serialize snapshot publication with other writers.
            db.execute('BEGIN IMMEDIATE')
            with tempfile.NamedTemporaryFile(mode='w',dir=d,delete=False) as f:
                f.write(db.execute('SELECT data FROM board WHERE id=1').fetchone()[0])
            try:
                for attempt in range(10):
                    try:
                        os.replace(f.name,d/'live.json')
                        break
                    except PermissionError:
                        if attempt==9: raise
                        time.sleep(.03)
            finally:
                Path(f.name).unlink(missing_ok=True)
    finally: db.close()

def stamp(files):
    h=hashlib.sha256()
    for file in files:
        p=Path(file)
        require(not p.is_symlink() and p.resolve().is_relative_to(Path.cwd()),'Outside workspace')
        h.update(file.encode()+b'\0')
        h.update(hashlib.sha256(p.read_bytes()).digest() if p.exists() else b'-')
    return h.hexdigest()

def run(op,*args):
    with transaction() as s:
        now=int(time.time()*1000)
        if op=='start':
            require(not s or s.get('finished'),'Active run exists')
            s.clear()
            s.update(start=now,title=args[0][:140],jobs={},events=[],memory={},workers={},port=8765)
        require(s,'Run start first')
        jobs=s['jobs']
        def event(w,action,detail='',target=''):
            s['seq']=s.get('seq',0)+1
            s['events']=([dict(id=s['seq'],at=now,worker=w,action=action,detail=detail[:200],target=target)]+s['events'])[:80]
        if op=='status': return {k:[j['state'],j.get('owner','')] for k,j in jobs.items()}
        if op=='queue': return [k for k,j in jobs.items() if j['state']=='review']
        if op=='get': return jobs[args[0]]
        if op=='read': return s['memory'].get(args[0])
        require(not s.get('finished'),'Run closed')
        if op=='start': event('Lead','opened',s['title'])
        elif op=='port':
            port=int(args[0]);require(1024<=port<=65535,'Bad port');s['port']=port
        elif op=='join':
            worker,team=args
            require(re.fullmatch('[A-Za-z0-9_-]{1,32}',worker),'Bad worker ID')
            s['workers'][worker]=team[:40];event(worker,'joined',team)
        elif op=='note':
            key,value=args;s['memory'][key]=value[:700]
        elif op=='add':
            key,title,deps,*files=args
            parents=[] if deps=='-' else deps.split(',')
            require(key not in jobs and all(k in jobs for k in parents),'Duplicate ID or missing dependency')
            files=[Path(f.replace('\\','/')).as_posix() for f in files]
            require(all(not Path(f).is_absolute() and '..' not in Path(f).parts and ':' not in f and not f.casefold().startswith(('.git','.agentx')) for f in files),'Use relative file paths')
            jobs[key]=dict(title=title[:180],files=files,deps=parents,state='ready',attempt=0)
            event('Lead','assigned',title)
        elif op=='finish':
            require(len(s['workers'])>=5 and jobs and all(j['state']=='passed' for j in jobs.values()),'Need five workers and all checks passed')
            require(args and args[0].strip(),'Integration evidence required')
            s['finished']=now;event('Lead','integrated',args[0])
        else:
            key,w,*rest=args
            j=jobs[key];require(w in s['workers'],'Join first')
            msg=rest[0] if rest else ''
            target=rest[1] if len(rest)>1 else ''
            require(not target or re.fullmatch('[a-zA-Z0-9_-]{1,80}',target),'Invalid target')
            if op=='claim':
                require(j['state'] in ['ready','fix'] and j.get('owner',w)==w,'Unavailable')
                require(all(jobs[k]['state']=='passed' for k in j['deps']),'Blocked')
                for other in jobs.values():
                    if other is not j and other['state'] in ['working','review','checking','fix']:
                        require(not set(f.casefold() for f in j['files']).intersection(f.casefold() for f in other['files']),'File reserved')
                j.update(owner=w,state='working',attempt=j['attempt']+1)
            elif op in ['edit','submit']:
                require(j['state']=='working' and w==j['owner'],'Wrong owner')
                if op=='edit':
                    msg=Path(msg.replace('\\','/')).as_posix()
                    require(msg in j['files'],'Undeclared file')
                else:
                    require(msg.strip(),'Provide check evidence')
                    j.update(state='review',digest=stamp(j['files']),result=msg[:300])
            elif op=='check':
                require(j['state']=='review' and w!=j['owner'],'Needs independent review')
                j.update(state='checking',reviewer=w)
            elif op in ['pass','reject']:
                require(j['state']=='checking' and j['reviewer']==w and msg.strip(),'Need assigned verifier and evidence')
                if stamp(j['files'])!=j['digest']: op,msg='reject','Files changed during review'
                j.update(state=('passed' if op=='pass' else 'fix' if j['attempt']<3 else 'blocked'),feedback=msg[:300])
            else: raise ValueError('Unknown command')
            event(w,op,key+' '+msg,target if op=='edit' else '')
            if op in ['reject','pass']: return j['state']
        return 'ok'

if __name__=='__main__':
    try: print(json.dumps(run(*sys.argv[1:])))
    except Exception as e: sys.exit(str(e))
