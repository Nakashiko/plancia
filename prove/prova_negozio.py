"""Prove del catalogo e dell'installazione delle app: uso prova_negozio.py <plancia-pc>. Un catalogo finto firmato con una chiave sua, zip buoni e cattivi, e uno ShadowMountPlus finto."""
import atexit,hashlib,http.client,http.server,io,json,os,pathlib,re,shutil,signal,ssl,struct,subprocess,sys,tempfile,threading,time,urllib.parse,zipfile
B=sys.argv[1]; os.environ.update(ASAN_OPTIONS='detect_leaks=1',UBSAN_OPTIONS='halt_on_error=1'); esiti=[]
def ok(n,c,d=''): esiti.append(bool(c)); print('ok  ' if c else 'NO  ',n,'' if c else repr(d)[:900],flush=True)
T=tempfile.TemporaryDirectory(dir=pathlib.Path.home(),ignore_cleanup_errors=True); K=pathlib.Path(T.name); R=K/'casa'; D=R/'data'; H=D/'homebrew'
for x in('data','user/app','user/appmeta','system','mnt/sandbox'): (R/x).mkdir(parents=True)
def sh(*a): return subprocess.run(a,cwd=K,check=True,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL).stdout
(K/'e.cnf').write_text('subjectAltName=DNS:prosperostore.net,DNS:github.com\n')
sh('openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout','ca.key','-out','ca.pem','-days','30','-subj','/CN=Prova CA'); sh('openssl','req','-newkey','rsa:2048','-nodes','-keyout','s.key','-out','s.csr','-subj','/CN=prova'); sh('openssl','x509','-req','-in','s.csr','-CA','ca.pem','-CAkey','ca.key','-CAcreateserial','-out','s.pem','-days','30','-extfile','e.cnf')
for k in('uno','due'): sh('openssl','genpkey','-algorithm','ed25519','-out',k)
PUB=sh('openssl','pkey','-in','uno','-pubout','-outform','DER')[-32:].hex(); sha=lambda b:hashlib.sha256(b).hexdigest()
def param(i,v='01.000.000',n='App'): return json.dumps({'titleId':i,'contentVersion':v,'localizedParameters':{'defaultLanguage':'en-US','en-US':{'titleName':n}}}).encode()
def zippa(voci,**k):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
        for n,c in voci: z.writestr(n,c,**k)
    return b.getvalue()
def appz(i,v,extra=(),pre=None): p=f'{i}/' if pre is None else pre; return zippa([(p+'eboot.bin',b'\x7fELF'+v.encode()*50),(p+'sce_sys/param.json',param(i,v)),*[(p+n,c) for n,c in extra]])
APP={}; SITO={}; LOG=[]; SEQ=[10]; FIRMA=['uno']; VIZI={}
def metti(i,z,cat='utilities',**k): APP[k.get('id',i)]=({'id':i,'titleid':i,'status':'available','name':'App '+i[-1],'category':cat,'description':'Fa <b>cose</b>','author':'Tizio','version':'v9','content_version':'01.000.000','format':'zip','size':len(z),'released':'2026-12-01T00:00:00Z','sandbox':'stays','downloads':7,'icon_small':'https://prosperostore.net/api/v1/icons/x-256.png?v=1',**k},z)
def pubblica():
    SITO.clear(); f={}
    for i,(a,z) in APP.items(): f[f'apps/{i}.json']=json.dumps({**a,'artifact_url':f'https://github.com/t/a/releases/download/v1/{i}.zip' if a['status']=='available' else None,'sha256':sha(z),'release_notes':'- novità "vera"'}).encode()
    l=[a for a,_ in APP.values()]; f['index.json']=json.dumps({'schema':3,'apps':[a for a in l if a['id'].startswith('PPSA') and len(a['id'])==9],'shared':[a for a in l if not(a['id'].startswith('PPSA') and len(a['id'])==9)]}).encode()
    m=json.dumps({'commit':'x','files':{k:sha(v) for k,v in f.items()},'schema':3,'sequence':SEQ[0]}).encode(); (K/'m').write_bytes(m); SITO.update(f); SITO['manifest.json']=m; SITO['manifest.sig']=sh('openssl','pkeyutl','-sign','-inkey',FIRMA[0],'-rawin','-in','m'); SITO.update(VIZI)
class S(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(s,*a): pass
    def do_GET(s):
        v=s.path; LOG.append(v); m=re.fullmatch(r'/t/a/releases/download/v1/(.+)\.zip',v); b=APP[m[1]][1] if m else SITO.get(v[8:]) if v.startswith('/api/v1/') else None
        s.send_response(404 if b is None else 200); b=b or b''; s.send_header('Content-Length',str(len(b))); s.send_header('ETag','"a"'); s.end_headers(); s.wfile.write(b); s.close_connection=True
class W(http.server.ThreadingHTTPServer): daemon_threads=True; handle_error=lambda *a:None
w=W(('127.0.0.1',0),S); cx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); cx.load_cert_chain(K/'s.pem',K/'s.key'); w.socket=cx.wrap_socket(w.socket,server_side=True,do_handshake_on_connect=False); threading.Thread(target=w.serve_forever,daemon=True).start()
SM=[]
class M(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def do_POST(s): s.rfile.read(int(s.headers.get('Content-Length') or 0)); SM.append(s.path); s.send_response(200); s.send_header('Content-Length','12'); s.end_headers(); s.wfile.write(b'{"status":0}')
sm=W(('127.0.0.1',0),M); threading.Thread(target=sm.serve_forever,daemon=True).start()
class P:
    def __init__(s,porta=9361,smp=None,*a):
        s.porta=porta; s.p=subprocess.Popen([B,'--radice',str(R),'--porta',str(porta),'--devia',f'127.0.0.1:{w.server_port}','--radice-rete',str(K/'ca.pem'),'--negozio-chiave',PUB,'--sm',str(smp or sm.server_port),*a],stdout=subprocess.PIPE,stderr=subprocess.PIPE); atexit.register(s.p.kill)
        for _ in range(200):
            try:
                if s.http('GET','/api/console')[0]==200: break
            except OSError: pass
            time.sleep(.05)
    def http(s,m,v,b=None,h={}):
        c=http.client.HTTPConnection('127.0.0.1',s.porta,timeout=40); c.request(m,v,b,h); r=c.getresponse(); d=r.read(); c.close()
        try: return r.status,json.loads(d)
        except ValueError: return r.status,d
    def __call__(s,verbo,**k): return s.http('POST','/api/file/'+verbo,'&'.join(f'{a}={urllib.parse.quote(str(b),safe="")}' for a,b in k.items()),{'X-Plancia':'1'})
    def fine(s,i,t=25,stati=('fatto','rotto')):
        f=time.time()+t
        while time.time()<f:
            x=next((x for x in s('coda')[1]['coda'] if x['id']==i),None)
            if not x or x['stato'] in stati: return x
            time.sleep(.03)
        return x
    def app(s,i): r=s('app',app=i); return s.fine(r[1]['id']) if 'id' in r[1] else r[1]
    def chiudi(s): s.http('POST','/api/chiudi',None,{'X-Plancia':'1'}); o,e=s.p.communicate(timeout=30); return s.p.returncode==0 and b'Sanitizer' not in e and b'runtime error' not in e,e.decode()[-1500:]
def foto(c): return {str(p.relative_to(c)):p.read_bytes() for p in sorted(c.rglob('*')) if p.is_file()}
def installata(i,via=None,img=None): (R/'user/app'/i).mkdir(exist_ok=True); (R/'user/app'/i/'mount.lnk').write_text(via or f'/data/homebrew/{i}'); (R/'user/appmeta'/i).mkdir(exist_ok=True); (R/'user/appmeta'/i/'param.json').write_bytes(param(i)); img and (R/'user/app'/i/'mount_img.lnk').write_text(img)
avanzi=lambda:[str(x) for n in('monto','scarichi') if (D/'plancia'/n).exists() for x in (D/'plancia'/n).rglob('*')]+[str(x) for x in (D/'plancia').rglob('*.corso')]
A,E='PPSA90001','PPSA90002'
metti(A,appz(A,'01.000.000',[('assets/dati.bin',b'1'*3_000_000),('vecchio.txt',b'vecchio'),('config.ini',b'di fabbrica'),('vuoto',b'')])); metti('PPSA11453',b'x','store'); metti('PPSA92000',b'x','store'); metti('PPSA83626',b'x'); metti('PPSA90009',b'',status='coming_soon'); metti('FAKE00001',b'x',name='Prefisso "suo"'); metti('PPSA90008',b'x',format='ffpkg'); pubblica(); q=P()
r=q('negozio'); l={x['id']:x for x in r[1].get('app',[])}; ok('il catalogo firmato si legge: fuori i negozi di giochi, i programmi per torrent e quelle non ancora uscite',r[0]==200 and set(l)=={A,'PPSA92000','FAKE00001','PPSA90008'} and l[A]=={'id':A,'c':'utilities','t':A,'n':'App 1','d':'Fa <b>cose</b>','a':'Tizio','v':'v9','r':'2026-12-01T00:00:00Z','s':'stays','cv':'1.00','b':len(APP[A][1]),'p':7,'z':1,'i':'https://prosperostore.net/api/v1/icons/x-256.png?v=1'} and l['FAKE00001']['n']=='Prefisso "suo"',r)
n=len(LOG); q('negozio'); ok('lo tiene a mente: non lo richiede ogni volta',len(LOG)==n,LOG[n:]); r=q('scheda',app=A); ok('la scheda con le novità scritte dall\'autore',r[0]==200 and r[1]['release_notes']=='- novità "vera"',r)
r=[q('scheda',app=i)[1].get('errore') for i in('PPSA11453','PPSA83626','PPSA00000','../index','PPSA90001/x')]+[q('app',app='PPSA11453')[1]]; ok('un negozio di giochi non si installa neanche chiedendolo per codice',r==['non_in_catalogo']*3+['percorso']*2+[{'errore':'non_in_catalogo'}],r)
x=q.app(A); f=foto(H/A); ok('app nuova: arriva intera tra i giochi, apribile, e ShadowMountPlus è avvisato',x.get('stato')=='fatto' and x['n']=='App 1' and x['app']==A and set(f)=={'eboot.bin','sce_sys/param.json','assets/dati.bin','vecchio.txt','config.ini','vuoto'} and f['assets/dati.bin']==b'1'*3_000_000 and all(p.stat().st_mode&0o777==0o777 for p in (H/A).rglob('*')) and '/api/v1/scan' in SM and not avanzi() and not (D/'plancia/prima').exists(),(x,list(f),avanzi()))
installata(A); (H/A/'roms').mkdir(); (H/A/'roms/mio.iso').write_bytes(b'gioco mio'*1000); (H/A/'assets/salvataggio').write_bytes(b'mio'); (H/A/'config.ini').write_bytes(b'cambiato da me')
metti(A,appz(A,'01.002.003',[('assets/dati.bin',b'2'*2_000_000),('nuovo/dentro/x.txt',b'nuovo'),('config.ini',b'di fabbrica 2')]),content_version='01.002.003'); SEQ[0]=11; pubblica(); q('togli',id='finiti')
x=q.app(A); g=foto(H/A); time.sleep(.5); c=[t for t in q.http('GET','/api/console')[1]['titoli'] if t['id']==A][0]
ok('aggiornamento: i file nuovi al posto dei vecchi, quelli miei restano dov\'erano',x.get('stato')=='fatto' and g['assets/dati.bin']==b'2'*2_000_000 and g['nuovo/dentro/x.txt']==b'nuovo' and g['roms/mio.iso']==b'gioco mio'*1000 and g['assets/salvataggio']==b'mio' and 'vecchio.txt' not in g and 'vuoto' not in g and set(g)=={'eboot.bin','sce_sys/param.json','assets/dati.bin','config.ini','nuovo/dentro/x.txt','roms/mio.iso','assets/salvataggio'},(x,list(g)))
p=foto(D/'plancia/prima'/A); ok('le impostazioni sostituite restano da parte, i file grossi no; la versione è quella nuova',p.get('config.ini')==b'cambiato da me' and 'assets/dati.bin' not in p and c['ver']=='1.2.3' and not avanzi(),(list(p),c['ver'],avanzi()))
(R/'mnt/sandbox'/(A+'_000')).mkdir(); r=q('app',app=A)[1]; (R/'mnt/sandbox'/(A+'_000')).rmdir(); ok('con l\'app aperta non la tocca',r=={'errore':'app_aperta'},r)
prima=foto(H/A); (H/A/'blocco').mkdir(); (H/A/'blocco/mio').write_bytes(b'x'); prima=foto(H/A); metti(A,appz(A,'01.003.000',[('assets/dati.bin',b'3'*2_000_000),('assets/aaa_nuovo',b'n'),('blocco',b'file dove io ho una cartella')])); pubblica(); q('togli',id='finiti'); x=q.app(A); ok('se si inceppa a metà torna tutto com\'era',x.get('stato')=='rotto' and x['errore']=='collegamento' and foto(H/A)==prima and not [a for a in avanzi() if 'scarichi' not in a],(x,set(foto(H/A))^set(prima),avanzi())); q('togli',id=x['id']); shutil.rmtree(H/A/'blocco'); ok('e tolto dalla coda non lascia niente',not avanzi(),avanzi())
def prova(i,z,**k): metti(i,z,**k); pubblica(); x=q.app(i); 'id' in x and q('togli',id=x['id']); return x.get('errore') or x.get('stato')
z=appz(E,'1.0'); c0=bytearray(z); c0[c0.find(b'eboot.bin')+20]^=255; b=io.BytesIO(); y=zipfile.ZipFile(b,'w'); [y.writestr(n,c) for n,c in((E+'/eboot.bin',b'x'),(E+'/sce_sys/param.json',param(E)))]; k=zipfile.ZipInfo(E+'/fuga'); k.external_attr=0o120777<<16; y.writestr(k,'/system'); y.close()
bugia=bytearray(zippa([(E+'/eboot.bin',b'x'),(E+'/sce_sys/param.json',param(E)),(E+'/bomba',b'\0'*5_000_000)])); j=bugia.rfind(b'PK\1\2',0,bugia.rfind(b'bomba')); bugia[j+24:j+28]=struct.pack('<I',10)
V=[prova(E,x) for x in(b'non uno zip'*10,z[:-30],bytes(c0),appz(A,'1.0',pre=E+'/'),zippa([(E+'/leggimi.txt',b'x')]),zippa([(E+'/eboot.bin',b'x'),(E+'/sce_sys/param.json',param(E)),(E+'/../../fuori',b'x')]),zippa([(E+'/eboot.bin',b'x'),(E+'/sce_sys/param.json',param(E)),('/data/fuori',b'x')]),b.getvalue(),bytes(bugia),zippa([(E+'/eboot.bin',b'x'),(E+'/sce_sys/param.json',param(E)),('due/eboot.bin',b'x'),('due/sce_sys/param.json',param(E))]))]
ok('zip rotti, di un\'altra app, con strade che escono, collegamenti o bugie sul peso: niente arriva tra i giochi',V==['zip','zip','zip','app_altra','app_manca','zip_nomi','zip_nomi','collegamento','zip','app_manca'] and not (H/E).exists() and not (D/'fuori').exists() and not avanzi(),(V,avanzi()))
b=zippa([('Leggimi.txt',b'x'),('cose/App/eboot.bin',b'e'),('cose/App/sce_sys/param.json',param(E)),('cose/App/a\\b.txt',b'barra')]); r=prova(E,b); ok('l\'app in una sottocartella e con le barre di Windows: prende solo lei',r=='fatto' and set(foto(H/E))=={'eboot.bin','sce_sys/param.json','a/b.txt'},(r,list(foto(H/E)) if (H/E).exists() else ''))
shutil.rmtree(H/E); (H/E).mkdir(); (H/E/'roba mia').write_bytes(b'x'); r=[q('app',app=E)[1]]; shutil.rmtree(H/E); (R/'user/app'/E).mkdir(); (R/'user/app'/E/'app.pkg').write_bytes(b'x'); r.append(q('app',app=E)[1]); (D/'gioco.exfat').write_bytes(b'x'); installata(E,'/mnt/shadowmnt/x','/data/gioco.exfat'); r.append(q('app',app=E)[1]); shutil.rmtree(R/'user/app'/E); shutil.rmtree(R/'user/appmeta'/E); r.append(q('app',app='PPSA90008')[1])
ok('una cartella che non è lei, un pacchetto o un\'immagine: non li tocca e lo dice',[x.get('errore') for x in r]==['esiste','app_pacchetto','app_immagine','zip_tipo'],r)
# interrotto a metà della sostituzione: metà file nuovi, metà vecchi, gli originali da parte
def meta(stato):
    z=appz(A,'01.004.000',[('assets/dati.bin',b'4'*100),('config.ini',b'quattro')]); metti(A,z,content_version='01.004.000'); pubblica(); vecchi=foto(H/A); i='ab'*16; Q=D/'plancia'; shutil.rmtree(Q/'prima',ignore_errors=True); (Q/'prima'/A/'assets').mkdir(parents=True); (Q/'prima'/f'{A}.corso').write_text(i); (H/A/'assets/dati.bin').rename(Q/'prima'/A/'assets/dati.bin'); (H/A/'assets/dati.bin').write_bytes(b'4'*100); (H/A/'config.ini').rename(Q/'prima'/A/'config.ini'); (Q/'scarichi').mkdir(exist_ok=True); (Q/'scarichi'/i).write_bytes(z)
    (Q/'scarichi.txt').write_text('\t'.join([i,str(stato),str(len(z)),str(len(z)),sha(z),'"a"','github.com','','/data/homebrew','App 1','https://github.com/t/a/releases/download/v1/'+A+'.zip',A])+'\n'); return i,vecchi
m=q.chiudi(); i,v=meta(3); q=P(); a=q('coda')[1]['coda']; q('togli',id=i); ok('spento mentre sostituiva, e poi annullato: tornano i file di prima',m[0] and [y['stato'] for y in a]==['pausa'] and foto(H/A)==v and not avanzi(),(m,a,set(foto(H/A))^set(v),avanzi()))
m=q.chiudi(); i,v=meta(6); q=P(); x=q.fine(i); g=foto(H/A); ok('spento mentre sostituiva: riacceso finisce da solo, e gli originali restano quelli veri',m[0] and x and x['stato']=='fatto' and g['assets/dati.bin']==b'4'*100 and g['config.ini']==b'quattro' and g['roms/mio.iso']==v['roms/mio.iso'] and foto(D/'plancia/prima'/A)['config.ini']==v['config.ini'] and not avanzi(),(m,x,avanzi()))
metti(E,appz(E,'1.0',[(f'f/{n}.bin',os.urandom(20000)) for n in range(1500)])); pubblica(); i=q('app',app=E)[1]['id']; x=q.fine(i,stati=('monta',))
while (y:=q('coda')[1]['coda'][-1])['stato']=='monta' and y['fatti']<3_000_000: time.sleep(.01)
q.p.send_signal(signal.SIGKILL); q.p.wait(); q.p.stdout.close(); q.p.stderr.close(); s=(H/E).exists(); q=P(); z=q.fine(i); ok('spento mentre estraeva: tra i giochi non c\'era niente, e riacceso finisce da solo',y['stato']=='monta' and y['b']>30_000_000 and not s and z and z['stato']=='fatto' and len(foto(H/E))==1502 and not avanzi(),(y,s,z,avanzi()))
metti(A,appz(A,'01.005.000')); pubblica(); n=len(LOG); r=q.app(A); ok('il catalogo cambia mentre lo guardo: rilegge le impronte e va avanti',r.get('stato')=='fatto',r)
def catalogo(): global q; m=q.chiudi(); q=P(); return m[0],q('negozio')
FIRMA[0]='due'; pubblica(); r=[catalogo(),(1,q('app',app=E))]; FIRMA[0]='uno'; VIZI['index.json']=SITO['index.json'].replace(b'Tizio',b'Caio!'); pubblica(); r.append(catalogo()); VIZI.clear(); SEQ[0]=9; pubblica(); r.append(catalogo()); SEQ[0]=12; pubblica(); s=catalogo()
ok('firma di un altro, elenco cambiato di nascosto o più vecchio: non si usa niente',[x[1][1] for x in r]==[{'errore':'firma'}]*3+[{'errore':'negozio_vecchio'}] and all(x[0] for x in r) and s[1][0]==200,(r,s[1][0]))
m=q.chiudi(); q=P(9362,1); r=q('negozio')[0],q('app',app=A)[1]; m2=q.chiudi(); ok('senza ShadowMountPlus il catalogo si guarda, ma non si installa',r==(200,{'errore':'sm_spento'}) and m[0] and m2[0],(r,m,m2))
q=P(9363,None,'--lontano','1'); r=[q(v,app=A)[0] for v in('negozio','scheda','app')]; m=q.chiudi(); ok('da fuori senza il codice della TV: niente; memoria pulita',r==[401]*3 and m[0],(r,m))
print(sum(esiti),'su',len(esiti)); sys.exit(not(len(esiti)>=20 and all(esiti)))
