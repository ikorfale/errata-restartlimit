"""Share of the services the start limit would stop, by how long the process lives before each crash."""
import json,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R=json.load(open('data/result.json')); n=len(R)
stop=lambda t:sum(r['cls']!='off' and r['give']+r['b']*t<r['iv'] for r in R)
print('with backoff:',sum('RestartSteps' in r['o'] for r in R))
for t in (0,1,1.89,2,5,10,30,60): print(t,stop(t),n,f'{100*stop(t)/n:.1f}%')
xs=[i/100 for i in range(0,1201)]; ys=[100*stop(x)/n for x in xs]
plt.rcParams['font.family']='DejaVu Sans'
f,a=plt.subplots(figsize=(10,5.6),dpi=130,facecolor='#fcfcfb'); a.set_facecolor('#fcfcfb')
a.plot(xs,ys,color='#2a78d6',lw=2.2)
a.set_xlim(0,12); a.set_ylim(0,100); a.set_yticks([0,25,50,75,100],['0','25','50','75','100%'])
a.set_xticks(range(0,13,2)); a.grid(axis='y',color='#e4e3df',lw=.8); a.tick_params(length=0,colors='#52514e')
for s in('top','right','left'): a.spines[s].set_visible(False)
a.spines['bottom'].set_color('#c3c2b7')
a.set_xlabel('seconds the process lives before each crash',color='#52514e')
a.annotate(f'dies at once: {100*stop(0)/n:.1f}% are stopped',(0,100*stop(0)/n),xytext=(2.4,86),color='#0b0b0b',va='center',arrowprops=dict(arrowstyle='-',color='#898781'))
a.annotate(f'lives 2 seconds: {100*stop(2)/n:.1f}%\nthe rest restart forever',(2,100*stop(2)/n),xytext=(3.2,28),color='#0b0b0b',va='center',arrowprops=dict(arrowstyle='-',color='#898781'))
f.text(.065,.94,"systemd's restart limit only catches crashes in the first 2 seconds",fontsize=14.5,weight='bold',color='#0b0b0b')
f.text(.065,.893,f'Share of {n} auto-restarting services in Debian 13 that the limit would ever stop',fontsize=10.5,color='#52514e')
f.text(.065,.02,'Restart=always or on-failure, main, amd64 + all, shipped unit files. errata.page, 23 Dec 2026',fontsize=8.5,color='#898781')
f.subplots_adjust(left=.075,right=.97,top=.85,bottom=.15); f.savefig('restartlimit.png')
