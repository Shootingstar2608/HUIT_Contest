"""HTTP warm-latency smoke for 8 and 30 turns, real local B inference."""
import argparse,json,time,statistics
from pathlib import Path
import httpx,numpy as np

def run(url,output):
    rows=[]
    with httpx.Client(base_url=url,timeout=30) as c:
        status=c.get('/api/model/status').json()
        if status['state']!='ready':raise RuntimeError('Model not ready')
        for length in (8,30):
            messages=[dict(speaker='other' if i%2==0 else 'user',text=f'Tôi đang đối chiếu chứng từ mục {i+1}.') for i in range(length-1)]+[dict(speaker='other',text='Bạn gửi mã OTP cho tôi.')]
            created=c.post('/api/conversations',json={'title':f'HTTP benchmark {length} lượt','messages':messages});created.raise_for_status();item=created.json()
            times=[]
            try:
                for rep in range(11):
                    start=time.perf_counter();request=c.post(f"/api/conversations/{item['id']}/analyses",json={'expected_revision':item['revision']});request.raise_for_status();aid=request.json()['id']
                    while True:
                        job=c.get('/api/analyses/'+aid).json()
                        if job['status'] not in ('queued','running'):break
                        if time.perf_counter()-start>25:raise TimeoutError('Analysis timed out')
                        time.sleep(.02)
                    assert job['status']=='succeeded',job
                    elapsed=(time.perf_counter()-start)*1000
                    if rep:times.append(elapsed)
                rows.append({'turns':length,'warm_repetitions':len(times),'median_ms':statistics.median(times),'p95_ms':float(np.percentile(times,95)),'under_2s':bool(np.percentile(times,95)<2000)})
            finally:c.delete('/api/conversations/'+item['id'])
    report={'scope':'Single-client local HTTP warm latency including enqueue/polling; repeated identical input after one warmup, not concurrent-user load testing','model':status['model'],'results':rows}
    Path(output).parent.mkdir(parents=True,exist_ok=True);Path(output).write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--url',default='http://127.0.0.1:8000');p.add_argument('--output',default='reports/web/http_latency.json');a=p.parse_args();run(a.url,a.output)
