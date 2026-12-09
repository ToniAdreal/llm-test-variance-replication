# Pre-registered subject selection (seed fixed before any LLM call).
import os,re,random,json,subprocess
base=os.path.expanduser('~/commons-lang/src/main/java/')
PK=['org/apache/commons/lang3','org/apache/commons/lang3/math','org/apache/commons/lang3/mutable','org/apache/commons/lang3/tuple','org/apache/commons/lang3/text','org/apache/commons/lang3/time','org/apache/commons/lang3/util']
EXCL=re.compile(r'Thread|Concurrent|System|Exception|Runtime|Event|Reflect|Serial|Annotation|Memoiz|Failable|Builder|Stream|Function|Arch|Locale|Charset|Desktop|Jvm|Java|Os|Syntax|Compare|Validate|Streams|Supplier|Consumer|Context|Safe|Lazy|Random|Deprecated|Escape|Time|Date|Stop|Calendar|Duration')
cands=[]
for pk in PK:
  root=base+pk
  for f in sorted(os.listdir(root)):
      if not f.endswith('.java') or f in('package-info.java',):continue
      n=f[:-5]
      if EXCL.search(n):continue
      src=open(os.path.join(root,f),encoding='utf-8').read()
      if not re.search(r'^public (final |abstract )?class '+n,src,re.M):continue
      loc=sum(1 for l in src.splitlines() if l.strip() and not l.strip().startswith(('*','/*','//')))
      if 60<=loc<=900:cands.append((pk.replace('/','.')+'.'+n,loc))
random.seed(20261206)
sel=sorted(random.sample(cands,min(40,len(cands))))
json.dump({'candidates':len(cands),'seed':20261206,'selected':[{'class':n,'loc':l} for n,l in sel]},open('config/classes.json','w'),indent=1)
small=sorted(sel,key=lambda x:(x[1],x[0]))[:12]
d=json.load(open('config/classes.json'));d['small_subset']=[n for n,_ in small];json.dump(d,open('config/classes.json','w'),indent=1)
print(len(cands),len(sel));print([n for n,_ in sel])
