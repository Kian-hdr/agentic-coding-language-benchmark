import json, random, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
rng=random.Random(7291)
def trim(s): return s.strip(' \t\r\n\v\f')
def reference(r):
    op=r.get('op') if isinstance(r,dict) else None
    if op=='telemetry':
        s,w=r['samples'],r['window']
        if w<=0 or w>len(s):return {'error':'invalid_window'}
        a=[]
        for i in range(w,len(s)+1):
            t=sum(s[i-w:i]); a.append((abs(t)//w)*(-1 if t<0 else 1))
        return dict(count=len(a),min=min(a),max=max(a),above=sum(x>r['threshold'] for x in a),weighted_checksum=sum((i+1)*x for i,x in enumerate(a)))
    if op=='invoice':
        out=dict(customers=[],accepted=0,duplicates=0,ignored=0,rejected=0,gross_cents=0,refund_cents=0,net_cents=0);seen=set();g={}
        for e in r['events']:
            if e['id'] in seen:out['duplicates']+=1;continue
            seen.add(e['id']);c=trim(e['customer']);s=e['status'];a=e['amount_cents']
            if not c or a<0 or s not in ('paid','refund','pending','void'):out['rejected']+=1;continue
            if s in ('pending','void'):out['ignored']+=1;continue
            out['accepted']+=1
            row=g.setdefault(c,dict(customer=c,gross_cents=0,refund_cents=0,net_cents=0,count=0));row['count']+=1
            k='gross_cents' if s=='paid' else 'refund_cents';row[k]+=a;out[k]+=a
        for c,row in sorted(g.items()):row['net_cents']=row['gross_cents']-row['refund_cents'];out['customers'].append(row)
        out['net_cents']=out['gross_cents']-out['refund_cents'];return out
    if op=='access_log':
        out=dict(routes=[],total_count=0,total_errors=0,total_bytes=0);g={}
        for e in r['events']:
            if not r['start_ms']<=e['ts_ms']<r['end_ms']:continue
            c=trim(e['route']); row=g.setdefault(c,dict(route=c,count=0,errors=0,total_bytes=0,d=[]))
            row['count']+=1;row['errors']+=e['status']>=500;row['total_bytes']+=e['bytes'];row['d'].append(e['duration_us'])
        for c,row in sorted(g.items()):
            d=sorted(row.pop('d'));row['max_us']=d[-1];row['p95_us']=d[(95*len(d)+99)//100-1];out['routes'].append(row)
            out['total_count']+=row['count'];out['total_errors']+=row['errors'];out['total_bytes']+=row['total_bytes']
        return out
    return {'error':'unknown_op'}
lines=[];expected=[]
def add(r):lines.append(json.dumps(r,ensure_ascii=rng.choice([True,False]),separators=(',',':')));expected.append(reference(r))
for r in [dict(op='invoice',events=[]),dict(op='access_log',start_ms=0,end_ms=0,events=[]),dict(op='telemetry',samples=[-2,5,8,1],window=2,threshold=3),dict(op='telemetry',samples=[-9007199254740991],window=1,threshold=0),dict(op='invoice',events=[dict(id='x',customer='a',amount_cents=9007199254740991,status='paid')])]:add(r)
for _ in range(180):
    add(dict(op='telemetry',samples=[rng.randrange(-10000000000,10000000000) for _ in range(rng.randrange(80))],window=rng.randrange(-2,85),threshold=rng.randrange(-1000,1000)))
for _ in range(130):
    add(dict(op='invoice',events=[dict(id=str(rng.randrange(35)),customer=rng.choice([' A ','AA','B','a',' Z\t',' \v\f','quote"','back\\slash','line\ninside']),amount_cents=rng.randrange(-2,10000000000),status=rng.choice(['paid','paid','refund','void','pending','bad'])) for _ in range(rng.randrange(100))]))
for _ in range(130):
    add(dict(op='access_log',start_ms=-10,end_ms=20,events=[dict(ts_ms=rng.randrange(-20,30),route=rng.choice([' /z ','/aaa','/b',' \t','/A','x"y']),status=rng.choice([200,499,500,503,999]),duration_us=rng.randrange(10000000000),bytes=rng.randrange(10000000000)) for _ in range(rng.randrange(120))]))
for size in [1,2,19,20,21,99,100,101]:add(dict(op='access_log',start_ms=0,end_ms=1,events=[dict(ts_ms=0,route='/a',status=500,duration_us=i,bytes=1) for i in range(size)]))
for s in ['{','{"op":"invoice",}', '[1,]', '{"x":01}', '{"x":1.}', '{"x":1e}', '{"x":true false}', 'NaN','{"op":"bad","x":"\\uD800"}', '{"x":"\\uDC00"}', '"raw\x01"','{"x":+1}','{"x":--1}', 'false garbage']:
    lines.append(s);expected.append(dict(error='invalid_json'))
for r in [None,[],{},True,45,{'op':'bad','unicode':'😀é'}]:add(r)
# Deeply nested ignored fields exercise the iterative parser and nonrecursive drop.
lines.append('{"op":"bad","nested":'+'['*3000+'0'+']'*3000+'}');expected.append(dict(error='unknown_op'))
# Exact exponent/decimal representation of integer-valued numeric fields.
lines.append('{"op":"telemetry","samples":[9007199254740991.0,-9e3,1.20e2],"window":1e0,"threshold":0}');expected.append(dict(count=3,min=-9000,max=9007199254740991,above=2,weighted_checksum=9007199254723351))
# Valid escape decoding and zero-net retention.
add(dict(op='invoice',events=[dict(id='a',customer=' \t\vA\f',amount_cents=8,status='paid'),dict(id='b',customer='A',amount_cents=8,status='refund')]))
# 100 KiB+ line, repeated in the same long-lived process.
big=dict(op='invoice',events=[dict(id=str(i),customer=('AA' if i%2 else 'B'),amount_cents=123456789,status='paid') for i in range(1600)])
add(big);add({'op':'telemetry','samples':[7,-8,9],'window':2,'threshold':0});add(big)
# Mixed newline forms, blanks and final unterminated line.
data=b' \t\r\n'+b''.join((s+('\r\n' if i%2 else '\n')).encode() for i,s in enumerate(lines[:-1]))+lines[-1].encode()
(ROOT/'test_input.jsonl').write_bytes(data)
subprocess.run([str(ROOT/'worker.sh'),str(ROOT/'test_input.jsonl'),str(ROOT/'test_output.jsonl')],cwd='/private/tmp',check=True)
out=(ROOT/'test_output.jsonl').read_text().splitlines()
assert len(out)==len(expected),(len(out),len(expected))
for i,(actual,want) in enumerate(zip(out,expected)):
    actual=json.loads(actual)
    assert actual==want,(i,lines[i][:200],actual,want)
print(f'PASS: {len(out)} response comparisons; {len(data)} input bytes; longest line {max(len(s.encode()) for s in lines)} bytes')
