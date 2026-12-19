import json, subprocess
from pathlib import Path
R=Path(__file__).resolve().parent
valid=['0','-0','1.5','1e99999','-2E-90','true','false','null','"\\u0000"','"\\uD834\\uDD1E"','[{},[],true,null,3.0]','{"a":1,"a":2}', '{"op":"not_known","text":"é😀"}']
bad=['',' ', '00','-01','-','1e+','1.e2','1e--2','1e2.0','[1 2]','[1,,2]','{"x" 3}','{"x":}', '{"x":1,,"y":2}','{"x":1}{}','tru','False','"\\x41"','"\\u123"','"\\uqqqq"','"\\uD800x"','"\\uD800\\u0041"','"a\tb"','[\v1]','[1,]','{"a":1,}']
requests=[];expected=[]
for s in valid:
    json.loads(s);requests.append(s.encode());expected.append({'error':'unknown_op'})
for s in bad:
    if not s.strip():continue
    try:json.loads(s)
    except (ValueError,TypeError):pass
    else:
        assert "\\uD800" in s, s  # Python accepts unpaired surrogates; worker requires Unicode scalar values.
    requests.append(s.encode());expected.append({'error':'invalid_json'})
requests += [b'{"op":"x","s":"\xff"}',b'\xff',b'{"op":"telemetry","samples":[-5,-2,-1],"window":2,"threshold":-2}']
expected += [{'error':'invalid_json'},{'error':'invalid_json'},{'count':2,'min':-3,'max':-1,'above':1,'weighted_checksum':-5}]
(R/'test_json_input.jsonl').write_bytes(b'\n'.join(requests))
subprocess.run([str(R/'worker.sh'),str(R/'test_json_input.jsonl'),str(R/'test_json_output.jsonl')],check=True)
actual=[json.loads(s) for s in (R/'test_json_output.jsonl').read_text().splitlines()]
assert actual==expected,[(requests[i],a,e) for i,(a,e) in enumerate(zip(actual,expected)) if a!=e]
print(f'PASS: {len(actual)} additional JSON syntax, UTF-8, and signed-division checks')
