import json, pathlib, random, statistics, subprocess, sys, time
root=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,'{BENCHMARK_REPOSITORY_ROOT}')
from lib import pilot_oracle as p, measurement as m
folder=root/'results/pilot_probes';folder.mkdir(exist_ok=False)
rng=random.Random(7126);jobs=[]
for n in (100,1000,5000):
 entries=[{'id':str(i),'account':'acct'+str(rng.randrange(max(1,n//10))),'amount':rng.randrange(-50,51)} for i in range(n)]
 jobs.append((f'ledger_{n}',{'op':'ledger','entries':entries},p.ledger(entries)))
nodes=[f'n{i:03d}' for i in range(100)];edges=[[nodes[i],nodes[j]] for i in range(100) for j in range(i+1,100) if rng.random()<0.03]
jobs.append(('topo_100',{'op':'topo','nodes':nodes,'edges':edges},p.topo(nodes,edges)))
ints=[[i,i+3] for i in range(0,10000,10)];rng.shuffle(ints);jobs.append(('merge_1000',{'op':'merge','intervals':ints},p.merge(ints)))
rows=[]
for trial in (1,2):
 work=root/'author'/f'pilot{trial}'
 for mode in ('wrapper','prepared'):
  for name,request,expected in jobs:
   if mode=='prepared' and name not in ('ledger_1000','topo_100','merge_1000'):continue
   inp=folder/f'{name}.json';inp.write_text(json.dumps(request));samples=[];error=None
   for rep in range(6):
    start=time.perf_counter()
    try:
     proc=subprocess.run([str(work/('run.sh' if mode=='wrapper' else 'program')),str(inp)],cwd=work,capture_output=True,text=True,timeout=10)
     elapsed=time.perf_counter()-start;valid=proc.returncode==0 and m.strict_equal(m.parse_json(proc.stdout),expected)
     if not valid:error={'code':proc.returncode,'stdout':proc.stdout[:300],'stderr':proc.stderr[-500:]};break
     if rep:samples.append(elapsed)
    except (OSError,ValueError,subprocess.TimeoutExpired) as e:error=str(e);break
   row={'language':'rattle','trial':trial,'mode':mode,'workload':name,'valid':error is None,'samples':samples,'median_seconds':statistics.median(samples) if samples else None,'error':error};rows.append(row)
   print(json.dumps(row),flush=True)
(folder/'performance.json').write_text(json.dumps(rows,indent=2)+'\n')
sorting=[]
requests=[{'op':'ledger','entries':[{'id':str(i),'account':k,'amount':1} for i,k in enumerate(['b','aa','a'])]},{'op':'topo','nodes':['b','aa','a'],'edges':[]}]
for trial in (1,2):
 for req in requests:
  path=folder/f'sort_{req["op"]}.json';path.write_text(json.dumps(req));expected=p.ledger(req['entries']) if req['op']=='ledger' else p.topo(req['nodes'],req['edges']);work=root/'author'/f'pilot{trial}'
  proc=subprocess.run([str(work/'run.sh'),str(path)],cwd=work,capture_output=True,text=True,timeout=10)
  try:actual=m.parse_json(proc.stdout)
  except ValueError:actual=proc.stdout
  sorting.append({'trial':trial,'op':req['op'],'correct':proc.returncode==0 and m.strict_equal(actual,expected),'expected':expected,'actual':actual,'exit_code':proc.returncode})
(folder/'sorting.json').write_text(json.dumps(sorting,indent=2)+'\n')
print('Pilot stress/prepared successful:',sum(x['valid'] for x in rows),'of',len(rows),'sorting:',sum(x['correct'] for x in sorting),'of',len(sorting))
