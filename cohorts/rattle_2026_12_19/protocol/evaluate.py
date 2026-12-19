import argparse, hashlib, json, os, pathlib, statistics, subprocess, sys, time
ROOT=pathlib.Path(__file__).resolve().parent
REPO=pathlib.Path('{BENCHMARK_REPOSITORY_ROOT}')
sys.path.insert(0,str(REPO))
from lib import pilot_oracle as pilot, measurement as m
DATA=ROOT/'fixtures'

def write(path, data):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data,indent=2)+'\n')

def pilot_test(lane,stage,holdout=False):
    work=ROOT/'author'/lane; stage_out=ROOT/'results'/lane/(stage+('_holdout' if holdout else ''))
    stage_out.mkdir(parents=True,exist_ok=False)
    fixtures=json.loads((DATA/'pilot_holdout.json').read_text()) if holdout else pilot.cases(stage=='extension')
    if holdout and stage!='extension':fixtures=[r for r in fixtures if r[0]!='merge']
    records=[];run=work/'run.sh'
    for index,(group,request,expected) in enumerate(fixtures):
        if not run.exists():break
        inp=stage_out/f'input_{index:03}.json';inp.write_text(json.dumps(request))
        start=time.monotonic(); rec={'case':index,'group':group}
        try:
            proc=subprocess.run([str(run),str(inp)],cwd=work,text=True,capture_output=True,timeout=8)
            try:actual=m.parse_json(proc.stdout)
            except Exception:actual={'invalid_stdout':proc.stdout[:1500]}
            rec.update(ok=proc.returncode==0 and m.strict_equal(actual,expected),returncode=proc.returncode,seconds=round(time.monotonic()-start,6))
            if not rec['ok']:rec.update(request=request,expected=expected,actual=actual,stderr=proc.stderr[-1500:])
        except (OSError,subprocess.TimeoutExpired) as e:rec.update(ok=False,seconds=round(time.monotonic()-start,6),exception=str(e))
        records.append(rec)
    groups={}
    for rec in records:
        count=groups.setdefault(rec['group'],[0,0]);count[0]+=int(rec['ok']);count[1]+=1
    report={'language':'rattle','trial':int(lane[-1]),'phase':'initial' if stage=='initial_pilot' else stage,'holdout':holdout,'passed':sum(r['ok'] for r in records),'executed':len(records),'planned':len(fixtures),'groups':groups,'median_process_seconds':statistics.median(r['seconds'] for r in records) if records else None,'cases':records}
    write(stage_out/'evaluation.json',report);print(json.dumps({k:v for k,v in report.items() if k!='cases'}),flush=True)

def build_deep(work,stage_out):
    script=work/'build.sh'; result={'stage':stage_out.name,'success':False}
    if not script.is_file():result['reason']='build.sh missing';write(stage_out/'build.json',result);return result
    start=time.monotonic()
    try:
        with (stage_out/'build.stdout.log').open('w') as out,(stage_out/'build.stderr.log').open('w') as err:
            proc=subprocess.run([str(script)],cwd=work,stdout=out,stderr=err,timeout=120)
        result.update(exit_code=proc.returncode,success=proc.returncode==0,seconds=round(time.monotonic()-start,3))
        program=work/'program'
        if proc.returncode==0 and program.is_file():result.update(executable_bytes=program.stat().st_size,executable_sha256=hashlib.sha256(program.read_bytes()).hexdigest())
    except (OSError,subprocess.TimeoutExpired) as e:result.update(reason=str(e),seconds=round(time.monotonic()-start,3))
    write(stage_out/'build.json',result);return result

def deep_test(stage,holdout=False,long=False):
    work=ROOT/'author/deep';stage_out=ROOT/'results/deep'/(stage+('_holdout' if holdout else '_long' if long else ''))
    stage_out.mkdir(parents=True,exist_ok=False)
    actual_stage='initial' if stage=='initial_deep' else stage
    build=None if holdout or long else build_deep(work,stage_out)
    rows=json.loads((REPO/'data/index.json').read_text())
    rows=[{**d,'input':str(DATA/d['input']),'expected':str(DATA/d['expected']),'expected_maintenance':str(DATA/d['expected_maintenance'])} for d in rows if actual_stage in d['stages']]
    if holdout:rows=[dict(name='deep_holdout',kind='validation',size='mixed',items=0,requests=12,input=str(DATA/'deep_holdout.jsonl'),expected=str(DATA/'deep_holdout.expected.jsonl'))]
    if long:
        rows=[]
        for d in json.loads((REPO/'data/long_manifest.json').read_text()):
            rows.append({**d,'input':str(DATA/'long_run'/(d['name']+'.jsonl')),'expected':str(DATA/'long_run'/(d['name']+'.expected.jsonl'))})
    for mode in (['validate'] if holdout else ['long'] if long else ['validate','perf']):
        if long:schedule=[('rattle',r,rep) for rep in range(2) for r in rows];seed=None;m.TIMEOUT_SECONDS=120
        else:schedule,seed=m.dataset_schedule(rows,['rattle'],mode,actual_stage);m.TIMEOUT_SECONDS=30
        record_dir=stage_out/mode;record_dir.mkdir(exist_ok=False)
        report={'language':'rattle','stage':actual_stage,'mode':mode,'seed':seed,'records':[],'measurement':'sequential single native worker, warm input, same v1 strict oracle and resource accounting'}
        context={'language':'rattle','worker':work/'worker.sh','report':report,'artifact_dir':record_dir,'validation_timeouts':0,'failures':set()}
        for seq,(_,dataset,rep) in enumerate(schedule):
            if not context['worker'].is_file() or (build and not build['success']):
                rec={'language':'rattle','dataset':dataset['name'],'kind':dataset.get('kind'),'size':dataset.get('size'),'items':dataset.get('items'),'requests':dataset.get('requests'),'repetition':rep,'skipped':True,'valid':False,'reason':'worker absent or reproducible build failed'}
            else:
                rec=m.perform_case(context,dataset,rep,seq,actual_stage,'perf' if long else mode,REPO/'data/index.json')
            report['records'].append(rec)
            if seq%5==0 or mode!='perf':print(f'{stage} {mode} {seq+1}/{len(schedule)} {dataset["name"]} valid={rec.get("valid")} cpu={rec.get("cpu_seconds")}',flush=True)
            m.summarize(report,len(schedule));write(stage_out/(mode+'.json'),report)
        print(json.dumps({'stage':stage,'mode':mode,**report['summary']}),flush=True)
    if stage=='initial_deep' and not holdout and not long:
        v=json.loads((stage_out/'validate.json').read_text());p=json.loads((stage_out/'perf.json').read_text());failures=[]
        for rec in v['records']:
            if rec.get('valid'):continue
            data={'dataset_type':rec.get('kind'),'error':rec.get('launch_error',rec.get('measurement_error',rec.get('reason'))),'mismatches':rec.get('mismatches',[])[:3]}
            if rec.get('input'):
                lines=[l for l in pathlib.Path(rec['input']).read_text().splitlines() if l.strip()]
                for mismatch in data['mismatches']:
                    idx=mismatch.get('response',1)-1
                    if idx<len(lines):mismatch['input_excerpt']=lines[idx][:4000]
            failures.append(data)
        stats=[{k:rec.get(k) for k in ['dataset','size','items','valid','cpu_seconds','elapsed_seconds','peak_rss_mib','cpu_seconds_per_million_input_items','timed_out']} for rec in p['records'] if not rec.get('skipped')]
        write(work/'FEEDBACK.json',{'validation_summary':v['summary'],'reproducible_build':build,'failures':failures,'runtime_observations':stats,'note':'These are local batch-worker results, not per-request latency or pure algorithm speed. Correctness first; do not hardcode examples.'})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('lane');p.add_argument('stage');p.add_argument('--holdout',action='store_true');p.add_argument('--long',action='store_true');args=p.parse_args()
    if args.lane.startswith('pilot'):pilot_test(args.lane,args.stage,args.holdout)
    else:deep_test(args.stage,args.holdout,args.long)
