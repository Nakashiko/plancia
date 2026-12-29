"""Prove dello scambio con telefono e PC: uso prova_scambio.py <plancia-pc> [--grande]. Console finta con un disco montato davvero (unshare). --grande scrive 4,2 GB veri."""
import atexit,hashlib,http.client,io,json,os,pathlib,re,socket,subprocess,sys,tempfile,threading,time,urllib.parse,zipfile
if os.environ.get('DENTRO')!='1': sys.exit(subprocess.call(['unshare','-Urm',sys.executable,__file__,*sys.argv[1:]],env={**os.environ,'DENTRO':'1'}))
B=sys.argv[1]; os.environ.update(ASAN_OPTIONS='detect_leaks=1:quarantine_size_mb=8',UBSAN_OPTIONS='halt_on_error=1'); esiti=[]; PORTA=9331
def ok(n,c,d=''): esiti.append(bool(c)); print('ok  ' if c else 'NO  ',n,'' if c else repr(d)[:900],flush=True)
T=tempfile.TemporaryDirectory(dir=pathlib.Path.home(),ignore_cleanup_errors=True); R=pathlib.Path(T.name)/'casa'; D=R/'data'; U=R/'mnt/usb0'
def scrivi(p,b=b'x'): p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(b if isinstance(b,bytes) else b.encode())
U.mkdir(parents=True); subprocess.check_call(['mount','-t','tmpfs','-o','size=40m','x',str(U)])
scrivi(R/'user/app/PPSA91001/mount.lnk','/user/data/homebrew/Alfa/'); scrivi(R/'user/appmeta/PPSA91001/param.json','{}'); scrivi(D/'homebrew/Alfa/eboot.bin',b'a'*5000); scrivi(D/'pldmgr/conf','servizio'); scrivi(D/'plancia/icona','servizio')
scrivi(R/'system/priv/lib.sprx','sony'); scrivi(R/'user/home/1000/prova','salvataggio'); caso=os.urandom(3_000_000); scrivi(D/'doc/grande.bin',caso); scrivi(D/'doc/sotto/città "à" è.txt','ciao'); scrivi(D/'doc/vuoto.txt',b''); (D/'doc/cartella vuota').mkdir(); scrivi(D/'doc/altro.txt','no'); os.utime(D/'doc/grande.bin',(1.6e9,1.6e9)); os.symlink(R/'system',D/'scappa'); scrivi(D/'conlink/a'); os.symlink('/etc/passwd',D/'conlink/passwd')
ARRIVO=D/'plancia/arrivo'
class C:
    def __init__(s,*a):
        s.p=subprocess.Popen([B,'--radice',str(R),'--porta',str(PORTA),'--totale','900000000000','--libero','300000000000',*a],stdout=subprocess.PIPE,stderr=subprocess.PIPE); atexit.register(s.p.kill); s.k=''
        for _ in range(200):
            try:
                if s.http('GET','/api/console')[0]==200: break
            except OSError: pass
            time.sleep(.05)
    def http(s,m,v,b=None,h={},grezzo=0):
        c=http.client.HTTPConnection('127.0.0.1',PORTA,timeout=40); c.request(m,v,b,h); r=c.getresponse(); d=r.read(); c.close()
        if grezzo: return r.status,d,dict(r.getheaders())
        try: return r.status,json.loads(d)
        except ValueError: return r.status,d
    def __call__(s,verbo,h=None,**k): return s.http('POST','/api/file/'+verbo,'&'.join(f'{a}={urllib.parse.quote(str(b),safe="")}' for a,b in k.items()),h if h is not None else {'X-Plancia':'1','X-Chiave':s.k})
    def pezzo(s,id,da,b,**h): return s.http('POST','/api/file/pezzo',b,{'X-Plancia':'1','X-Chiave':s.k,'X-Invio':id,'X-Da':str(da),**h})
    def manda(s,via,voci,pz=1<<20,**k): # voci: {percorso: byte, 'cartella/': None}
        r=s('invia',via=via,nomi='\n'.join(dict.fromkeys(v.split('/')[0] for v in voci)),b=sum(len(b or b'') for b in voci.values()),f=sum(b is not None for b in voci.values()),**k)
        if r[0]!=200: return r
        id=r[1]['id']
        for v,b in voci.items():
            a=s('apri',id=id,file=v,b=len(b or b''),t=1_500_000_000)
            if a[0]!=200: s('annulla',id=id); return a
            da=a[1]['da']
            while b and da<len(b):
                a=s.pezzo(id,da,b[da:da+pz])
                if a[0]!=200: s('annulla',id=id); return a
                da=a[1]['da']
        return s('consegna',id=id)
    def chiudi(s):
        s.http('POST','/api/chiudi',None,{'X-Plancia':'1'}); o,e=s.p.communicate(timeout=40); return s.p.returncode==0 and b'Sanitizer' not in e and b'runtime error' not in e,e.decode()[-1800:]
def foto(): return {str(p):(p.read_bytes() if p.is_file() and not p.is_symlink() and p.stat().st_size<9e6 else None) for p in sorted(R.rglob('*'))}
q=C(); prima=foto()
# --- invio
r=q.manda('/data/doc',{'foto è.jpg':caso[:2_500_001]}); f=D/'doc/foto è.jpg'; ok('invia un file a pezzi: arriva uguale, con la sua data, e la cartella d\'appoggio sparisce',r==(200,{'fatto':'/data/doc/foto è.jpg','n':1}) and f.read_bytes()==caso[:2_500_001] and int(f.stat().st_mtime)==1_500_000_000 and f.stat().st_mode&0o777==0o777 and not ARRIVO.exists(),r)
r=q.manda('/mnt/usb0',{'Gioco/':None,'Gioco/a/b/uno.bin':b'1'*70000,'Gioco/vuota/':None,'Gioco/zero':b'','due.txt':b'22'}); ok('invia una cartella intera e un file insieme, con cartelle e file vuoti',r[0]==200 and r[1]['n']==2 and (U/'Gioco/a/b/uno.bin').read_bytes()==b'1'*70000 and (U/'Gioco/vuota').is_dir() and (U/'Gioco/zero').stat().st_size==0 and (U/'due.txt').read_bytes()==b'22' and not (U/'.plancia-arrivo').exists(),r)
r=q.manda('/mnt/usb0',{'due.txt':b'33'}); ok('esiste già: chiede, e non tocca quello vecchio',r==(409,{'errore':'esiste','voce':'due.txt'}) and (U/'due.txt').read_bytes()==b'22',r); r=q.manda('/mnt/usb0',{'due.txt':b'33'},doppio=1); ok('tenerli entrambi',r[1].get('fatto')=='/mnt/usb0/due 2.txt' and (U/'due 2.txt').read_bytes()==b'33' and (U/'due.txt').read_bytes()==b'22',r)
i=q('invia',via='/data/doc',nomi='lungo.bin',b=3_000_000,f=1)[1]['id']; q('apri',id=i,file='lungo.bin',b=3_000_000); q.pezzo(i,0,caso[:1_000_000]); V={v['n'] for v in q('elenco',via='/data/doc')[1]['voci']}; ok('finché non è arrivato tutto, al suo posto non c\'è niente',not (D/'doc/lungo.bin').exists() and 'lungo.bin' not in V and (ARRIVO/'lungo.bin').stat().st_size==1_000_000,V)
ok('mentre arriva un file gli altri lavori aspettano',[q('copia',via='/data/doc/altro.txt',a='/data')[1],q('cartella',via='/data',a='z')[1],q('invia',via='/data',nomi='z',b=1,f=1)[1]]==[{'errore':'occupato'}]*3)
ok('non si consegna una cosa a metà',q('consegna',id=i)==(409,{'errore':'cambiato'}))
s=socket.create_connection(('127.0.0.1',PORTA)); s.sendall(f'POST /api/file/pezzo HTTP/1.1\r\nHost: 127.0.0.1\r\nX-Plancia: 1\r\nX-Invio: {i}\r\nX-Da: 1000000\r\nContent-Length: 2000000\r\n\r\n'.encode()+caso[1_000_000:1_400_000]); time.sleep(.4); s.close(); time.sleep(.3)
r=q('apri',id=i,file='lungo.bin',b=3_000_000); ok('la rete cade a metà di un pezzo: dice da dove riprendere',r==(200,{'da':1_400_000}),r); r=q.pezzo(i,1_000_000,b'z'*10); ok('un pezzo fuori posto è rifiutato e dice dove siamo',r==(409,{'errore':'dove','da':1_400_000}),r)
s=socket.create_connection(('127.0.0.1',PORTA)); s.sendall(f'POST /api/file/pezzo HTTP/1.1\r\nHost: 127.0.0.1\r\nX-Plancia: 1\r\nX-Invio: {i}\r\nX-Da: 1400000\r\nContent-Length: 1600000\r\n\r\n'.encode()+caso[1_400_000:1_500_000]); time.sleep(.3); t0=time.time(); r=q('apri',id=i,file='lungo.bin',b=3_000_000); ok('una connessione rimasta appesa non blocca la ripresa',r==(200,{'da':1_500_000}) and time.time()-t0<4,(r,time.time()-t0)); s.close()
r=q.pezzo(i,1_500_000,caso[1_500_000:]),q('consegna',id=i); ok('ripreso: il file è identico',r[1][0]==200 and (D/'doc/lungo.bin').read_bytes()==caso,r)
i=q('invia',via='/data/doc',nomi='mai.bin',b=100,f=1)[1]['id']; q('apri',id=i,file='mai.bin',b=100); q.pezzo(i,0,b'm'*50); r=q('annulla',id=i); ok('annullato: non resta niente, e si può ricominciare',r[0]==200 and not ARRIVO.exists() and not (D/'doc/mai.bin').exists() and q('apri',id=i,file='mai.bin',b=100)[0]==410 and q('cartella',via='/data',a='libera')[0]==200,r)
i=q('invia',via='/data/doc',nomi='x\ny',b=2,f=2)[1]['id']
for n in 'xy': q('apri',id=i,file=n,b=1); q.pezzo(i,0,b'n')
scrivi(D/'doc/y','arrivato prima'); r=q('consegna',id=i); ok('uno dei nomi è stato preso nel frattempo: non mette niente e non sovrascrive',r[1]=={'errore':'esiste'} and not (D/'doc/x').exists() and (D/'doc/y').read_text()=='arrivato prima',r); q('annulla',id=i)
base=foto(); no=[]
for via in('/system','/user/home/1000','/data/pldmgr','/data/plancia','/data/scappa','/data/scappa/priv','/data/doc/altro.txt','/data/../system','/mnt/usb1','','/mnt','/data/nonce'):
    r=q('invia',via=via,nomi='a',b=1,f=1)
    if r[0]!=409: no.append((via,r))
ok('non invia nel sistema, nei programmi di servizio, per collegamento o fuori',not no,no)
r=[q('invia',via='/data',nomi=n,b=1,f=1)[1].get('errore') for n in('..','a/b','a:b','.','a\nA','x'*201,'pldmgr','doc','a\n\nb','')]; ok('nomi truccati: rifiutati',r==['nome']*4+['percorso','nome','protetto','esiste','nome','percorso'],r)
r=[q('invia',via='/data',nomi='a',b=b,f=f)[0] for b,f in((-1,1),('x',1),('1e9',1),(1,-1),(1,'')) ]; ok('misure senza senso: rifiutate',r==[400]*5,r); r=q('invia',via='/mnt/usb0',nomi='a',b=60_000_000_000_000,f=1); ok('non ci sta: lo dice prima di cominciare',r[1]=={'errore':'spazio'},r)
i=q('invia',via='/data/doc',nomi='c',b=10,f=1)[1]['id']; r=[q('apri',id=i,file=f,b=1)[1].get('errore') for f in('altro','c/../../fuori','../c','/c','c//d','c/..','','c/'+'d/'*70+'e','c\\d')]; r2=q('apri',id=i,file='c',b=11); ok('dentro l\'invio non si esce dalla cartella e non si supera quanto detto',r==['percorso','nome','nome','nome','nome','nome','percorso','profondo','nome'] and r2[1]=={'errore':'cambiato'},(r,r2)); q('annulla',id=i)
i=q('invia',via='/data/doc',nomi='c',b=10,f=1)[1]['id']; q('apri',id=i,file='c',b=10); r=[q.pezzo(i,0,b'x'*11)[0],q.pezzo(i,-5,b'x')[0],q.pezzo(i,5,b'x')[0],q.pezzo('0'*32,0,b'x')[0],q.pezzo(i,0,b'')[0]]; ok('pezzi troppo lunghi o fuori posto: rifiutati',r==[409,409,409,410,409],r); q('annulla',id=i)
ok('dopo tutti i rifiuti non è cambiato niente',foto()==base,set(foto())^set(base))
os.truncate(U/'due.txt',0); scrivi(U/'pieno',b'p'*30_000_000); r=q.manda('/mnt/usb0',{'grosso':b'g'*20_000_000},4<<20); ok('il disco si riempie davvero a metà: lo dice, e pulisce',r[1]=={'errore':'spazio'} and not (U/'grosso').exists() and not (U/'.plancia-arrivo').exists(),r); os.unlink(U/'pieno')
def rss(): return int(re.search(r'VmHWM:\s+(\d+)',pathlib.Path(f'/proc/{q.p.pid}/status').read_text())[1])//1024
a=rss(); r=q.manda('/data/doc',{'peso.bin':bytes(160<<20)},32<<20); b=rss(); ok('160 MB inviati senza tenerli in memoria',r[0]==200 and b-a<45,(r,a,b)); os.unlink(D/'doc/peso.bin')
# --- scarico
def pr(**k): return q('scarica',**k)
r=pr(via='/data/doc/grande.bin'); g=q.http('GET','/scarica/'+r[1]['biglietto'],grezzo=1); ok('scarica un file: uguale, col suo nome',r[1]['b']==3_000_000 and g[0]==200 and g[1]==caso and 'filename="grande.bin"' in g[2]['Content-Disposition'] and g[2]['Accept-Ranges']=='bytes' and 'sandbox' in g[2]['Content-Security-Policy'],(r,g[0],g[2]))
u='/scarica/'+r[1]['biglietto']; R1=lambda x,**h:q.http('GET',u,None,{'Range':x,**h},grezzo=1); z=[R1('bytes=10-19'),R1('bytes=2999990-'),R1('bytes=-5'),R1('bytes=5-99999999')]; ok('si può riprendere da metà',[x[0] for x in z]==[206]*4 and [x[1] for x in z]==[caso[10:20],caso[-10:],caso[-5:],caso[5:]] and z[0][2]['Content-Range']=='bytes 10-19/3000000',[(x[0],len(x[1]),x[2].get('Content-Range')) for x in z])
z=[R1('bytes=3000000-')[0],R1('bytes=0-1,5-6')[0],R1('bytes=10-19',**{'If-Range':'"altro"'})[0],R1('bytes=10-19',**{'If-Range':g[2]['ETag']})[0],q.http('HEAD',u,grezzo=1)[1:2]]; ok('richieste strane: fuori misura 416, le altre il file intero',z==[416,200,200,206,(b'',)],z)
r=pr(via='/data/doc/sotto/città "à" è.txt'); g=q.http('GET','/scarica/'+r[1]['biglietto'],grezzo=1); h=g[2]['Content-Disposition']; ok('nomi con accenti e virgolette: la testata resta sana',g[1]==b'ciao' and "filename*=UTF-8''citt%C3%A0%20%22%C3%A0%22%20%C3%A8.txt" in h and h.count('"')==2,h)
def zippa(r): g=q.http('GET','/scarica/'+r[1]['biglietto'],grezzo=1); z=zipfile.ZipFile(io.BytesIO(g[1])); return g,z
r=pr(via='/data/doc'); g,z=zippa(r); n=set(z.namelist()); i=z.getinfo('doc/grande.bin'); ok('una cartella diventa uno zip giusto, della misura annunciata',r[1]['nome']=='doc.zip' and len(g[1])==r[1]['b']==int(g[2]['Content-Length']) and z.testzip() is None and {'doc/','doc/grande.bin','doc/sotto/città "à" è.txt','doc/cartella vuota/','doc/vuoto.txt'}<=n and z.read('doc/grande.bin')==caso and i.date_time[0]==2020,(r,n))
r=pr(via='/data/doc',nomi='grande.bin\nsotto'); g,z=zippa(r); ok('più voci scelte: solo quelle, senza la cartella davanti',sorted(z.namelist())==['grande.bin','sotto/','sotto/città "à" è.txt'] and z.read('grande.bin')==caso and z.testzip() is None,z.namelist())
p=pathlib.Path(T.name)/'z.zip'; p.write_bytes(g[1]); x=subprocess.run([sys.executable,'-c','import sys,shutil;shutil.unpack_archive(sys.argv[1],sys.argv[2])',str(p),T.name+'/fuori']); u2=subprocess.run(['sh','-c',f'if command -v unzip >/dev/null; then unzip -tq "{p}" || exit 1; fi; if command -v bsdtar >/dev/null; then bsdtar -tf - < "{p}" >/dev/null || exit 1; fi'],capture_output=True,text=True); ok('lo aprono anche altri programmi',x.returncode==0 and u2.returncode==0,(u2.stdout,u2.stderr))
no=[(v,r) for v in('/system/priv/lib.sprx','/user/home/1000/prova','/user/home','/data','/mnt/usb0','/data/scappa','/data/scappa/priv/lib.sprx','/data/../user/home/1000/prova','/data/manca','','/data/conlink') if (r:=pr(via=v))[0]!=409]; ok('non si scaricano sistema, salvataggi, dischi interi o collegamenti',not no,no); r=[pr(via='/data/doc',nomi=n)[0] for n in('../pldmgr','sotto/x','..','','\n')]; ok('nomi truccati nello scarico: rifiutati',r==[409]*5,r)
ok('biglietti inventati: niente',[q.http('GET','/scarica/'+x)[0] for x in('','0'*32,'../data/doc/altro.txt','a')]==[404]*4); r=pr(via='/data/doc/altro.txt'); os.unlink(D/'doc/altro.txt'); os.symlink(R/'system/priv/lib.sprx',D/'doc/altro.txt'); ok('se dopo diventa un collegamento, il biglietto non lo segue',q.http('GET','/scarica/'+r[1]['biglietto'])[0]==404); os.unlink(D/'doc/altro.txt')
with open(D/'doc/enorme.bin','wb') as f: f.truncate((4<<30)+300_000_000); f.seek((4<<30)+100); f.write(b'oltre i quattro giga')
r=pr(via='/data/doc/enorme.bin'); g=q.http('GET','/scarica/'+r[1]['biglietto'],None,{'Range':f'bytes={(4<<30)+100}-{(4<<30)+119}'},grezzo=1); ok('file oltre 4 GB: misura e ripresa giuste',r[1]['b']==(4<<30)+300_000_000 and g[1]==b'oltre i quattro giga',(r,g[0],g[2]))
r=pr(via='/data/doc',nomi='enorme.bin\ngrande.bin'); c=http.client.HTTPConnection('127.0.0.1',PORTA,timeout=40); c.request('GET','/scarica/'+r[1]['biglietto']); w=c.getresponse(); n=0; fo=pathlib.Path(T.name)/'g.zip'; vuoto=bytes(1<<20); t0=time.time()
with open(fo,'wb') as f:
    while (b:=w.read(1<<20)):
        if b==vuoto: f.seek(len(b),1)
        else: f.write(b)
        n+=len(b)
z=zipfile.ZipFile(fo); i={x.filename:x for x in z.infolist()}; ok(f'zip oltre 4 GB: misura, indice e contenuto giusti ({n/1e6/(time.time()-t0):.0f} MB/s)',n==r[1]['b'] and i['enorme.bin'].file_size==(4<<30)+300_000_000 and z.read('grande.bin')==caso and z.testzip() is None,(n,r,i)); fo.unlink()
c=http.client.HTTPConnection('127.0.0.1',PORTA,timeout=40); c.request('GET','/scarica/'+r[1]['biglietto']); w=c.getresponse(); w.read(1000); t0=time.time(); v=q.http('GET','/api/console')[0]; ok('durante uno scarico Plancia risponde',v==200 and time.time()-t0<1); i=q('invia',via='/data/doc',nomi='meta.bin',b=100,f=1)[1]['id']; q('apri',id=i,file='meta.bin',b=100); q.pezzo(i,0,b'm'*40)
t0=time.time(); r=q.chiudi(); ok('chiusa con un invio e uno scarico a metà: pulisce, memoria pulita',r[0] and not ARRIVO.exists() and not (D/'doc/meta.bin').exists() and time.time()-t0<15,(r,time.time()-t0)); c.close(); os.unlink(D/'doc/enorme.bin')
scrivi(ARRIVO/'resto/a','vecchio'); q=C('--lontano','1'); r=[q(v,via='/data/doc',id='0'*32,nomi='a',b=1,f=1)[0] for v in('invia','apri','consegna','annulla','scarica')]+[q.pezzo('0'*32,0,b'x')[0],q('invia',{},via='/data')[0],q.http('POST','/api/file/pezzo',b'x',{'X-Da':'0'})[0]]; ok('da fuori senza chiave: niente invio e niente scarico',r==[401]*6+[403]*2,r); q.chiudi()
q=C(); q('elenco',via='/data'); ok('i resti di un invio interrotto dalla corrente spariscono alla prima occhiata al disco',not ARRIVO.exists() and (D/'plancia/icona').read_text()=='servizio')
if '--grande' in sys.argv:
    n=(4<<30)+200_000_000; bl=os.urandom(32<<20); i=q('invia',via='/data/doc',nomi='g.bin',b=n,f=1)[1]['id']; q('apri',id=i,file='g.bin',b=n); da=0; H=hashlib.sha256(); t0=time.time()
    while da<n: p=bl[:min(len(bl),n-da)]; H.update(p); r=q.pezzo(i,da,p); da=r[1]['da']
    r=q('consegna',id=i); K=hashlib.sha256()
    with open(D/'doc/g.bin','rb') as f:
        while (b:=f.read(1<<24)): K.update(b)
    ok(f'invio oltre 4 GB identico ({n/1e6/(time.time()-t0):.0f} MB/s)',r[0]==200 and H.digest()==K.digest(),r); os.unlink(D/'doc/g.bin')
r=q.chiudi(); ok('memoria pulita',r[0],r[1]); ok('sistema, servizi, salvataggi e app intatti',all(foto()[k]==v for k,v in prima.items() if '/system/' in k or '/user/' in k or 'pldmgr' in k or 'Alfa' in k or k.endswith('icona')))
subprocess.call(['umount',str(U)]); print(sum(esiti),'su',len(esiti)); sys.exit(not(len(esiti)>=41 and all(esiti)))
