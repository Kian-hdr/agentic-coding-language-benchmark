"""Independent exact-p95 and borrowed-string parser regression checks."""
import json,random,subprocess
from pathlib import Path
R=Path(__file__).resolve().parent
rng=random.Random(902617)
requests=[]; expected=[]
for size in [1,2,3,19,20,21,63,99,100,101,255,1000,2000]:
    for kind in range(5):
        values=([rng.randrange(10**12) for _ in range(size)] if kind==0 else
                list(range(size)) if kind==1 else list(range(size))[::-1] if kind==2 else
                [7]*size if kind==3 else [rng.randrange(4) for _ in range(size)])
        events=[dict(ts_ms=1,route=' \v/one\f ',status=503 if i%3==0 else 200,duration_us=v,bytes=i) for i,v in enumerate(values)]
        requests.append(json.dumps(dict(op='access_log',start_ms=1,end_ms=2,events=events)))
        d=sorted(values); errors=(size+2)//3; total_bytes=size*(size-1)//2
        expected.append(dict(routes=[dict(route='/one',count=size,errors=errors,total_bytes=total_bytes,max_us=d[-1],p95_us=d[(size*95+99)//100-1])],total_count=size,total_errors=errors,total_bytes=total_bytes))
requests.extend(['{"o\\u0070":"telemetry","samples":[1e2,-2.000e1,3],"window":2,"threshold":0}', '{"op":"invoice","events":[{"id":"a","customer":"x","amount_cents":4,"status":"paid"},{"id":"\\u0061","customer":"y","amount_cents":2,"status":"paid"}]}', '{"op":"no","extra":[1e99999,{"odd":"\\uD834\\uDD1E"}]}'])
expected.extend([dict(count=2,min=-8,max=40,above=1,weighted_checksum=24),dict(customers=[dict(customer='x',gross_cents=4,refund_cents=0,net_cents=4,count=1)],accepted=1,duplicates=1,ignored=0,rejected=0,gross_cents=4,refund_cents=0,net_cents=4),dict(error='unknown_op')])
(R/'test_selection_input.jsonl').write_text('\r\n'.join(requests))
subprocess.run([str(R/'worker.sh'),str(R/'test_selection_input.jsonl'),str(R/'test_selection_output.jsonl')],cwd='/private/tmp',check=True)
actual=[json.loads(s) for s in (R/'test_selection_output.jsonl').read_text().splitlines()]
assert len(actual)==len(expected)
for i,(a,e) in enumerate(zip(actual,expected)):assert a==e,(i,a,e)
print(f'PASS: {len(actual)} percentile order/duplicate and escaped-key checks')
