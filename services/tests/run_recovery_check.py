"""Explicit Fravli-only fault test. Interrupts the media worker; never run alongside another review.

Run from the repo with PYTHONPATH=. .venv/bin/python services/tests/run_recovery_check.py.
Requires the local Compose deployment, Docker CLI, FFmpeg and no active reviews.
"""
import argparse
import json
import subprocess
import tempfile
import time
from pathlib import Path

from tools.evals.client import ReviewClient

ROOT=Path(__file__).resolve().parents[2]
COMPOSE=['docker','compose','-p','fravli']


def command(args, **kwargs):
    return subprocess.run(args,cwd=ROOT,check=True,text=True,capture_output=True,**kwargs).stdout.strip()


def inside(code):
    return command(COMPOSE+['exec','-T','orchestrator','python','-c',code])


def stage(review_id):
    code=f"""import json
from fravli.common import database
with database() as conn:
 row=conn.execute('SELECT id,worker,status,fence,attempts,lease_until FROM workflow.stages WHERE job_id=%s AND kind=%s',({review_id!r},'media')).fetchone()
print(json.dumps(row,default=str))
"""
    return json.loads(inside(code))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url',default='http://localhost:18730')
    args=parser.parse_args()
    count=inside("from fravli.common import database\nwith database() as c:\n print(c.execute(\"SELECT count(*) AS n FROM workflow.jobs WHERE status NOT IN ('completed','partial','failed','cancelled')\").fetchone()['n'])")
    if int(count):
        raise SystemExit('Do not interrupt another review. Wait until this deployment has no active or queued reviews.')
    client=ReviewClient(args.base_url)
    asset=None
    try:
        with tempfile.TemporaryDirectory(prefix='fravli-recovery-') as folder:
            source=Path(folder)/'owned-recovery-fixture.mp4'
            command(['ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc2=size=960x540:rate=24:duration=45',
                     '-c:v','libx264','-preset','ultrafast','-threads','2','-pix_fmt','yuv420p',str(source)])
            asset=client.upload(source)['id']
            review_id=client.start(asset,'fixture')['id']
            deadline=time.monotonic()+25
            old=None
            while time.monotonic()<deadline:
                current=stage(review_id)
                if current and current['status']=='running':
                    old=current
                    break
                time.sleep(.1)
            if old is None:
                raise AssertionError('Did not observe an active media lease before processing finished')
            command(COMPOSE+['kill','-s','SIGKILL','media-worker'])
            command(COMPOSE+['start','media-worker'])
            print(f'Interrupted actual media worker at fence={old["fence"]}; restarted it. Waiting for natural lease expiry.',flush=True)
            deadline=time.monotonic()+180
            latest=old
            last_notice=time.monotonic()
            while time.monotonic()<deadline:
                latest=stage(review_id)
                if latest['fence']>old['fence']:
                    break
                if time.monotonic()-last_notice>20:
                    print('Waiting for persisted lease expiry; no clock or database values modified.',flush=True)
                    last_notice=time.monotonic()
                time.sleep(1)
            assert latest['fence']==old['fence']+1 and latest['attempts']==old['attempts']+1,latest
            code=f"""from fravli.common import rpc,ORCHESTRATOR_URL
import httpx
try:
 rpc('POST',ORCHESTRATOR_URL,'/v1/stages/{old['id']}/heartbeat','orchestrator',json={{'worker':{old['worker']!r},'fence':{old['fence']}}})
except httpx.HTTPStatusError as error:
 print(error.response.status_code)
else:
 print('unexpected acceptance')
"""
            assert inside(code)=='409','Old worker lease was not fenced'
            final,_=client.wait(review_id,timeout=120)
            assert final['status']=='partial',final
            assert final['usage']['provider_calls']==0 and len(final['issues'])==1,final
            code=f"""from fravli.common import database
with database() as conn:
 print(conn.execute(\"SELECT count(*) AS n FROM workflow.stages WHERE job_id=%s AND kind='review' AND status='completed'\",({review_id!r},)).fetchone()['n'])
"""
            assert inside(code)=='1'
            print(json.dumps({'status':'passed','media_fence_before':old['fence'],'media_fence_after':latest['fence'],
                'media_attempts':latest['attempts'],'stale_heartbeat_status':409,'published_issue_count':len(final['issues']),
                'completed_review_stage_count':1,'provider_calls':0}),flush=True)
    finally:
        # Restore only this project's interrupted worker even if an assertion fails.
        command(COMPOSE+['start','media-worker'])
        if asset:
            response=client.http.delete('/api/assets/'+asset,headers=client.headers())
            response.raise_for_status()
        client.close()


if __name__=='__main__':
    main()
