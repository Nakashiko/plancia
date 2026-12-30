"""Prove di ricerca e anteprime: uso prova_guarda.py <plancia-pc>. Dischi montati davvero (unshare), così "un altro disco" è vero."""
import atexit,http.client,json,os,pathlib,subprocess,sys,tempfile,threading,time,urllib.parse
if os.environ.get('DENTRO')!='1': sys.exit(subprocess.call(['unshare','-Urm',sys.executable,__file__,*sys.argv[1:]],env={**os.environ,'DENTRO':'1'}))
B=sys.argv[1]; os.environ.update(ASAN_OPTIONS='detect_leaks=1',UBSAN_OPTIONS='halt_on_error=1'); esiti=[]
def ok(n,c,d=''): esiti.append(bool(c)); print('ok  ' if c else 'NO  ',n,'' if c else repr(d)[:900],flush=True)
T=tempfile.TemporaryDirectory(dir=pathlib.Path.home(),ignore_cleanup_errors=True); R=pathlib.Path(T.name)/'casa'; D=R/'data'; U=R/'mnt/usb0'
def scrivi(p,b=b'x'): p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(b if isinstance(b,bytes) else b.encode())
def monta(p,mb): p.mkdir(parents=True,exist_ok=True); subprocess.check_call(['mount','-t','tmpfs','-o',f'size={mb}m','x',str(p)])
monta(U,40); (R/'mnt/usb1').mkdir()
PNG=b'\x89PNG\r\n\x1a\n'+os.urandom(900_000); JPG=b'\xff\xd8\xff\xe0'+b'j'*50; GIF=b'GIF89a'+b'g'*50; WEB=b'RIFF\0\0\0\0WEBPVP8 '+b'w'*50; BMP=b'BM'+b'b'*50
scrivi(R/'user/app/PPSA91001/mount.lnk','/user/data/homebrew/Alfa/'); scrivi(R/'user/appmeta/PPSA91001/param.json',json.dumps({'localizedParameters':{'defaultLanguage':'en-US','en-US':{'titleName':'Gioco 1'}}}))
scrivi(D/'homebrew/Alfa/config.ini','[a]\nb=1\n'); scrivi(D/'homebrew/Alfa/dati/Config Vecchia.INI','x'); scrivi(D/'a/b/c/d/città à è.txt','ciao è\n'); scrivi(D/'a/CITTA grande.log','x'); scrivi(D/'a/cittadina/altro.txt','y'); scrivi(U/'viaggi/Citta usb.png',PNG)
(D/'a'/'citta\u0300 mac.txt').write_text('m'); scrivi(D/'pldmgr/citta.conf','servizio'); scrivi(R/'user/home/1000/savedata/citta.bin','salvataggio'); scrivi(R/'user/home/1000/nota.txt','privata'); scrivi(R/'system/priv/citta.sprx','sony'); scrivi(R/'system/priv/foto.png',PNG)
os.symlink(R/'system/priv',D/'scappa'); os.symlink(R/'user/home/1000/nota.txt',D/'a/collegamento citta.txt'); monta(D/'montata',5); scrivi(D/'montata/citta nascosta','z'); scrivi(D/'plancia/x','x'); scrivi(U/'.plancia-copia/citta a meta.txt','x'); os.mkfifo(D/'a/tubo.txt')
os.mkdir(os.fsencode(str(D))+b'/citta\xff'); scrivi(D/'f/uno.png',PNG); scrivi(D/'f/uno.jpg',JPG); scrivi(D/'f/uno.gif',GIF); scrivi(D/'f/uno.webp',WEB); scrivi(D/'f/uno.bmp',BMP); scrivi(D/'f/finta.png','<html><script>alert(1)</script>'*3); scrivi(D/'f/pagina.svg','<svg xmlns="http://www.w3.org/2000/svg"/>'); scrivi(D/'f/corta.png',b'\x89PN'); scrivi(D/'f/zero.png',b'')
with open(D/'f/enorme.png','wb') as f: f.write(PNG); f.truncate((24<<20)+1)
righe=''.join(f'riga {i:06} è\n' for i in range(20000)); scrivi(D/'t/lungo.log',righe); scrivi(D/'t/vuoto.txt',b''); scrivi(D/'t/latino.txt','perché no\r\ncittà'.encode('latin-1')); scrivi(D/'t/bom.txt',b'\xef\xbb\xbfciao'); scrivi(D/'t/sedici.txt','ciao è 🎮\r\nfine'.encode('utf-16')); scrivi(D/'t/sedicib.txt',b'\xfe\xff'+'ciao è 🎮'.encode('utf-16-be')); scrivi(D/'t/bin.txt',b'abc\0\1\2'*100); scrivi(D/'t/riga.txt','è'*100_000); scrivi(D/'t/zeri dopo.txt',b'a'*5000+b'\0\0'+b'b'*10); lungo16=''.join(f'r{i}🎮\n' for i in range(20000)); scrivi(D/'t/lungo16.txt',lungo16.encode('utf-16')); scrivi(D/'t/tag.txt','</script><b>"\\\x1b[31m')
class C:
    def __init__(s,porta,*a):
        s.p=subprocess.Popen([B,'--radice',str(R),'--porta',str(porta),*a],stdout=subprocess.PIPE,stderr=subprocess.PIPE); atexit.register(s.p.kill); s.porta=porta; s.k=''
        for _ in range(200):
            try:
                j=s.http('GET','/api/console')
                if j[0]==200 and not j[1]['misura']: break
            except OSError: pass
            time.sleep(.05)
    def http(s,m,v,b=None,h={}):
        c=http.client.HTTPConnection('127.0.0.1',s.porta,timeout=20); c.request(m,v,b,h); r=c.getresponse(); d=r.read(); s.tipo=r.getheader('Content-Type'); s.teste=dict(r.getheaders()); c.close()
        try: return r.status,json.loads(d)
        except ValueError: return r.status,d
    def __call__(s,verbo,h=None,**k): return s.http('POST','/api/file/'+verbo,'&'.join(f'{a}={urllib.parse.quote(str(b),safe="")}' for a,b in k.items()),h if h is not None else {'X-Plancia':'1','X-Chiave':s.k})
    def trova(s,q,via='/data',t=15):
        r=s('cerca',via=via,q=q)
        if r[0]!=202: return r
        n=r[1]['numero']; v=[]; f=time.time()+t
        while time.time()<f:
            c,j=s('cercando',numero=n,da=len(v))
            if c!=200: return c,j
            v+=j['voci']
            if j['fase']!=1: break
            time.sleep(.03)
        s.ultima=j; return j['fase'],{x['via']:x for x in v},len(v)
    def chiudi(s): s.http('POST','/api/chiudi',None,{'X-Plancia':'1'}); o,e=s.p.communicate(timeout=30); return s.p.returncode==0 and b'Sanitizer' not in e and b'runtime error' not in e,e.decode()[-1500:]
foto=lambda:{str(p):(os.lstat(p).st_size,os.lstat(p).st_mtime_ns) for p in sorted(R.rglob('*'))}
q=C(9381); prima=foto(); att={'/data/a/b/c/d/città à è.txt','/data/a/CITTA grande.log','/data/a/cittadina','/data/a/citta\u0300 mac.txt','/data/a/collegamento citta.txt','/data/pldmgr/citta.conf'}
r=q.trova('citta'); ok('cerca nelle sottocartelle: maiuscole e accenti non contano, e non entra in altri dischi o collegamenti',r[0]==2 and set(r[1])==att,r)
V=r[1]; ok('ogni trovato dice nome, tipo, peso, data e cosa non si tocca',V['/data/a/cittadina']['c']==1 and V['/data/a/cittadina']['b']==-1 and V['/data/a/collegamento citta.txt']['c']==2 and V['/data/a/CITTA grande.log']['b']==1 and V['/data/a/CITTA grande.log']['n']=='CITTA grande.log' and V['/data/a/CITTA grande.log']['t']>1e9 and V['/data/pldmgr/citta.conf']['k']=='sistema' and 'k' not in V['/data/a/cittadina'],V)
ok('scrivendo l\'accento trova lo stesso',set(q.trova('CITTÀ')[1])==att); ok('più parole: servono tutte, in qualunque ordine',set(q.trova('grande citta')[1])=={'/data/a/CITTA grande.log'}); ok('*.ini cerca la fine del nome',set(q.trova('*.ini')[1])=={'/data/homebrew/Alfa/config.ini','/data/homebrew/Alfa/dati/Config Vecchia.INI'})
r=q.trova('alfa'); ok('la cartella di un\'app dice di chi è',r[1]['/data/homebrew/Alfa']['k']=='installata' and r[1]['/data/homebrew/Alfa']['app']=='Gioco 1',r)
r=q.trova('citta',''); ok('da «Dischi» cerca in tutti i dischi su cui si scrive, senza le mie cartelle d\'appoggio',r[0]==2 and set(r[1])==att|{'/mnt/usb0/viaggi/Citta usb.png','/mnt/usb0/viaggi'}-{'/mnt/usb0/viaggi'},r); ok('parte dalla cartella chiesta',set(q.trova('citta','/data/a/b')[1])=={'/data/a/b/c/d/città à è.txt'}); ok('non trova niente: lo dice',q.trova('nonesiste')[:2]==(2,{}))
r=q.trova('citta','/system'); ok('nel sistema si cercano i nomi, solo da guardare',r[1]['/system/priv/citta.sprx']['k']=='sistema',r); ok('ricerche vuote rifiutate',[q('cerca',via='/data',q=x) for x in('','   ','***')]==[(400,{'errore':'vuota'})]*3 and q('cerca',via='/data')[0]==400 and q('cerca',via='/data',q='a'*400)[0]==400)
r=[q('cerca',via=v,q='a')[0] for v in('/','/etc','/data/../etc','/data/','/data/nonce','/mnt/usb1x','/data/a/CITTA grande.log','/data/scappa')]; ok('percorsi truccati, file e collegamenti: rifiutati',r==[403,403,403,403,404,404,404,404],r)
for i in range(700): scrivi(D/f'tanti/n{i//50}/molti {i}.dat')
r=q.trova('molti'); ok('si ferma a 500 e lo dice, senza doppioni',r[0]==3 and len(r[1])==r[2]==500,(r[0],r[2])); a=q('cerca',via='/data',q='citta')[1]['numero']; b=q('cerca',via='/data',q='uno')[1]['numero']; ok('una ricerca nuova chiude quella di prima',b>a and q('cercando',numero=a)==(410,{'errore':'scaduta'}) and q('cercando',numero=b)[0]==200)
[scrivi(D/f'folta/{i//200}/{j}') for i in range(200) for j in ('a','b')]
for i in range(150): (D/f'folta/k{i}').mkdir(); [os.close(os.open(D/f'folta/k{i}/{j}',os.O_CREAT|os.O_WRONLY)) for j in range(200)]
n=q('cerca',via='/data',q='mai')[1]['numero']; s=q('smetti',numero=n); time.sleep(.3); r=q('cercando',numero=n)[1]; ok('si ferma quando glielo dico',s[0]==200 and r['fase']==4 and r['viste']<30000,r); r=q.trova('citta'); ok('dopo uno stop si cerca di nuovo',r[0]==2 and len(r[1])==6,r)
t=[threading.Thread(target=lambda:[q.http('POST','/api/file/cerca','via=/data&q=citta',{'X-Plancia':'1'}) for _ in range(4)]) for _ in range(5)]; [x.start() for x in t]; [x.join() for x in t]; r=q.trova('citta'); ok('venti ricerche insieme non la confondono',len(r[1])==6,r)
# testi
L=lambda n,**k:q('leggi',via='/data/'+n,**k); r=L('a/b/c/d/città à è.txt'); ok('legge un testo',r==(200,{'b':8,'da':0,'fine':8,'testo':'ciao è\n'}),r)
t='';da=0;g=0
while True:
    r=L('t/lungo.log',da=da)[1]; t+=r['testo']; g+=1; assert r['da']==da and r['fine']>da and(r['testo'].endswith('\n')); da=r['fine']
    if da>=r['b']: break
ok('un testo lungo arriva a tratti interi, a fine riga, tutto e una volta sola',t==righe and g>4,(len(t),len(righe),g)); r=L('t/lungo.log',coda=1)[1]; ok('l\'ultimo tratto parte da una riga intera',r['fine']==r['b'] and righe.endswith(r['testo']) and r['testo'].startswith('riga ') and len(r['testo'])>50000,(r['da'],r['testo'][:40]))
r=[L('t/'+n)[1].get('testo') for n in('vuoto.txt','latino.txt','bom.txt','sedici.txt','sedicib.txt','tag.txt')]; ok('vuoto, vecchio alfabeto, UTF-16 e segni all\'inizio',r==['','perché no\r\ncittà','ciao','ciao è 🎮\r\nfine','ciao è 🎮','</script><b>"\\\x1b[31m'],r)
t='';da=0
while True:
    r=L('t/lungo16.txt',da=da)[1]; t+=r['testo']; assert r['fine']>da; da=r['fine']
    if da>=r['b']: break
ok('anche un UTF-16 lungo arriva intero',t==lungo16,(len(t),len(lungo16))); t='';da=0
while True:
    r=L('t/riga.txt',da=da)[1]; t+=r['testo']; assert r['fine']>da; da=r['fine']
    if da>=r['b']: break
ok('una riga senza fine non spezza le lettere',t=='è'*100_000,len(t)); ok('un file binario non si finge testo',L('t/bin.txt')==(409,{'errore':'non_testo'}) and L('t/zeri dopo.txt')[1]['testo']=='a'*5000+'  '+'b'*10); ok('oltre la fine: vuoto; punti di partenza storti: rifiutati',L('t/bom.txt',da=999)[1]['testo']=='' and [L('t/bom.txt',da=x)[0] for x in('-1','a','1'*17)]==[400]*3)
# immagini
I=lambda v:q.http('POST','/api/file/immagine','via='+urllib.parse.quote(v),{'X-Plancia':'1','X-Chiave':q.k}); r=[(I('/data/f/uno.'+e)[1]==b,q.tipo) for e,b in(('png',PNG),('jpg',JPG),('gif',GIF),('webp',WEB),('bmp',BMP))]; ok('le immagini arrivano uguali, col tipo giusto',r==[(True,'image/'+x) for x in('png','jpeg','gif','webp','bmp')],r)
ok('non lascia indovinare il tipo e non resta in memoria',q.teste['X-Content-Type-Options']=='nosniff' and q.teste['Cache-Control']=='no-store'); r=[I('/data/f/'+n) for n in('finta.png','pagina.svg','corta.png','zero.png','enorme.png')]; ok('quello che non è un\'immagine, o è troppo grande, non passa',r==[(409,{'errore':'non_foto'})]*4+[(409,{'errore':'foto_grande'})] and q.tipo.startswith('application/json'),r)
no=[(v,x) for v in('/user/home/1000/nota.txt','/user/home/1000/savedata/citta.bin','/system/priv/citta.sprx','/system/priv/foto.png','/data/scappa/foto.png','/data/scappa/citta.sprx','/data/a/collegamento citta.txt','/data/a/tubo.txt','/data/a','/data','/data/../user/home/1000/nota.txt','/etc/passwd','/data/nonce','/mnt/usb1/x') for x in(q('leggi',via=v),I(v)) if x[0]!=409 or set(x[1])!={'errore'}]; ok('sistema, account, salvataggi, collegamenti e cartelle: né testi né immagini',not no,no)
ok('cercare e guardare non cambia nessun file',{k:v for k,v in foto().items() if k in prima and '/data/tanti' not in k and not k.endswith('/data')}=={k:v for k,v in prima.items() if not k.endswith('/data')})
q('cerca',via='/data',q='mai'); r=q.chiudi(); ok('chiusa durante una ricerca: memoria pulita',r[0],r[1])
q=C(9382,'--lontano','1'); r=[q('cerca',via='/data',q='a')[0],q('cercando',numero=1)[0],q('smetti',numero=1)[0],q('leggi',via='/data/t/bom.txt')[0],I('/data/f/uno.png')[0]]; ok('da fuori senza chiave: niente',r==[401]*5,r); ok('senza intestazione: rifiutato',q('immagine',{},via='/data/f/uno.png')[0]==403 and q('leggi',{},via='/data/t/bom.txt')[0]==403); r=q.chiudi(); ok('memoria pulita, da fuori',r[0],r[1])
for p in(D/'montata',U): subprocess.call(['umount',str(p)])
print(sum(esiti),'su',len(esiti)); sys.exit(not(len(esiti)>=34 and all(esiti)))
