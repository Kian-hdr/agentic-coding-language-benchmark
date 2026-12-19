import json, os, pathlib, subprocess, sys, time
ROOT=pathlib.Path(__file__).resolve().parent
AUTH=pathlib.Path('{AUTHORIZATION_SOURCE_ROOT}')
WORK=AUTH/'build/benchmark_IND845'
OUT=ROOT/'assurance';OUT.mkdir(exist_ok=False)
PYTHON='/opt/homebrew/bin/python3.12'
SANDBOX=AUTH/'scripts/run-isolated-macos.sh'
ENV=os.environ.copy();ENV['PATH']='{LOCAL_HOME}/.cargo/bin:'+ENV.get('PATH','')

def run(label, command, cwd, expected=0):
    start=time.perf_counter()
    result=subprocess.run([str(x) for x in command],cwd=cwd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=ENV,timeout=180)
    elapsed=time.perf_counter()-start
    (OUT/(label+'.log')).write_text(result.stdout)
    record={'label':label,'seconds':round(elapsed,6),'exit_code':result.returncode,'expected_exit_code':expected,'pass':result.returncode==expected}
    print(json.dumps(record),flush=True)
    return record,result.stdout

records=[]
port=AUTH/'port'
logic_code=f"import sys,pathlib; sys.path.insert(0, {str(port/'rattle/bootstrap/macos')!r}); from prove_macos import ensure_checked_logic; ensure_checked_logic(pathlib.Path({str(port/'build/rattle')!r}), pathlib.Path({str(port/'build/logic-cache-IND845')!r}),4)"
for name in ('cold','warm'):
    rec,_=run(f'logic_{name}',[SANDBOX,PYTHON,'-c',logic_code],AUTH);records.append(rec)
for name in ('baseline','maintenance'):
    work=WORK/name; driver=work/'scripts/prove-macos.py'
    # Preserve prior diagnostic artifacts and make each first proof cache cold.
    proof=work/'build/proof'
    if proof.exists():proof.rename(work/'build/proof_preflight')
    for i in range(3):
        rec,_=run(f'{name}_proof_{"cold" if i==0 else "warm"}_{i}',[SANDBOX,PYTHON,'-u',driver],work);records.append(rec)
    mutation=work/'build/mutation'
    if mutation.exists():mutation.rename(work/'build/mutation_preflight')
    rec,log=run(name+'_mutation',[SANDBOX,PYTHON,'-u',driver,'--mutation'],work,expected=1);rec['expected_contract_failure']='the goal does not follow' in log and 'decide-returns-then-not-approved' in log;rec['pass']=rec['pass'] and rec['expected_contract_failure'];records.append(rec)
    rec,log=run(name+'_model',[SANDBOX,work/'scripts/check-model.sh'],work);rec['all_declarations_admitted']='8 declaration(s) admitted, 0 rejected, 0 with holes' in log;rec['pass']=rec['pass'] and rec['all_declarations_admitted'];records.append(rec)
    rec,log=run(name+'_native',[work/'scripts/test-native.sh'],work);rec['two_tests_passed']='2 passed; 0 failed' in log;rec['pass']=rec['pass'] and rec['two_tests_passed'];records.append(rec)
summary={'records':records,'passed':sum(r['pass'] for r in records),'total':len(records),'all_passed':all(r['pass'] for r in records),'proof_cache_conditions':'Cold proof resets the program-specific output directory while reusing the port checked logic. Warm proofs reuse that directory. Separate logic cold/warm uses a new logic cache. Timings include launching the program and checker.','maintenance':'Require explicit approval for reads in addition to sends/spends, update spec and native harness, fix generated proof obligation. Baseline retained.'}
(OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k!='records'}),flush=True)
raise SystemExit(0 if summary['all_passed'] else 1)
