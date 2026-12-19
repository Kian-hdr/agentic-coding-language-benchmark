import argparse, concurrent.futures, hashlib, json, os, pathlib, re, shutil, signal, subprocess, time
ROOT=pathlib.Path(__file__).resolve().parent
REPO=pathlib.Path('{BENCHMARK_REPOSITORY_ROOT}')
MODEL='gpt-6.1-sol'
FLAGS=['--ignore-user-config','--ephemeral','--skip-git-repo-check','--disable','apps','--disable','plugins','--disable','memories','--disable','multi_agent','--disable','multi_agent_v2','--disable','hooks','--disable','skill_search','-s','workspace-write','-m',MODEL,'-c','mcp_servers={}','-c','model_reasoning_effort="medium"','-c','approval_policy="never"','-c','sandbox_workspace_write.network_access=false','--json']
CAPS={'initial_pilot':480,'extension':240,'initial_deep':720,'optimized':360,'maintenance':240}
SOURCE_SUFFIXES={'.rt','.rs','.antt','.md','.txt','.sh','.json','.toml','.bazel','.bzl','.lock','.py'}
def paths(lane,stage):
    return ROOT/'author'/lane, ROOT/'receipts'/lane/stage, ROOT/'snapshots'/lane/stage

def prepare(lane,stage):
    work,receipt,snap=paths(lane,stage)
    receipt.mkdir(parents=True,exist_ok=False)
    if stage.startswith('initial'):
        work.mkdir(parents=True,exist_ok=False)
        if lane.startswith('pilot'):
            spec=(REPO/'archive/pilot/reports/BENCHMARK.md').read_text().split('## Initial tasks\n')[1].split('## Later change')[0]
        else: spec=(REPO/'archive/deep/reports/SPEC.md').read_text()
        (work/'SPEC.md').write_text(spec)
        shutil.copy2(ROOT/'packet.md',work/'LANGUAGE.md')
        shutil.copy2(ROOT/'preflight/rattle-build',work/'rattle-build')
    if lane.startswith('pilot'):
        source=REPO/'archive/pilot/prompts/rust_1'/('initial_prompt.txt' if stage=='initial_pilot' else 'extension_prompt.txt')
    else:
        source=REPO/'archive/deep/prompts/rust'/('initial_prompt.txt' if stage=='initial_deep' else f'{stage}_prompt.txt')
    prompt=source.read_text()
    if stage.startswith('initial'): prompt=re.sub(r'\brust\b','Rattle',prompt)
    (receipt/'prompt.txt').write_text(prompt)
    return work,receipt,snap,prompt

def source_snapshot(work,snap):
    snap.mkdir(parents=True,exist_ok=False)
    for src in sorted(work.rglob('*')):
        rel=src.relative_to(work)
        if any(x.startswith('.') or x in {'build','target','cache','__pycache__','node_modules'} for x in rel.parts): continue
        if src.is_symlink() or not src.is_file(): continue
        if src.suffix not in SOURCE_SUFFIXES and src.name not in {'rattle-build','Makefile'}: continue
        if src.stat().st_size>512*1024: continue
        dst=snap/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)

def author(lane,stage):
    work,receipt,snap,prompt=prepare(lane,stage)
    cap=CAPS[stage]; start=time.monotonic(); timed_out=False
    command=['codex','exec',*FLAGS,'-C',str(work),'-']
    with (receipt/'events.jsonl').open('w') as out,(receipt/'stderr.log').open('w') as err:
        p=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=out,stderr=err,text=True,start_new_session=True)
        (receipt/'pid.txt').write_text(str(p.pid))
        try:p.communicate(prompt,timeout=cap)
        except subprocess.TimeoutExpired:
            timed_out=True
            try:os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            try:p.wait(timeout=8)
            except subprocess.TimeoutExpired:
                try:os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                p.wait()
    record={'language':'rattle','lane':lane,'stage':stage,'model_requested':MODEL,'reasoning_requested':'medium','cap_seconds':cap,'elapsed_seconds':round(time.monotonic()-start,3),'exit_code':p.returncode,'timed_out':timed_out,'usage':[],'commands':0,'failed_commands':0,'error_types':[],'turn_completed':False,'assistant_messages':0}
    for line in (receipt/'events.jsonl').read_text().splitlines():
        try:e=json.loads(line)
        except ValueError:continue
        if e.get('usage'):record['usage'].append(e['usage'])
        if e.get('type')=='turn.completed':record['turn_completed']=True
        if e.get('type')=='item.completed':
            item=e.get('item',{})
            if item.get('type')=='command_execution':record['commands']+=1;record['failed_commands']+=int(item.get('exit_code') not in (0,None))
            if item.get('type')=='agent_message':record['assistant_messages']+=1
        if e.get('type') in ('error','turn.failed'):record['error_types'].append(e.get('type'))
    record['prompt_sha256']=hashlib.sha256(prompt.encode()).hexdigest()
    (receipt/'metrics.json').write_text(json.dumps(record,indent=2)+'\n')
    source_snapshot(work,snap)
    print(json.dumps(record),flush=True)
    return record

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('pairs',nargs='+',help='lane:stage'); parser.add_argument('--parallel',type=int,default=1); args=parser.parse_args()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.parallel) as executor:
        futures=[executor.submit(author,*pair.split(':')) for pair in args.pairs]
        for future in futures:future.result()
