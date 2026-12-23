"""1. Ask the real systemd what it reads from every distinct restart config; 2. crash real services and see which ones stop."""
import json,os,subprocess as S,re,time,sys
import analyse as A
D=os.environ['XDG_RUNTIME_DIR']+'/systemd/user'; os.makedirs(D,exist_ok=True)
P='rlimcheck-'
sc=lambda *a:S.run(['systemctl','--user',*a],capture_output=True,text=True).stdout
made=[]
def put(n,t): p=f'{D}/{P}{n}.service'; open(p,'w').write(t); made.append(p)
want=('Restart','StartLimit')
def stub(text):
    s={'Unit':[],'Service':[]};sec=None
    for l in re.sub(r'\\\n','  ',text).split('\n'):
        m=re.fullmatch(r'\s*\[(.+)\]\s*',l)
        if m: sec=m[1]; continue
        if sec in s and l.strip().startswith(want) and not l.strip().startswith(('RestartForce','RestartPrevent')): s[sec].append(l)
    return '[Unit]\n'+'\n'.join(s['Unit'])+'\n[Service]\nExecStart=/bin/false\n'+'\n'.join(s['Service'])+'\n'
try:
    st={}
    for r in A.rows():
        if r['o'].get('Restart') in('always','on-failure'): st.setdefault(stub(r['text']),[]).append(r)
    L=list(st.items())
    for i,(t,_) in enumerate(L): put(f'c{i}',t)
    T={'default,dies at once':('',0),'RestartSec=1,at once':('RestartSec=1',0),'RestartSec=1.5,at once':('RestartSec=1.5',0),'RestartSec=2,at once':('RestartSec=2',0),
       'RestartSec=5,at once':('RestartSec=5',0),'default,lives 1 s':('',1),'default,lives 2 s':('',2),'default,lives 3 s':('',3)}
    for i,(c,run) in enumerate(T.values()): put(f't{i}',f'[Service]\nRestart=on-failure\n{c}\nExecStart=/bin/sh -c "sleep {run}; exit 1"\n')
    sc('daemon-reload'); bad=0;n=0
    for i,(t,rs) in enumerate(L):
        o=dict(l.split('=',1) for l in sc('show',f'{P}c{i}','-p','RestartUSec,StartLimitIntervalUSec,StartLimitBurst,Restart,LoadState').split())if 0 else dict(l.split('=',1) for l in sc('show',f'{P}c{i}','-p','RestartUSec,StartLimitIntervalUSec,StartLimitBurst,Restart').strip().split('\n'))
        got=(A.span(o['RestartUSec']) if o['RestartUSec']!='0' else 0,A.span(o['StartLimitIntervalUSec']) if o['StartLimitIntervalUSec']!='0' else 0,int(o['StartLimitBurst']))
        mine=A.model(rs[0]['o']); n+=len(rs)
        if any(abs(a-b)>1e-6 for a,b in zip(got,mine)) or o['Restart']!=rs[0]['o']['Restart']: bad+=len(rs); print('MISMATCH',rs[0]['unit'],got,mine,o)
    print(f'{len(L)} distinct configs, {n} service files, {bad} read differently by systemd')
    t0=time.time(); S.run(['systemctl','--user','start','--no-block']+[f'{P}t{i}' for i in range(len(T))]); time.sleep(45)
    print('after %.0f s:'%(time.time()-t0))
    for i,k in enumerate(T):
        print(f'  {k:26}',sc('show',f'{P}t{i}','-p','ActiveState,Result,NRestarts').split())
finally:
    names=[os.path.basename(p) for p in made]; S.run(['systemctl','--user','stop']+[x for x in names if '-t' in x])
    for p in made: os.remove(p)
    S.run(['systemctl','--user','reset-failed',P+'*']); sc('daemon-reload')
