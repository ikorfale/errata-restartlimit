"""Download each .deb listed, check SHA256, keep only its service files. Usage: fetch.py list.tsv outdir"""
import sys,os,subprocess,hashlib,tempfile,json,urllib.request
from concurrent.futures import ThreadPoolExecutor
import tarfile
lst,out=sys.argv[1:3]
def one(r):
    p,size,fn,sha,src=r
    dst=f'{out}/{p}.json'
    if os.path.exists(dst): return 'have'
    for k in range(3):
        try:
            b=urllib.request.urlopen('https://deb.debian.org/debian/'+fn,timeout=120).read(); break
        except Exception as e: err=e
    else: return f'FAIL {p} {err}'
    if hashlib.sha256(b).hexdigest()!=sha: return f'SHA {p}'
    with tempfile.NamedTemporaryFile(suffix='.deb') as t:
        t.write(b); t.flush()
        q=subprocess.Popen(['dpkg-deb','--fsys-tarfile',t.name],stdout=subprocess.PIPE)
        res={}; 
        with tarfile.open(fileobj=q.stdout,mode='r|') as tf:
            for m in tf:
                n=m.name.lstrip('./')
                if n.endswith('.service') and '/systemd/' in '/'+n and n.split('/')[-2] in('system','user'):
                    res[n]=tf.extractfile(m).read().decode('utf8','replace') if m.isfile() else {'link':m.linkname}
        q.stdout.read(); q.wait()
    json.dump({'pkg':p,'src':src,'files':res},open(dst+'.t','w')); os.rename(dst+'.t',dst); return 'ok'
rows=[l.rstrip('\n').split('\t') for l in open(lst)]
os.makedirs(out,exist_ok=True)
from collections import Counter
c=Counter()
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(one,rows):
        c[r.split()[0]]+=1
        if r[0] in 'FS': print(r,flush=True)
print(dict(c))
