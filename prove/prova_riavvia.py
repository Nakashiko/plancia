"""Riavviare un programma e accorgersi di cosa è cambiato. uso: prova_riavvia.py <plancia-pc>
Un finto Payload Manager avvia (o fa finta): quello che conta è l'elenco dei processi, non la sua risposta."""
import atexit,concurrent.futures,http.server,json,os,pathlib,re,shutil,socket,subprocess,sys,tempfile,threading,time,urllib.parse
B=sys.argv[1]; os.environ.update(ASAN_OPTIONS='detect_leaks=1',UBSAN_OPTIONS='halt_on_error=1'); W=pathlib.Path(tempfile.mkdtemp()); atexit.register(shutil.rmtree,W,True); esiti=[]; LK=threading.Lock()
def ok(n,c,d=''):
    with LK: esiti.append(bool(c)); print('ok  ' if c else 'NO  ',n,'' if c else repr(d)[:700],flush=True)
def scrivi(p,t,quando=None):
    p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(t if isinstance(t,bytes) else t.encode())
    if quando: os.utime(p,(quando,quando))
class Casa:
    """una console finta, il suo Payload Manager e la sua Plancia"""
    porte=iter(range(9400,9500))
    def __init__(s,nome,progs=(),procs=(),sandbox=('NPXS40087_000',),pm=True,arg=()):
        s.r=W/nome; s.t0=int(time.time()); s.log=[]; s.fa=lambda s:None; s.male={}; s.slot=None; (s.r/'user/app').mkdir(parents=True); (s.r/'data').mkdir(); s.Y=s.r/'data/pldmgr/payloads'
        if sandbox is not None: (s.r/'mnt/sandbox').mkdir(parents=True); [(s.r/'mnt/sandbox'/x).mkdir() for x in sandbox]
        for posto,file,eta in progs: scrivi(s.Y/posto/file,b'\x7fELF',s.t0-eta); scrivi(s.Y/posto/'meta.json',json.dumps({'id':posto.split('/')[1].split('@')[0],'name':posto.split('/')[1].split('@')[0],'version':'v1'}))
        s.proc(*procs); casa=s
        class M(http.server.BaseHTTPRequestHandler):
            def log_message(s,*a): pass
            def fai(s):
                u=urllib.parse.urlparse(s.path); q=urllib.parse.parse_qs(u.query); casa.log.append((s.command,s.path,s.headers.get('X-PLDMGR-Request'))); v=u.path.split('/')[-1]; n,o=200,{'ok':True}
                if v in casa.male: n,o=casa.male[v]
                elif v=='status': i=q['id'][0]; o={'ok':True,'id':i,'installed':True,'slots':[{'slot':x,'kind':x.split('/')[0]} for x in(casa.slot if casa.slot is not None else [str(p.relative_to(casa.Y)) for p in casa.Y.glob('*/*') if p.name.split('@')[0]==i])]}
                elif v=='launch': o={'ok':True,'slot':q['slot'][0],'version':'v2'}; threading.Thread(target=casa.fa,args=(casa,),daemon=True).start()
                b=json.dumps(o).encode(); s.send_response(n); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
            do_GET=do_POST=fai
        s.pm=http.server.ThreadingHTTPServer(('127.0.0.1',0),M); s.pm.daemon_threads=True; threading.Thread(target=s.pm.serve_forever,daemon=True).start(); s.arg=['--pm',str(s.pm.server_port if pm else 1),*arg]; s.su()
    def proc(s,*p): # nome, secondi fa. Scritto di fianco e poi spostato: chi legge non trova mai un file a metà
        q=s.r/'processi.n'; q.write_text(''.join(f'{n} {int(time.time())-e}\n' for n,e in p) or 'x 1\n'); q.replace(s.r/'processi')
    def su(s):
        with LK: s.porta=next(Casa.porte)
        s.p=subprocess.Popen([B,'--radice',str(s.r),'--porta',str(s.porta),*s.arg],stdout=subprocess.PIPE,stderr=subprocess.PIPE); atexit.register(s.p.kill)
        for _ in range(200):
            try: socket.create_connection(('127.0.0.1',s.porta),1).close(); break
            except OSError: time.sleep(.05)
    def chiedi(s,m,v,b='',t=30):
        c=socket.create_connection(('127.0.0.1',s.porta),t); c.sendall(f'{m} {v} HTTP/1.1\r\nHost: 127.0.0.1\r\nX-Plancia: 1\r\nContent-Length: {len(b)}\r\n\r\n{b}'.encode()); r=b''
        while x:=c.recv(65536): r+=x
        a,_,d=r.partition(b'\r\n\r\n'); return int(a.split()[1]),d
    def console(s,fino=lambda j:True,t=15):
        f=time.time()+t; j=None
        while time.time()<f:
            n,d=s.chiedi('GET','/api/console')
            if n==200 and not (j:=json.loads(d))['misura'] and j['programmi'] is not None and fino(j): return j
            time.sleep(.15)
        return j
    def riavvia(s,da,posto): n,d=s.chiedi('POST','/api/file/riavvia',urllib.parse.urlencode({'da':da,'posto':posto})); return n,json.loads(d)
    def giu(s): s.chiedi('POST','/api/chiudi'); _,e=s.p.communicate(timeout=30); return s.p.returncode==0 and b'Sanitizer' not in e and b'runtime error' not in e,e.decode()[-700:]
P=lambda j,posto:next((p for p in j['programmi'] if p['posto']==posto),{})
ZF=[('repo/zftpd@ab12cd34','zftpd_v2.elf',50)]; V=lambda j,x='zftpd@ab12cd34':P(j,x).get('vecchia')
def avviso():
    c=Casa('avviso',[*ZF,('local/kstuff','kstuff.elf',50),('repo/nanodns@ab12cd34','nanoDNS_0.5.elf',5000),('repo/doppio@ab12cd34','doppio.elf',50),('local/doppio','doppio.elf',9000),('repo/quasi@ab12cd34','quasi.elf',98)],[('zftpd.elf',3000),('kstuff.elf',3000),('nanodns.elf',3000),('doppio.elf',3000),('quasi.elf',100)]); j=c.console(lambda j:len(j['programmi'])==6 and V(j))
    ok('il file è più nuovo del processo: in funzione c\'è ancora quella di prima',V(j)==1 and P(j,'kstuff').get('vecchia')==1,j['programmi'])
    ok('partito dopo il file, o nello stesso momento: nessun avviso','vecchia' not in P(j,'nanodns@ab12cd34') and 'vecchia' not in P(j,'quasi@ab12cd34'),j['programmi'])
    ok('due programmi con lo stesso nome di processo: non si sa quale sia, quindi non lo dice',P(j,'doppio@ab12cd34').get('corre')==1 and not any('vecchia' in p for p in j['programmi'] if p['nome']=='doppio'),j['programmi'])
    ok('si riavvia solo chi chiude da solo la copia di prima',{p['posto'] for p in j['programmi'] if p.get('riavvia')}=={'zftpd@ab12cd34','nanodns@ab12cd34'},j['programmi'])
    c.proc(('zftpd.elf',1),('kstuff.elf',3000),('nanodns.elf',3000)); j=c.console(lambda j:not V(j)); ok('riavviato da un\'altra parte: l\'avviso se ne va da solo',not V(j) and P(j,'kstuff').get('vecchia')==1,j['programmi'])
    x=c.Y/'repo/nanodns@ab12cd34'; scrivi(x/'nanoDNS_0.6.elf',b'\x7fELF2'); (x/'nanoDNS_0.5.elf').unlink(); j=c.console(lambda j:P(j,'nanodns@ab12cd34').get('file')=='nanoDNS_0.6.elf' and V(j,'nanodns@ab12cd34')); ok('aggiornato da Payload Manager a pagina aperta: se ne accorge senza chiedere',V(j,'nanodns@ab12cd34')==1 and P(j,'nanodns@ab12cd34')['file']=='nanoDNS_0.6.elf',j['programmi'])
    n=j['letti']; time.sleep(4.5); ok('e poi non rilegge all\'infinito',c.console()['letti']==n,(n,c.console()['letti'])); r=c.giu(); ok('avviso: memoria pulita',r[0],r[1])
def bene():
    c=Casa('bene',ZF,[('zftpd.elf',3000)]); c.console(V)
    def fa(c): time.sleep(.6); c.proc(('zftpd.elf',3000),('zftpd.elf',0)); time.sleep(1.2); c.proc(('zftpd.elf',1))
    c.fa=fa; t=time.time(); r=c.riavvia('r','zftpd@ab12cd34'); t=time.time()-t; ok('riavviato: lo dice dopo aver visto la copia nuova da sola',r==(200,{'esito':'fatto'}) and 3<t<9,(r,t))
    ok('lo chiede a Payload Manager col suo permesso: guarda e avvia, nient\'altro',c.log==[('GET','/api/v1/status?id=zftpd','1'),('POST','/api/v1/launch?slot=repo%2Fzftpd%40ab12cd34','1')],c.log)
    j=c.console(lambda j:not V(j),5); ok('dopo, l\'avviso non c\'è più',not V(j),j['programmi']); r=c.giu(); ok('bene: memoria pulita',r[0],r[1])
def esito(nome,fa,atteso,testo):
    c=Casa(nome,ZF,[('zftpd.elf',3000)]); c.console(V); c.fa=fa; r=c.riavvia('r','zftpd@ab12cd34'); ok(testo,r==(200,{'esito':atteso}),r); r=c.giu(); ok(nome+': memoria pulita',r[0],r[1])
def resta(): esito('resta',lambda c:None,'resta','Payload Manager risponde bene ma non cambia niente: non dice che è fatto')
def due(): esito('due',lambda c:c.proc(('zftpd.elf',3000),('zftpd.elf',0)),'due','quella di prima non si chiude: dice che ce ne sono due')
def spento(): esito('spento',lambda c:c.proc(),'spento','quella di prima si chiude e la nuova non parte: lo dice')
def muore():
    def fa(c): c.proc(('zftpd.elf',0)); time.sleep(1.2); c.proc()
    esito('muore',fa,'spento','la nuova parte e muore subito: non dice che è fatto')
def rifiuti():
    c=Casa('rifiuti',[*ZF,('local/kstuff','kstuff.elf',50),('local/plancia','plancia_v9.elf',50),('repo/nanodns@ab12cd34','nanoDNS.elf',50)],[('zftpd.elf',3000),('kstuff.elf',3000),('plancia.elf',3000)],sandbox=('NPXS40087_000','PPSA00001_000')); c.console(V); Z='zftpd@ab12cd34'
    r=c.riavvia('r',Z); ok('gioco aperto: non tocca niente',r==(409,{'errore':'gioco_aperto'}) and not c.log,(r,c.log)); r=c.riavvia('l','plancia'); ok('Plancia può ripartire anche col gioco aperto; a verificare è la pagina',r==(200,{'esito':'io'}) and c.log[-1][1]=='/api/v1/launch?slot=local%2Fplancia',(r,c.log))
    c.log.clear(); (c.r/'mnt/sandbox/PPSA00001_000').rmdir(); r=[c.riavvia(*a) for a in(('l','kstuff'),('r','nanodns@ab12cd34'),('r','../zftpd'),('x',Z),('r','.'),('r','zftpd/../x'),('m','pldmgr'))]; ok('programmi che non si riavviano, spenti o nomi strani: rifiutati senza chiamare nessuno',[x[1]['errore'] for x in r]==['non_si_riavvia','non_corre','percorso','percorso','percorso','percorso','percorso'] and not c.log,(r,c.log))
    r=[]
    for v,x in(('status',(403,{'ok':False,'error':'api_disabled'})),('status',(404,{'ok':False,'error':'not_found'})),('launch',(500,{'ok':False,'error':'launch_failed'})),('launch',(404,{'ok':False,'error':'not_installed'})),('status',(200,'ciao'))): c.male={v:x}; r.append(c.riavvia('r',Z)[1]['errore'])
    ok('i rifiuti di Payload Manager arrivano col loro motivo',r==['pm_api_spenta','pm_vecchio','pm_non_parte','pm_senza','pm_rifiuta'],r); c.male={}; c.slot=['repo/zftpd@altra000']; c.log.clear(); r=c.riavvia('r',Z); ok('se quella copia non è nel suo elenco, non avvia un\'altra al suo posto',r==(409,{'errore':'pm_senza'}) and len(c.log)==1,(r,c.log)); c.slot=None
    (c.r/'mnt/sandbox/NPXS40087_000').rmdir(); (c.r/'mnt/sandbox').rmdir(); c.log.clear(); r=c.riavvia('r',Z); ok('se non può sapere se c\'è un gioco aperto, non lo fa',r==(409,{'errore':'non_so'}) and not c.log,r); r=c.giu(); ok('rifiuti: memoria pulita',r[0],r[1])
def fuori():
    c=Casa('fuori',ZF,[('zftpd.elf',3000)],arg=('--lontano','1')); r=c.riavvia('r','zftpd@ab12cd34'); ok('da fuori senza il codice della TV: niente',r[0]==401 and not c.log,(r,c.log)); c.giu(); c=Casa('spenta',ZF,[('zftpd.elf',3000)],pm=False); c.console(V); r=c.riavvia('r','zftpd@ab12cd34'); ok('Payload Manager spento: lo dice',r==(409,{'errore':'pm_spento'}),r); r=c.giu(); ok('fuori: memoria pulita',r[0],r[1])
par=lambda n,v:json.dumps({'contentVersion':v,'localizedParameters':{'defaultLanguage':'en-US','en-US':{'titleName':n}}})
def versioni():
    c=Casa('versioni'); N=c.r/'data/plancia/versioni'; A=lambda i:c.r/'user/app'/i/'app.pkg'; X=lambda i,v:scrivi(c.r/'user/appmeta'/i/'param.json',par('Gioco '+i[-1],v)); T=lambda j,i:next(t for t in j['titoli'] if t['id']==i); I=['PPSA00001','PPSA00002','PPSA00003']; vecchio=c.t0-9*86400; r=c.giu()
    for i in I: scrivi(A(i),b'x'*1000,vecchio); X(i,'01.010.000')
    scrivi(c.r/'user/patch/PPSA00001/patch.pkg',b'x'*300); scrivi(c.r/'user/addcont/PPSA00001/UNO/ac.pkg',b'x'*70); scrivi(c.r/'user/addcont/PPSA00002/UNO/ac.pkg',b'x'*5); scrivi(c.r/'user/download/PPSA00003/download0.dat',b'x'*2000); scrivi(c.r/'user/download/PPSA00009/download0.dat',b'x'*9); c.su(); j=c.console(); l=N.read_text()
    ok('la prima volta annota e basta: nessun cambio inventato',not any('prima' in t for t in j['titoli']) and [x.split()[:2] for x in sorted(l.splitlines())]==[[i,'1.10'] for i in I],l)
    ok('lo spazio riservato entra nel peso, con la sua voce; quello di chi non è installato no',[(T(j,i)['interni'],T(j,i).get('ris')) for i in I]==[(1370,None),(1005,None),(3000,2000)] and len(j['titoli'])==3,j['titoli']); ok('il peso si divide: gioco, aggiornamento separato, contenuti',(T(j,I[0])['interni'],T(j,I[0]).get('agg'),T(j,I[0]).get('dlc'))==(1370,[300,0],[70,0]) and T(j,I[1]).get('dlc')==[5,0] and 'agg' not in T(j,I[1]) and not {'agg','dlc'}&set(T(j,I[2])),j['titoli']); c.giu()
    tre=c.t0-3*86400; N.write_text('\n'.join(['rotto','PPSA00001 1.10 x','PPSA00001 1.10',f'PPSA00001 1.10 {tre}',f'PPSA00002 1.10 {tre}',f'PPSA00003 1.10 {tre} 1.05 {tre-900} {tre-100}','PPSA00004 1.0 5 1.1 9 3','\t\t','PPSA99999 2.0 77'])); X(I[0],'01.020.000'); X(I[1],'01.020.000'); scrivi(A(I[1]),b'x'*1000,c.t0-86400); c.su(); j=c.console(); a,b,d=(T(j,i) for i in I); l=N.read_text()
    ok('versione cambiata: dice quella di prima e tra quando e quando',(a['ver'],a['prima'],a['dal'])==('1.20','1.10',tre) and c.t0<=a['al']<=time.time()+1,a); ok('se il pacchetto è stato riscritto in quei giorni, il momento è quello',(b['prima'],b['dal'],b['al'])==('1.10',c.t0-86400,c.t0-86400),b); ok('un cambio già annotato resta com\'era',(d['prima'],d['dal'],d['al'])==('1.05',tre-900,tre-100),d)
    ok('righe rovinate buttate, titoli tolti ricordati','rotto' not in l and 'PPSA00004' not in l and 'PPSA99999 2.0 77' in l and l.count('PPSA00001')==1 and not (N.parent/'versioni.n').exists(),l); c.giu(); l=N.read_text(); c.su(); j=c.console(); ok('riaperta subito: stesso cambio, file non riscritto',T(j,I[0])['al']==a['al'] and N.read_text()==l,(T(j,I[0]),l)); r=c.giu(); ok('versioni: memoria pulita',r[0],r[1])
    N.unlink(); N.mkdir(); (N/'x').write_text('x'); c.su(); j=c.console(); r=c.giu(); ok('se non può scrivere la nota, tutto il resto funziona',len(j['titoli'])==3 and r[0] and sorted(x.name for x in N.parent.iterdir())==['versioni'],r)
with concurrent.futures.ThreadPoolExecutor(5) as X: fu=[X.submit(f) for f in(avviso,bene,resta,due,spento,muore,rifiuti,fuori,versioni)]
for f in fu:
    if f.exception(): ok('prova interrotta',False,f.exception())
print(sum(esiti),'su',len(esiti)); sys.exit(not(len(esiti)>=38 and all(esiti)))
