#!/bin/bash
# Il modulo può chiedere alla PS5 solo funzioni già usate da programmi che lì funzionano: una che manca basta a non farlo partire, senza messaggi.
cd "$(dirname "$0")"; f=$(readelf --dyn-syms -W ../out/plancia.elf | awk '/UND/&&$8{print $8}' | sort -u | LC_ALL=C sort | LC_ALL=C comm -23 - simboli_noti.txt)
[ -z "$f" ] && echo "ok   funzioni tutte note" || { echo "NO   mai viste sulla console: $f"; exit 1; }
# All'avvio si caricano solo le librerie che non si bloccano: una in più ha già fermato Plancia prima di partire (29/12, libSceAppInstUtil).
l=$(readelf -d ../out/plancia.elf | sed -n 's/.*NEEDED.*\[\(.*\)\]/\1/p' | grep -vxE 'libkernel_web.sprx|libSceLibcInternal.sprx|libSceNet.sprx' || true)
[ -z "$l" ] && echo "ok   librerie d'avvio solo quelle provate" || { echo "NO   libreria d'avvio mai provata: $l"; exit 1; }
# Il pezzo di avvio del kit deve conoscere il firmware: se no chiude il programma prima di main(), senza messaggi.
python3 -I - ../out/plancia.elf <<'P'
import sys,struct
b=open(sys.argv[1],'rb').read(); m=[]
for v in (0x12000000,0x13000000,0x14000000,0x14200000,0x14400000,0x14420000):
    if not any(op+struct.pack('<I',x) in b for op in (b'\x3d',b'\x81\xf9',b'\x81\xfa',b'\x81\xfb',b'\x81\xfe',b'\x81\xff') for x in (v,v-1)): m.append(f'{v>>24:x}.{v>>16&255:02x}')
print('NO   firmware non conosciuti: '+' '.join(m) if m else 'ok   firmware conosciuti fino a 14.42'); sys.exit(bool(m))
P
grep -aq 'plancia-version:[0-9]' ../out/plancia.elf && echo "ok   la versione è scritta nel file" || { echo "NO   la versione non è scritta nel file"; exit 1; }
