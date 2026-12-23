#!/bin/bash
# Build data/list.tsv: every Debian 13 main package (amd64 + all) that ships a systemd service file. About 60 MB of indexes.
set -e; mkdir -p data; cd data; B=https://deb.debian.org/debian/dists/trixie/main
for f in Contents-amd64 Contents-all; do curl -sSf -o $f.gz $B/$f.gz; done; curl -sSf -o Packages.xz $B/binary-amd64/Packages.xz
zcat Contents-*.gz | grep -E '^(usr/)?lib/systemd/(system|user)/[^/ ]+\.service\s' | awk '{print $NF}' | tr , '\n' | sed 's|.*/||' | sort -u > pk.txt
xzcat Packages.xz | python3 -c "
import sys
want=set(open('pk.txt').read().split())
with open('list.tsv','w') as o:
    for p in sys.stdin.read().split('\n\n'):
        d=dict(l.split(': ',1) for l in p.split('\n') if ': ' in l and l[0]!=' ')
        if d.get('Package') in want: o.write('\t'.join((d['Package'],d['Size'],d['Filename'],d['SHA256'],d.get('Source',d['Package']).split()[0]))+'\n')"
wc -l list.tsv
