"""Optional local continuous test runner. No shell, no commands from the board."""
import sys,subprocess,time,concurrent.futures
from ax import run
def test(key,report):
    try:
        result=subprocess.run(sys.argv[1:],timeout=120,check=False)
        verdict='exit '+str(result.returncode)
    except (OSError,subprocess.TimeoutExpired) as e: verdict=str(e)
    run('note',report,verdict)
    print(key,report,verdict,flush=True)

if __name__=='__main__':
    if len(sys.argv)<2: sys.exit('Usage: python watch.py executable args...')
    seen=set()
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        while True:
            try:
                for key,row in run('status').items():
                    if row[0] not in ['review','checking']: continue
                    j=run('get',key)
                    report='test-'+key+'-'+str(j['attempt'])
                    if report not in seen:
                        seen.add(report)
                        pool.submit(test,key,report)
            except ValueError: pass
            time.sleep(.4)
