#!/usr/bin/env python3
"""Generate JUnit5 test suites with an LLM. Real API calls only. Resumable, rate-limited, fully logged."""
import os,sys,json,time,argparse,urllib.request,urllib.error,datetime
HOME=os.path.expanduser('~/sqj'); SRC=os.path.expanduser('~/commons-lang/src/main/java/')
PROMPT=open(HOME+'/config/prompt.txt').read()
def load_key(n):
    import os
    v = os.environ.get(f'{n.upper()}_API_KEY')
    if v: return v.strip()
    return open(f'/tmp/sec/{n}.key').read().strip()
import re
def src_of(cls):
    t=open(SRC+cls.replace('.','/')+'.java',encoding='utf-8').read()
    t=re.sub(r'/\*.*?\*/','',t,flags=re.S)          # strip block/javadoc comments (documented in protocol)
    return re.sub(r'\n\s*\n+','\n',t)
def build(cls):
    simple=cls.split('.')[-1]; pkg=cls.rsplit('.',1)[0]
    return PROMPT.format(pkg=pkg,simple=simple,source=src_of(cls))
def call_gemini(model,prompt,temp,seed):
    url=f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
    body={'contents':[{'role':'user','parts':[{'text':prompt}]}],'generationConfig':{'temperature':temp,'seed':seed,'maxOutputTokens':8192}}
    return url,{'x-goog-api-key':load_key('gemini'),'Content-Type':'application/json'},body
def call_groq(model,prompt,temp,seed):
    url='https://api.groq.com/openai/v1/chat/completions'
    body={'model':model,'messages':[{'role':'user','content':prompt}],'temperature':temp,'seed':seed,'max_completion_tokens':6000}
    return url,{'Authorization':'Bearer '+load_key('groq'),'Content-Type':'application/json','User-Agent':'sqj-research/1.0'},body
def one(provider,model,cls,run,temp,cond,outdir,max_retry=6):
    p=f'{outdir}/{provider}__{model.replace("/","_")}/{cond}/{cls}/run{run:02d}.json'
    if os.path.exists(p): return 'skip'
    os.makedirs(os.path.dirname(p),exist_ok=True)
    prompt=build(cls); seed=run
    url,hdr,body=(call_gemini if provider=='gemini' else call_groq)(model,prompt,temp,seed)
    for attempt in range(max_retry):
        t0=time.time()
        req=urllib.request.Request(url,data=json.dumps(body).encode(),headers=hdr)
        try:
            r=urllib.request.urlopen(req,timeout=180); resp=json.load(r); status=r.status; rh={k:v for k,v in r.headers.items() if 'ratelimit' in k.lower()}
        except urllib.error.HTTPError as e:
            txt=e.read().decode()[:500]
            if e.code in(429,500,503):
                wait=min(120,10*2**attempt); ra=e.headers.get('retry-after')
                if ra: wait=max(wait,float(ra)+1)
                if 'per day' in txt.lower() or 'RPD' in txt or 'daily' in txt.lower(): return 'DAILY_LIMIT'
                print(f'  {e.code} retry in {wait:.0f}s',file=sys.stderr); time.sleep(wait); continue
            json.dump({'error':e.code,'text':txt,'ts':time.time()},open(p+'.err','w')); return f'ERR{e.code}'
        except Exception as e:
            print('  net error',str(e)[:80],file=sys.stderr); time.sleep(15); continue
        rec={'provider':provider,'requested_model':model,'class':cls,'run':run,'condition':cond,'temperature':temp,'seed':seed,'prompt_sha':__import__('hashlib').sha256(prompt.encode()).hexdigest(),
             'request_utc':datetime.datetime.utcfromtimestamp(t0).isoformat()+'Z','latency_s':time.time()-t0,'http_status':status,'rate_headers':rh,'response':resp}
        json.dump(rec,open(p,'w'),indent=1); return 'ok'
    return 'FAILED'
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--provider',required=True); ap.add_argument('--model',required=True)
    ap.add_argument('--classes',required=True,help='all|small'); ap.add_argument('--runs',type=int,required=True)
    ap.add_argument('--temp',type=float,default=0.7); ap.add_argument('--cond',default='t0.7'); ap.add_argument('--max-calls',type=int,default=50)
    ap.add_argument('--workers',type=int,default=3); ap.add_argument('--deadline',type=float,default=100); ap.add_argument('--sleep',type=float,default=5); ap.add_argument('--out',default=HOME+'/raw'); a=ap.parse_args()
    c=json.load(open(HOME+'/config/classes.json')); cl=c['small_subset'] if a.classes=='small' else [x['class'] for x in c['selected']]
    import threading,queue
    jobs=[(run,cls) for run in range(1,a.runs+1) for cls in cl]
    jobs=[j for j in jobs if not os.path.exists(f'{a.out}/{a.provider}__{a.model.replace("/","_")}/{a.cond}/{j[1]}/run{j[0]:02d}.json')][:a.max_calls]
    lock=threading.Lock(); state={'last':0.0,'n':0,'stop':False}; q=queue.Queue()
    for j in jobs: q.put(j)
    def worker():
        while not state['stop']:
            try: run,cls=q.get_nowait()
            except queue.Empty: return
            with lock:
                w=state['last']+a.sleep-time.time()
                if w>0: time.sleep(w)
                state['last']=time.time()
            if time.time()>DEADLINE: return
            st=one(a.provider,a.model,cls,run,a.temp,a.cond,a.out)
            with lock: state['n']+=1; print(state['n'],cls.split('.')[-1],run,st,flush=True)
            if st=='DAILY_LIMIT': state['stop']=True
    DEADLINE=time.time()+a.deadline
    ts=[threading.Thread(target=worker) for _ in range(a.workers)]
    [t.start() for t in ts]; [t.join() for t in ts]
    print('done',state['n'],'remaining',q.qsize())
