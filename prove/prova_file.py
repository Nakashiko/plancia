"""Prove del gestore file: uso prova_file.py <plancia-pc>. Una console finta con dischi montati davvero (unshare), così "un altro disco" è vero."""
import atexit,hashlib,http.client,json,os,pathlib,subprocess,sys,tempfile,threading,time,urllib.parse
if os.environ.get('DENTRO')!='1': sys.exit(subprocess.call(['unshare','-Urm',sys.executable,__file__,*sys.argv[1:]],env={**os.environ,'DENTRO':'1'}))
B=sys.argv[1]; os.environ.update(ASAN_OPTIONS='detect_leaks=1',UBSAN_OPTIONS='halt_on_error=1'); esiti=[]
def ok(n,c,d=''): esiti.append(bool(c)); print('ok  ' if c else 'NO  ',n,'' if c else repr(d)[:900],flush=True)
T=tempfile.TemporaryDirectory(dir=pathlib.Path.home(),ignore_cleanup_errors=True); R=pathlib.Path(T.name)/'casa'; D=R/'data'; U=R/'mnt/usb0'
def scrivi(p,b=b'x'): p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(b if isinstance(b,bytes) else b.encode())
def par(n): return json.dumps({'contentVersion':'01.000.000','localizedParameters':{'defaultLanguage':'en-US','en-US':{'titleName':n}}})
def monta(p,mb): p.mkdir(parents=True,exist_ok=True); subprocess.check_call(['mount','-t','tmpfs','-o',f'size={mb}m','x',str(p)])
monta(U,40); (R/'mnt/usb1').mkdir()
for t,l in(('PPSA91001','/user/data/homebrew/Alfa/'),('PPSA91002','/mnt/shadowmnt/beta')): scrivi(R/f'user/app/{t}/mount.lnk',l); scrivi(R/f'user/appmeta/{t}/param.json',par('Gioco '+t[-1]))
scrivi(R/'user/app/PPSA91002/mount_img.lnk','/data/homebrew/beta.exfat'); scrivi(R/'user/appmeta/PPSA91009/param.json',par('Vecchia App!')); scrivi(R/'user/appmeta/PPSA91008/param.json',par('Gioco 1')); scrivi(D/'plancia/rimosse','PPSA91007\tTolta Da Qui\nrotta\n\nPPSA91001\tLavoro\nPPSA9100\tarrivo\nPPSA91006\tmonca'); scrivi(D/'toltadaqui/x.log'); scrivi(D/'monca/x')
scrivi(D/'homebrew/Alfa/eboot.bin',b'a'*5000); scrivi(D/'homebrew/Alfa/mod/uno.txt'); scrivi(D/'homebrew/beta.exfat',b'b'*7000); scrivi(D/'homebrew/Orfana/sce_sys/param.json',par('Orfana <b>')); scrivi(D/'vecchiaapp/x.ini',b'k'*300); scrivi(D/'gioco1/tieni.txt')
for s in('pldmgr','shadowmount','plancia/icona','nanodns','elnino_autoloader'): scrivi(D/s/'conf','servizio')
scrivi(R/'system/priv/lib.sprx','sony'); scrivi(R/'user/home/1000/prova','salvataggio'); caso=os.urandom(3_000_000)
scrivi(D/'lavoro/grande.bin',caso); scrivi(D/'lavoro/sotto/città à è.txt','ciao'); scrivi(D/'lavoro/vuoto.txt',b''); (D/'lavoro/cartella vuota').mkdir(); os.chmod(D/'lavoro/sotto/città à è.txt',0o754); os.utime(D/'lavoro/grande.bin',(1.6e9,1.6e9))
os.symlink(R/'system',D/'scappa'); scrivi(D/'conlink/a'); os.symlink('/etc/passwd',D/'conlink/passwd'); scrivi(D/'montata/a'); monta(D/'montata/dentro',5); scrivi(D/'montata/dentro/prezioso','non toccare')
os.mkdir(os.fsencode(str(D))+b'/brutto\xff'); scrivi(U/'arrivo/gia.txt','c')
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
        c=http.client.HTTPConnection('127.0.0.1',s.porta,timeout=20); c.request(m,v,b,h); r=c.getresponse(); d=r.read(); c.close()
        try: return r.status,json.loads(d)
        except ValueError: return r.status,d
    def __call__(s,verbo,h=None,**k): return s.http('POST','/api/file/'+verbo,'&'.join(f'{a}={urllib.parse.quote(b,safe="")}' for a,b in k.items()),h if h is not None else {'X-Plancia':'1','X-Chiave':s.k})
    def fine(s,t=30):
        f=time.time()+t
        while time.time()<f:
            j=s('lavoro')[1]
            if j['fase']>4: return j
            time.sleep(.05)
        return j
    def chiudi(s):
        s.http('POST','/api/chiudi',None,{'X-Plancia':'1'}); o,e=s.p.communicate(timeout=30); return s.p.returncode==0 and b'Sanitizer' not in e and b'runtime error' not in e,o.decode(),e.decode()[-1500:]
def foto(*salta): return {str(p):(os.lstat(p).st_size,p.read_bytes() if p.is_file() and not p.is_symlink() else None) for p in sorted(R.rglob('*')) if not any(x in p.parts for x in salta)}
def voci(j): return {v['n']:v for v in j[1]['voci']}
q=C(9311); tutto=foto()
j=q('elenco'); P={p['n']:p for p in j[1]['posti']}; ok('i posti: dischi collegati e sistema',{'/data','/mnt/usb0','/user','/system'}<=set(P) and P['/data']['scrivi'] and not P['/system']['scrivi'] and P['/mnt/usb0']['totale']==40<<20,P)
A={a['via']:(a['tipo'],a['di']) for a in j[1]['avanzi']}; ok('gli avanzi: il nome di un\'app rimossa e la cartella di un\'app non installata, nient\'altro',A=={'/data/vecchiaapp':('r','Vecchia App!'),'/data/toltadaqui':('r','Tolta Da Qui'),'/data/homebrew/Orfana':('n','Orfana <b>')},A)
j=q('elenco',via='/data'); V=voci(j); ok('elenco: cartelle, file, collegamenti, date',V['lavoro']['c']==1 and V['scappa']['c']==2 and j[1]['scrivi'] and j[1]['su']=='',V)
ok('elenco: dice cosa non si tocca',[V[n].get('k') for n in('pldmgr','shadowmount','plancia','nanodns','homebrew','lavoro')]==['protetto']*4+['installata',None] and sum(v.get('k')=='nome' for v in V.values())==1,V)
f=time.time()+10
while time.time()<f and (j:=q('elenco',via='/data'))[1]['pesa']: time.sleep(.1)
V=voci(j); ok('pesa le cartelle, senza entrare in un altro disco o nei collegamenti',V['lavoro']['b']==3_000_004 and V['homebrew']['b']==5000+1+7000+len(par('Orfana <b>')) and V['montata']['b']==1 and V['conlink']['b']==1,(V['lavoro'],V['montata'],V['conlink']))
V=voci(q('elenco',via='/data/homebrew')); ok('dice di quale app è una cartella',V['Alfa']['k']=='installata' and V['Alfa']['app']=='Gioco 1' and V['Alfa']['id']=='PPSA91001' and V['beta.exfat']['app']=='Gioco 2' and 'k' not in V['Orfana'],V); ok('dentro un\'app installata lo dice',q('elenco',via='/data/homebrew/Alfa/mod')[1]['di']=='Gioco 1')
s=q('elenco',via='/system/priv'); ok('il sistema si guarda soltanto',s[0]==200 and not s[1]['scrivi'] and voci(s)['lib.sprx']['k']=='sistema',s)
storte=['/','/etc','/proc','/data/','/data//lavoro','/data/../system','/data/lavoro/..','/data/./lavoro','/data/..','data','/datax','/mnt/usbx','/data/a\nb','/'+'a'*950,'/data/'+'b/'*600+'c']; r=[q('elenco',via=v)[0] for v in storte]; ok('percorsi truccati: rifiutati',all(x in(400,403,404) for x in r),list(zip(storte,r)))
ok('zero o percentuali rotte nel corpo: rifiutati',[q.http('POST','/api/file/elenco',b,{'X-Plancia':'1'})[0] for b in('via=%00','via=/data%2','via=%zz')]==[400]*3); ok('senza intestazione o con GET: rifiutato',q('elenco',{},via='/data')[0]==403 and q.http('GET','/api/file/elenco')[0]==404); ok('corpo enorme: rifiutato',q.http('POST','/api/file/elenco','via='+'a'*100000,{'X-Plancia':'1'})[0]==400)
no=[]
for v in('/data','/mnt/usb0','/data/homebrew','/data/pldmgr','/data/pldmgr/conf','/data/PLDMGR/conf','/data/shadowmount','/data/plancia/icona','/data/nanodns/conf','/data/homebrew/Alfa','/data/homebrew/alfa','/data/homebrew/beta.exfat','/system/priv/lib.sprx','/user/home/1000/prova','/user/app/PPSA91001','/data/scappa/priv/lib.sprx','/data/lavoro/../pldmgr','/data/nonce','/mnt/usb1','/mnt'):
    for verbo,k in(('elimina',{}),('rinomina',{'a':'nuovo'}),('sposta',{'a':'/mnt/usb0/arrivo'})):
        s,x=q(verbo,via=v,**k)
        if s!=409 or 'codice' in x: no.append((v,verbo,s,x))
ok('eliminare, rinominare e spostare: rifiuta sistema, servizi, origini delle app, radici e strade per collegamento',not no,no)
r=[q('copia',via='/data/lavoro/vuoto.txt',a=a)[1] for a in('/system','/user/home/1000','/data/pldmgr','/data/scappa','/data/scappa/priv','/data/plancia','/data/lavoro/vuoto.txt','/data/nonce','/')]+[q('cartella',via=a,a='x')[1] for a in('/system','/data/shadowmount','/data/scappa','/')]+[q('copia',via=v,a='/data')[1] for v in('/system/priv/lib.sprx','/data/scappa/priv','/data')]; ok('non scrive e non prende dove non deve',all('errore' in x for x in r),r)
r=[q('cartella',via='/data',a=n)[1].get('errore') for n in('','.','..','a/b','a\\b','a:b',' a','a ','a.','x'*201,'a\tb','plancia','lavoro')]; ok('nomi nuovi non validi: rifiutati',r==['nome']*11+['protetto','esiste'],r)
ok('fin qui non è cambiato nulla',foto()==tutto and q('lavoro')[1]['fase']==0)
r=q('cartella',via='/data/lavoro',a='nuova è'); ok('crea una cartella',r==(200,{'fatto':'/data/lavoro/nuova è'}) and (D/'lavoro/nuova è').is_dir(),r)
r=q('rinomina',via='/data/lavoro/nuova è',a='Altra'); ok('rinomina',r[0]==200 and (D/'lavoro/Altra').is_dir() and not (D/'lavoro/nuova è').exists(),r); ok('rinomina: non passa sopra a un altro',q('rinomina',via='/data/lavoro/Altra',a='sotto')[1]=={'errore':'esiste'}); ok('dentro se stessa: rifiuta',[q(v,via='/data/lavoro',a='/data/lavoro/sotto')[1].get('errore') for v in('copia','sposta')]==['dentro_se']*2)
r=q('copia',via='/data/lavoro',a='/mnt/usb0/arrivo'); z=q.fine(); X=U/'arrivo/lavoro'; ok('copia una cartella su un altro disco, uguale in tutto',r[0]==202 and z['fase']==5 and z['fatti']==z['totale']==3_000_004 and (X/'grande.bin').read_bytes()==caso and (X/'cartella vuota').is_dir() and (X/'vuoto.txt').stat().st_size==0 and (X/'sotto/città à è.txt').read_text()=='ciao' and (X/'sotto/città à è.txt').stat().st_mode&0o777==0o754 and (X/'grande.bin').stat().st_mtime==1.6e9 and (D/'lavoro/grande.bin').exists() and not (U/'.plancia-copia').exists(),(r,z))
ok('esiste già: chiede',q('copia',via='/data/lavoro',a='/mnt/usb0/arrivo')[1]=={'errore':'esiste'}); r=q('copia',via='/data/lavoro/vuoto.txt',a='/data/lavoro',doppio='1'); z=q.fine(); ok('tenerli entrambi: aggiunge un numero',z['a']=='/data/lavoro/vuoto 2.txt' and (D/'lavoro/vuoto 2.txt').exists(),(r,z))
i=(D/'lavoro/grande.bin').stat().st_ino; q('sposta',via='/data/lavoro/grande.bin',a='/data/homebrew/Orfana'); z=q.fine(); ok('sposta sullo stesso disco: lo stesso file, senza copiare',z['fase']==5 and (D/'homebrew/Orfana/grande.bin').stat().st_ino==i and not (D/'lavoro/grande.bin').exists(),z)
q('sposta',via='/data/homebrew/Orfana',a='/mnt/usb0'); z=q.fine(); ok('sposta su un altro disco: arriva intero e poi toglie l\'originale',z['fase']==5 and (U/'Orfana/grande.bin').read_bytes()==caso and not (D/'homebrew/Orfana').exists(),z)
q('copia',via='/data/conlink',a='/mnt/usb0'); z=q.fine(); ok('collegamenti dentro: non copia e pulisce',z['fase']==6 and z['errore']=='collegamento' and not (U/'conlink').exists() and not (U/'.plancia-copia').exists(),z)
scrivi(D/'troppo.bin',b'z'*42_000_000); q('copia',via='/data/troppo.bin',a='/mnt/usb0'); z=q.fine(); ok('non ci sta: lo dice prima di cominciare',z['fase']==6 and z['errore']=='spazio' and z['fatti']==0,z)
r=q('elimina',via='/data/lavoro/sotto'); c=r[1]['codice']; no='000000' if c!='000000' else '000001'; ok('sulla TV l\'eliminazione porta il suo codice',r[0]==200 and len(c)==6); ok('codice sbagliato o di un altro file: non elimina',q('elimina',via='/data/lavoro/sotto',codice=no)[0]==403 and q('elimina',via='/data/lavoro/Altra',codice=c)[0]==410 and (D/'lavoro/sotto').exists() and (D/'lavoro/Altra').exists())
r=q('elimina',via='/data/lavoro/sotto',codice=c); z=q.fine(); ok('elimina solo quello confermato',r[0]==202 and z['fase']==5 and not (D/'lavoro/sotto').exists() and (D/'lavoro/vuoto.txt').exists() and q('elimina',via='/data/lavoro/sotto',codice=c)[0]==409,(r,z))
def butta(v): r=q('elimina',via=v); q('elimina',via=v,codice=r[1].get('codice','')); return r,q.fine()
r,z=butta('/data/montata'); ok('un altro disco montato dentro: non elimina niente',z['fase']==6 and z['errore']=='altro_disco' and (D/'montata/a').exists() and (D/'montata/dentro/prezioso').exists(),z)
r,z=butta('/data/scappa'); r2,z2=butta('/data/conlink'); ok('un collegamento si elimina senza seguirlo',z['fase']==5 and z2['fase']==5 and not os.path.lexists(D/'scappa') and (R/'system/priv/lib.sprx').read_text()=='sony' and os.path.exists('/etc/passwd'),(z,z2))
r,z=butta('/data/homebrew/Alfa/mod/uno.txt'); ok('dentro un\'app installata avvisa di chi è',r[1]['di']=='Gioco 1' and z['fase']==5,r)
r,z=butta('/data/vecchiaapp'); ok('un avanzo si elimina e sparisce dall\'elenco',z['fase']==5 and '/data/vecchiaapp' not in [a['via'] for a in q('elenco')[1]['avanzi']],z)
# più voci insieme
for n in('a.txt','a 2.txt','b.bin','resta.txt'): scrivi(D/'gruppo'/n,n*9)
scrivi(D/'gruppo/cart/x','x'*50); (D/'meta').mkdir(); (U/'meta').mkdir(); N='\n'.join; peso=sum(len(n)*9 for n in('a.txt','a 2.txt','b.bin'))+50; tre=N(['a.txt','a 2.txt','b.bin','cart'])
r=q('copia',via='/data/gruppo',nomi=tre,a='/mnt/usb0/meta'); z=q.fine(); ok('copia più voci insieme, uguali, con un conto solo',r[0]==202 and (z['fase'],z['n'],z['fatte'],z['fatti'],z['totale'])==(5,4,4,peso,peso) and sorted(p.name for p in (U/'meta').iterdir())==['a 2.txt','a.txt','b.bin','cart'] and (U/'meta/cart/x').read_text()=='x'*50 and not (U/'.plancia-copia').exists(),(r,z))
prima=foto(); r=q('copia',via='/data/gruppo',nomi=tre,a='/mnt/usb0/meta'); ok('più voci, qualcuna esiste già: chiede e dice quale, senza toccare niente',r==(409,{'errore':'esiste','voce':'a.txt'}) and foto()==prima,r)
q('copia',via='/data/gruppo',nomi=N(['a.txt','a 2.txt']),a='/data/gruppo',doppio='1'); z=q.fine(); ok('tenerle entrambe: nomi tutti diversi anche tra loro',z['fase']==5 and {p.name for p in (D/'gruppo').iterdir()}=={'a.txt','a 2.txt','a 3.txt','a 2 2.txt','b.bin','cart','resta.txt'},(z,os.listdir(D/'gruppo')))
prima=foto(); r=[q('elimina',via='/data',nomi=N(['gruppo','pldmgr'])),q('sposta',via='/data/homebrew',nomi=N(['beta.exfat']),a='/data/meta'),q('sposta',via='/data',nomi=N(['meta','gruppo']),a='/data/meta')]; ok('una sola voce protetta ferma tutto il gruppo',[x[1] for x in r]==[{'errore':'protetto','voce':'pldmgr'},{'errore':'installata','voce':'beta.exfat'},{'errore':'dentro_se','voce':'meta'}] and foto()==prima,r)
storti=['../system','a/b','.','..','','a.txt\na.txt','a.txt\nA.TXT','a.txt\n\nb.bin',N(f'f{i}' for i in range(201)),'x'*70000]; r=[q('elimina',via='/data/gruppo',nomi=x) for x in storti]; ok('elenchi di nomi truccati: rifiutati',all(x[0]==409 and 'codice' not in x[1] for x in r) and q('elimina',via='/data/../data',nomi='gruppo')[0]==409,r)
q('sposta',via='/data/gruppo',nomi=N(['b.bin','cart']),a='/data/meta'); z=q.fine(); ok('sposta più voci sullo stesso disco',z['fase']==5 and z['fatte']==2 and (D/'meta/b.bin').exists() and (D/'meta/cart/x').exists() and not (D/'gruppo/cart').exists(),z)
os.symlink('/etc/passwd',D/'meta/cart/link'); prima=foto(); q('copia',via='/data/meta',nomi=N(['b.bin','cart']),a='/mnt/usb0'); z=q.fine(); ok('un collegamento in una voce: non copia nemmeno le altre',z['fase']==6 and z['errore']=='collegamento' and z['da']=='/data/meta/cart' and foto()==prima,z); os.unlink(D/'meta/cart/link')
g=N(['a 3.txt','a 2 2.txt']); r=q('elimina',via='/data/gruppo',nomi=g); k=r[1]['codice']; r2=[q('elimina',via='/data/gruppo',nomi=N(['a 3.txt','a 2 2.txt','resta.txt']),codice=k)[0],q('elimina',via='/data/gruppo',codice=k)[0]]; ok('il codice di un gruppo vale solo per quel gruppo',r[0]==200 and r2==[410,410] and (D/'gruppo/resta.txt').exists(),(r,r2))
r=q('elimina',via='/data/gruppo',nomi=g,codice=k); z=q.fine(); ok('elimina il gruppo confermato e nient\'altro',r[0]==202 and z['fase']==5 and z['fatte']==2 and {p.name for p in (D/'gruppo').iterdir()}=={'a.txt','a 2.txt','resta.txt'},(r,z))
with open(D/'lunga.bin','wb') as f: f.truncate(3<<30)
q('copia',via='/data/lunga.bin',a='/data/lavoro'); time.sleep(.25); m=q('lavoro')[1]; o=q('copia',via='/data/lavoro/vuoto.txt',a='/data')[1],q('elimina',via='/data/lavoro/vuoto.txt')[1]; q('ferma'); z=q.fine(); ok('una copia si ferma a metà e non lascia niente; una cosa alla volta',m['fase']==2 and 0<m['fatti']<m['totale'] and o==({'errore':'occupato'},)*2 and z['fase']==7 and not (D/'lavoro/lunga.bin').exists() and not (D/'plancia/copia').exists() and (D/'lunga.bin').exists(),(m,o,z))
q('copia',via='/data/lunga.bin',a='/data/lavoro'); time.sleep(.2); r=q.chiudi(); ok('chiusa durante una copia: pulisce, memoria pulita',r[0] and not (D/'lavoro/lunga.bin').exists() and not (D/'plancia/copia').exists(),r)
subprocess.check_call(['gcc','-shared','-fPIC','-o',T.name+'/occupato.so',str(pathlib.Path(__file__).with_name('occupato.c')),'-ldl']); os.environ.update(LD_PRELOAD=T.name+'/occupato.so',ASAN_OPTIONS='detect_leaks=1:verify_asan_link_order=0'); q=C(9311); del os.environ['LD_PRELOAD']
for n in('occupata1','occupata2','maipronta'): scrivi(D/'prese'/n/'x.txt',n)
(D/'altrove').mkdir(); t=time.time(); q('sposta',via='/data/prese',nomi='occupata1\noccupata2',a='/data/altrove'); z=q.fine(); t=time.time()-t; r=q('rinomina',via='/data/altrove/occupata1',a='libera')[0]; ok('una cartella occupata per un attimo: aspetta e la sposta',z['fase']==5 and .8<t<6 and r==200 and (D/'altrove/libera/x.txt').read_text()=='occupata1' and (D/'altrove/occupata2/x.txt').exists() and not (D/'prese/occupata1').exists(),(z,t,r))
t=time.time(); q('sposta',via='/data/prese/maipronta',a='/data/altrove'); z=q.fine(); t=time.time()-t; ok('una che resta occupata: dopo pochi secondi lo dice e resta dov\'è',z['fase']==6 and z['errore']=='in_uso' and 2.5<t<6 and (D/'prese/maipronta/x.txt').exists() and not (D/'altrove/maipronta').exists(),(z,t)); r=q.chiudi(); ok('memoria pulita, con le occupate',r[0],r[2])
scrivi(D/'plancia/copia/resto/meta.bin','vecchio'); q=C(9311,'--totale','900000000000','--libero','300000000000'); q('copia',via='/data/lavoro/vuoto.txt',a='/data/homebrew'); z=q.fine(); ok('gli avanzi di una copia interrotta dalla corrente spariscono alla prossima',z['fase']==5 and not (D/'plancia/copia').exists() and (D/'plancia/icona/conf').exists(),z)
q('copia',via='/data/troppo.bin',a='/mnt/usb0'); z=q.fine(); ok('disco che si riempie a metà: si ferma, pulisce, lo dice',z['fase']==6 and z['errore']=='spazio' and z['fatti']>0 and not (U/'troppo.bin').exists() and not (U/'.plancia-copia').exists(),z)
q('sposta',via='/data/troppo.bin',a='/mnt/usb0'); z=q.fine(); ok('spostamento fallito: l\'originale resta',z['fase']==6 and (D/'troppo.bin').stat().st_size==42_000_000,z)
# lo spazio secondo la PS5: le Impostazioni ne contano meno del disco, e vale il loro numero
S=R/'spazio_ps5'; scrivi(D/'conto/peso.bin',caso); (D/'conto/qui').mkdir(); posti=lambda:{p['n']:(p['libero'],p['totale']) for p in q('elenco')[1]['posti']}; prima=posti(); S.write_text('63000000000 848000000000'); P=posti()
ok('disco interno: vale il conto della PS5, non quello del disco',prima['/data']==(300*10**9,900*10**9) and P['/data']==P['/user']==(63*10**9,848*10**9),(prima,P)); ok('un disco esterno resta col suo conto',P['/mnt/usb0']==prima['/mnt/usb0'],P)
S.write_text('510000000 848000000000'); r=q('copia',via='/data/conto/peso.bin',a='/data/conto/qui')[0]; z=q.fine(); ok('se per la PS5 non ci sta, non copia',r==202 and z['fase']==6 and z['errore']=='spazio' and not (D/'conto/qui/peso.bin').exists(),z)
S.write_text('63000000000 848000000000'); r=q('copia',via='/data/conto/peso.bin',a='/data/conto/qui')[0]; z=q.fine(); time.sleep(.6); j=q.http('GET','/api/console')[1]; ok('se ci sta copia, e la pagina riceve lo stesso conto',r==202 and z['fase']==5 and (j['libero'],j['totale'],j.get('conto'))==(63*10**9,848*10**9,1),(z,j['libero'],j['totale'],j.get('conto')))
# su un disco solo suo: su quello vero scrivono anche le altre prove, e il conto balla
monta(D/'misura',20); scrivi(D/'misura/peso.bin',caso); r=q('elimina',via='/data/misura/peso.bin'); r=q('elimina',via='/data/misura/peso.bin',codice=r[1]['codice']); z=q.fine(); ok('quanto si è liberato lo misura sul disco',r[0]==202 and z['tipo']=='e' and z['fase']==5 and 3_000_000<=z['liberati']<3_100_000,(r,z))
r=[]
for x in('9 5','0 0','-1 5','boh',''): S.write_text(x); r.append(posti()==prima)
S.unlink(); r.append(posti()==prima); ok('risposta assurda o assente: torna al conto del disco',all(r),r)
(D/'tanti').mkdir(); [(D/f'tanti/f{i:05}').touch() for i in range(9003)]; r=[q('elenco',via='/data/tanti',da=str(d))[1] for d in(0,4000,8000,9003,99999)]; ok('9.003 file: li dà a gruppi, tutti e una volta sola',[(len(x['voci']),x['resto']) for x in r]==[(4000,5003),(4000,1003),(1003,0),(0,0),(0,0)] and len({v['n'] for x in r for v in x['voci']})==9003,[(len(x['voci']),x['resto']) for x in r]); ok('un punto di partenza storto: rifiutato',[q('elenco',via='/data/tanti',da=d)[0] for d in('-1','1a','99999999','1 ')]==[400]*4)
[x.unlink() for x in (D/'tanti').iterdir()]; (D/'tanti').rmdir()
(R/'user/app').rename(R/'user/app2'); r=q('elimina',via='/data/lavoro/Altra')[1]; (R/'user/app2').rename(R/'user/app'); ok('se non può sapere quali app sono installate, non elimina',r=={'errore':'incerto'},r); r=q.chiudi(); ok('memoria pulita',r[0],r[2])
q=C(9312,'--lontano','1'); r=[q(v,via='/data',a='/data')[0] for v in('elenco','lavoro','copia','sposta','rinomina','cartella','elimina','ferma')]; ok('da fuori senza chiave: niente, nemmeno l\'elenco',r==[401]*8,r); q.k='0'*32; ok('chiave inventata: rifiutata',q('elenco')[0]==401); q.k=''; ok('chiave vuota: rifiutata',q('elenco')[0]==401)
import re,select
def avviso(t=5):
    b=b''; f=time.time()+t
    while time.time()<f:
        if select.select([q.p.stdout],[],[],.2)[0]:
            b+=os.read(q.p.stdout.fileno(),4096); m=re.findall(rb'avviso: Plancia: (\d{6})\n',b)
            if m: return m[-1].decode()
r=q('abbina'); c=avviso(); ok('il codice per entrare va solo sulla TV',r==(200,{}) and c,(r,c)); s1=q('abbina',codice='000000' if c!='000000' else '000001')[0]; r=q('abbina',codice=c); q.k=r[1].get('chiave',''); ok('col codice giusto si entra',s1==403 and len(q.k)==32 and q('elenco',via='/data')[0]==200,(s1,r)); ok('il codice vale una volta',q('abbina',codice=c)[0]==410)
r=q('elimina',via='/data/lavoro/Altra'); c=avviso(); ok('da fuori anche con la chiave eliminare chiede il codice della TV',r[1]['codice'] is None and c and (D/'lavoro/Altra').exists(),r); v=[q('elimina',via='/data/lavoro/Altra',codice='1')[0] for _ in range(5)]; ok('cinque codici sbagliati: fermo un minuto, e il codice giusto non vale più',v==[403]*4+[429] and q('elimina',via='/data/lavoro/Altra',codice=c)[0]==429 and (D/'lavoro/Altra').exists(),v)
r=q.chiudi(); ok('memoria pulita, da fuori',r[0],r[2]); ok('sistema, servizi e app installate intatti',(R/'system/priv/lib.sprx').read_text()=='sony' and all((D/s/'conf').read_text()=='servizio' for s in('pldmgr','shadowmount','plancia/icona','nanodns','elnino_autoloader')) and (D/'homebrew/Alfa/eboot.bin').stat().st_size==5000 and (D/'homebrew/beta.exfat').stat().st_size==7000)
for p in(D/'montata/dentro',U): subprocess.call(['umount',str(p)])
print(sum(esiti),'su',len(esiti)); sys.exit(not(len(esiti)>=65 and all(esiti)))
