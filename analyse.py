"""Read units/*.json, work out for each service whether systemd's start limit can stop an instant crash loop."""
import json,glob,re,sys,os,csv
from collections import Counter,defaultdict
U={'us':1e-6,'usec':1e-6,'µs':1e-6,'ms':1e-3,'msec':1e-3,'':1,'s':1,'sec':1,'second':1,'seconds':1,'m':60,'min':60,'minute':60,'minutes':60,
   'h':3600,'hr':3600,'hour':3600,'hours':3600,'d':86400,'day':86400,'days':86400,'w':604800,'week':604800,'weeks':604800}
def span(v):
    v=v.strip()
    if v=='infinity': return float('inf')
    if not re.fullmatch(r'(\s*\d+(\.\d+)?\s*[a-zµ]*)+',v): raise ValueError(v)
    return sum(float(a)*U[u] for a,u in re.findall(r'(\d+(?:\.\d+)?)\s*([a-zµ]*)',v))
KEYS={('Service','Restart'),('Service','RestartSec'),('Service','RestartSteps'),('Service','RestartMaxDelaySec'),('Service','Type'),
 ('Unit','StartLimitIntervalSec'),('Unit','StartLimitInterval'),('Unit','StartLimitBurst'),('Unit','StartLimitAction'),
 ('Service','StartLimitInterval'),('Service','StartLimitBurst')}
def parse(t):
    sec=None;out={};bad=[]
    t=re.sub(r'\\\n','  ',t)
    for l in t.split('\n'):
        l=l.strip()
        if not l or l[0] in '#;': continue
        m=re.fullmatch(r'\[(.+)\]',l)
        if m: sec=m[1]; continue
        if '=' not in l: continue
        k,v=(x.strip() for x in l.split('=',1))
        if (sec,k) in KEYS: out[k.replace('StartLimitIntervalSec','StartLimitInterval')]=v
        elif k.startswith('StartLimit') or k.startswith('Restart') and k not in('RestartForceExitStatus','RestartPreventExitStatus','RestartMode','RestartKillSignal'): bad.append((sec,k,v))
    return out,bad
def model(o):
    rs=span(o['RestartSec']) if o.get('RestartSec') else .1
    iv=span(o['StartLimitInterval']) if o.get('StartLimitInterval') else 10.
    b=int(o['StartLimitBurst']) if o.get('StartLimitBurst') else 5
    return rs,iv,b
def rows():
    for f in sorted(glob.glob(os.path.dirname(os.path.abspath(__file__))+'/data/units/*.json')):
        d=json.load(open(f))
        for n,t in d['files'].items():
            if isinstance(t,dict): continue
            o,bad=parse(t)
            yield dict(pkg=d['pkg'],src=d['src'],unit=n,o=o,bad=bad,scope=n.split('/')[-2],text=t)
def total(rs,o,b):
    st=int(o.get('RestartSteps') or 0); mx=span(o['RestartMaxDelaySec']) if o.get('RestartMaxDelaySec') else None
    if not st or not mx or mx==float('inf') or mx<=rs: return b*rs
    return sum(rs*(mx/rs)**(min(i,st)/st) for i in range(b))
if __name__=='__main__':
    allr=list(rows()); print('service files',len(allr),'packages',len({r['pkg'] for r in allr}))
    print('Restart=',Counter(r['o'].get('Restart') or 'no' for r in allr).most_common())
    R=[r for r in allr if r['o'].get('Restart') in('always','on-failure')]
    for r in R:
        r['rs'],r['iv'],r['b']=model(r['o']); r['give']=total(r['rs'],r['o'],r['b'])
        off=r['iv']==0 or r['b']==0
        r['cls']='off' if off else 'unreachable' if r['give']>=r['iv'] else 'reachable'
        r['head']=(r['iv']-r['give'])/r['b'] if r['cls']=='reachable' else None   # longest life that is still stopped; give includes RestartSteps growth
    def rep(R,name):
        n=len(R);c=Counter(r['cls'] for r in R); print(f'\n{name}: {n}',{k:f'{v} ({100*v/n:.1f}%)' for k,v in c.items()}, 'never %.1f%%'%(100*(c['off']+c['unreachable'])/n))
        g=[r['give'] for r in R if r['cls']=='reachable']
        print(' give up <=0.5 s:',sum(x<=.5001 for x in g),' <=1:',sum(x<=1 for x in g),' <=10:',sum(x<=10 for x in g),' >60:',sum(x>60 for x in g),' of',len(g))
        h=[r['head'] for r in R if r['cls']=='reachable']; print(' headroom <2 s (crash after 2 s loops forever):',sum(x<=2 for x in h),' >10 s:',sum(x>10 for x in h))
    rep(R,'all service files')
    for s in('system','user'): rep([r for r in R if r['scope']==s],s)
    by=defaultdict(list)
    for r in R: by[r['src']].append(r)
    w=Counter()
    for v in by.values():
        for r in v: w[r['cls']]+=1/len(v)
    print('\none vote per source',len(by),{k:f'{100*v/len(by):.1f}%' for k,v in w.items()})
    print('\nRestartSec',Counter(r['o'].get('RestartSec') or 'default' for r in R).most_common(14))
    touched=[r for r in R if {'StartLimitInterval','StartLimitBurst'}&set(r['o'])]; print('set a start limit themselves:',len(touched),Counter(r['cls'] for r in touched))
    nz=[r for r in touched if r['cls']=='unreachable']; print('\nset a limit that cannot fire:'); [print('  ',r['pkg'],r['unit'].split('/')[-1],{k:v for k,v in r['o'].items() if k!='Type'}) for r in nz]
    print('\nignored keys (wrong section/name):'); [print('  ',r['pkg'],r['unit'].split('/')[-1],r['bad']) for r in allr if r['bad']]
    json.dump([{k:v for k,v in r.items() if k!='text'} for r in R],open(os.path.dirname(os.path.abspath(__file__))+'/data/result.json','w'))
    NAME={'reachable':'can stop','unreachable':'never stops','off':'limit off'}
    with open(os.path.dirname(os.path.abspath(__file__))+'/services.csv','w',newline='') as f:
        w=csv.writer(f,lineterminator='\n'); w.writerow('package source file scope restart restart_sec restart_steps restart_max_delay_sec limit_interval_s limit_burst sets_own_limit total_wait_s class longest_life_still_stopped_s'.split())
        for r in R:
            o=r['o']; w.writerow([r['pkg'],r['src'],r['unit'],r['scope'],o['Restart'],r['rs'],o.get('RestartSteps',''),span(o['RestartMaxDelaySec']) if o.get('RestartMaxDelaySec') else '',
                r['iv'],r['b'],'yes' if {'StartLimitInterval','StartLimitBurst'}&set(o) else 'no',round(r['give'],3),NAME[r['cls']],'' if r['head'] is None else round(r['head'],3)])
