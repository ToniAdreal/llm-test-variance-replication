#!/usr/bin/env python3
"""Compile, run and mutation-test each generated suite. Writes eval/<rel>.json (one per raw file). Resumable."""
import os,sys,json,re,glob,subprocess,shutil,time,xml.etree.ElementTree as ET
H=os.path.expanduser('~/sqj'); JH=glob.glob(os.path.expanduser('~/tc/jdk-17*'))[0]; J=JH+'/bin/'
CL=os.path.expanduser('~/commons-lang/target/classes'); LIB=':'.join(glob.glob(H+'/lib/*.jar')); 
def text_of(rec):
    r=rec['response']
    if 'candidates' in r: return ''.join(p.get('text','') for p in r['candidates'][0].get('content',{}).get('parts',[]))
    return r['choices'][0]['message'].get('content') or ''
def extract(t):
    m=re.findall(r'```(?:java)?\s*\n(.*?)```',t,re.S)
    return max(m,key=len) if m else None

def remove_methods(code,names):
    removed=0
    for nm in names:
        m=re.search(r'((?:@\w+(?:\([^)]*\))?\s*)+)(?:public |protected |private )?(?:static )?void\s+'+re.escape(nm)+r'\s*\([^)]*\)[^{]*\{',code)
        if not m: continue
        i=m.end(); d=1
        while i<len(code) and d>0:
            d+= (code[i]=='{')-(code[i]=='}'); i+=1
        code=code[:m.start()]+code[i:]; removed+=1
    return code,removed
def failed_names(log):
    return list(dict.fromkeys(re.findall(r'MethodSource \[className = [^,]+, methodName = \'?([A-Za-z0-9_$]+)',log)+re.findall(r'\[X\] ([A-Za-z0-9_$]+)\(',log)))
def sh(cmd,timeout):
    try:
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout); return p.returncode,p.stdout+p.stderr
    except subprocess.TimeoutExpired: return 124,'TIMEOUT'
def evaluate(rawpath):
    rec=json.load(open(rawpath)); cls=rec['class']; simple=cls.split('.')[-1]; pkg=cls.rsplit('.',1)[0]
    out={'raw':os.path.relpath(rawpath,H),'class':cls,'run':rec['run'],'condition':rec['condition'],'model':rec['requested_model'],'provider':rec['provider'],'temperature':rec['temperature']}
    code=extract(text_of(rec))
    if not code: out['status']='no_code'; return out
    wd=f'/tmp/ev/{os.getpid()}'; shutil.rmtree(wd,ignore_errors=True); os.makedirs(wd+'/src/'+pkg.replace('.','/')); os.makedirs(wd+'/cls')
    tn=f'{simple}GenTest'; fp=f'{wd}/src/{pkg.replace(".","/")}/{tn}.java'; open(fp,'w').write(code)
    out['test_loc']=sum(1 for l in code.splitlines() if l.strip()); out['n_test_annotations']=len(re.findall(r'@(?:Test|ParameterizedTest)\b',code))
    rc,log=sh([J+'javac','-nowarn','-d',wd+'/cls','-cp',CL+':'+LIB,fp],120)
    if rc!=0: out['status']='compile_fail'; out['log']=log[-600:]; shutil.rmtree(wd,ignore_errors=True); return out
    # run tests; repair-by-deletion of failing test methods (pre-registered), recording counts
    out['tests_removed_junit']=0
    for rnd in range(4):
        rc,log=sh([J+'java','-jar',H+'/lib/junit-platform-console-standalone-1.13.4.jar','execute','-cp',wd+'/cls:'+CL+':'+LIB,'--select-class',f'{pkg}.{tn}','--details=tree','--disable-ansi-colors','--disable-banner'],180)
        m=re.search(r'(\d+) tests successful',log); f=re.search(r'(\d+) tests failed',log); s_=re.search(r'(\d+) tests found',log)
        out['tests_found_initial' if rnd==0 else 'tests_found_last']=int(s_.group(1)) if s_ else None
        nf=int(f.group(1)) if f else 0
        if rnd==0: out['tests_fail_initial']=nf
        if nf==0: break
        names=failed_names(log)
        code,k=remove_methods(code,names)
        if k==0: out['status']='tests_fail_unrepairable'; out['log']=log[-500:]; shutil.rmtree(wd,ignore_errors=True); return out
        out['tests_removed_junit']+=k; open(fp,'w').write(code)
        rc,l2=sh([J+'javac','-nowarn','-d',wd+'/cls','-cp',CL+':'+LIB,fp],120)
        if rc!=0: out['status']='compile_fail_after_repair'; out['log']=l2[-400:]; shutil.rmtree(wd,ignore_errors=True); return out
    else:
        out['status']='tests_fail_unrepairable'; shutil.rmtree(wd,ignore_errors=True); return out
    out['tests_final']=len(re.findall(r'@(?:Test|ParameterizedTest)\b',code))
    if out['tests_final']==0: out['status']='no_tests_left'; shutil.rmtree(wd,ignore_errors=True); return out
    out['tests_removed_pit']=0
    for prnd in range(3):
        rc,log=sh([J+'java','-cp',LIB,'org.pitest.mutationtest.commandline.MutationCoverageReport','--reportDir',wd+'/pit','--targetClasses',cls,'--targetTests',f'{pkg}.{tn}','--sourceDirs',os.path.expanduser('~/commons-lang/src/main/java'),
            '--classPath',wd+'/cls,'+CL+','+LIB.replace(':',','),'--outputFormats','XML','--threads','1','--timeoutConst','4000','--mutators','DEFAULTS','--verbose=false','--jvmArgs','-Xmx512m'],100)
        if rc==124:
            out['status']='pit_timeout'; shutil.rmtree(wd,ignore_errors=True); return out
        xp=wd+'/pit/mutations.xml'
        if os.path.exists(xp): break
        names=re.findall(r'\[method:([A-Za-z0-9_$]+)\(',log)
        if not names: break
        code,k=remove_methods(code,names)
        if k==0: break
        out['tests_removed_pit']+=k; open(fp,'w').write(code); sh([J+'javac','-nowarn','-d',wd+'/cls','-cp',CL+':'+LIB,fp],120)
    if not os.path.exists(xp): out['status']='pit_fail'; out['log']='\n'.join(l for l in log.splitlines() if re.search(r'Exception|ERROR|FAIL|failing|Caused|error',l))[:1200]; shutil.rmtree(wd,ignore_errors=True); return out
    out['tests_final']=len(re.findall(r'@(?:Test|ParameterizedTest)\b',code))
    st={}
    for mu in ET.parse(xp).getroot().iter('mutation'): st[mu.get('status')]=st.get(mu.get('status'),0)+1
    tot=sum(st.values()); killed=st.get('KILLED',0)+st.get('TIMED_OUT',0)+st.get('MEMORY_ERROR',0)
    out.update(status='ok',mutants_total=tot,mutants_killed=killed,mutants_nocov=st.get('NO_COVERAGE',0),mutants_survived=st.get('SURVIVED',0),mutation_score=killed/tot if tot else None,mutation_status_counts=st)
    shutil.rmtree(wd,ignore_errors=True); return out
if __name__=='__main__':
    os.makedirs(H+'/eval',exist_ok=True); root=sys.argv[1]; n=0
    for rp in sorted(glob.glob(root+'/**/run*.json',recursive=True)):
        ep=H+'/eval/'+os.path.relpath(rp,H).replace('/','__')
        if os.path.exists(ep): continue
        t=time.time(); o=evaluate(rp); o['eval_seconds']=time.time()-t; json.dump(o,open(ep,'w'),indent=1)
        print(o['class'].split('.')[-1],o['run'],o['status'],o.get('mutation_score'),f"{o['eval_seconds']:.0f}s",flush=True)
