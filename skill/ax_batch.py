"""Batch AgentX board commands in one shell invocation.
Separate commands with --. Each command commits independently; stops on error.
Example: py -3 ax_batch.py join FE Frontend -- claim shell FE
""" 
import sys
import json
from ax import run

def main(args):
    groups=[[]]
    for value in args:
        if value=='--': groups.append([])
        else: groups[-1].append(value)
    if any(not group for group in groups):
        raise SystemExit('Supply commands separated by --')
    out=[]
    for i,group in enumerate(groups,1):
        try:
            result=run(*group)
            if result!='ok': out.append(result)
        except Exception as exc:
            if out: print(json.dumps(out))
            raise SystemExit(f'Command {i} ({group[0]}) failed: {exc}; prior commands committed')
    print(json.dumps(out[0] if len(out)==1 else out) if out else 'ok')

if __name__=='__main__':
    main(sys.argv[1:])
