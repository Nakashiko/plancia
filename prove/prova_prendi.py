"""Prove degli scaricamenti: uso prova_prendi.py <plancia-pc>. Un sito https finto (con una sua autorità) che cade, cambia, mente e non sa riprendere; e un Payload Manager finto."""
import atexit,hashlib,http.client,http.server,json,os,pathlib,re,signal,ssl,subprocess,sys,tempfile,threading,time,urllib.parse
B=sys.argv[1]; os.environ.update(ASAN_OPTIONS='detect_leaks=1',UBSAN_OPTIONS='halt_on_error=1'); esiti=[]
def ok(n,c,d=''): esiti.append(bool(c)); print('ok  ' if c else 'NO  ',n,'' if c else repr(d)[:900],flush=True)
T=tempfile.TemporaryDirectory(dir=pathlib.Path.home(),ignore_cleanup_errors=True); K=pathlib.Path(T.name); R=K/'casa'; D=R/'data'
for x in('data/homebrew','data/pldmgr','user/app','user/appmeta','system','mnt'): (R/x).mkdir(parents=True)
def sh(*a): subprocess.run(a,cwd=K,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
(K/'e.cnf').write_text('subjectAltName=DNS:github.com,DNS:api.github.com,DNS:*.esempio.it\n')
sh('openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout','ca.key','-out','ca.pem','-days','30','-subj','/CN=Prova CA'); sh('openssl','req','-newkey','rsa:2048','-nodes','-keyout','s.key','-out','s.csr','-subj','/CN=prova'); sh('openssl','x509','-req','-in','s.csr','-CA','ca.pem','-CAkey','ca.key','-CAcreateserial','-out','s.pem','-days','30','-extfile','e.cnf')
F={'grande.bin':os.urandom(9_000_000),'piccolo.elf':b'\x7fELF'+os.urandom(3000),'vuoto.txt':b''}; F['cambia.bin']=os.urandom(5_000_000); LOG=[]; STATO={'cadi':{},'segno':{'cambia.bin':'uno'},'lento':0,'guasti':0}; sha=lambda b:hashlib.sha256(b).hexdigest()
def assets(l): return [{'name':n,'size':len(F[n]),'digest':'sha256:'+(sha(F[n]) if n!='bugia' else '0'*64),'browser_download_url':f'https://github.com/tizio/app/releases/download/v1.2/{n}','uploader':{'name':'ingannevole','size':1}} for n in l]
class S(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(s,*a): pass
    def dai(s,n,b,**h):
        s.send_response(n); s.send_header('Content-Length',str(len(b)))
        for k,v in h.items(): s.send_header(k.replace('_','-'),v)
        s.end_headers(); s.wfile.write(b); s.close_connection=True
    def do_GET(s):
        h=s.headers['Host']; v=s.path; LOG.append((h,v,s.headers.get('Range'),s.headers.get('If-Range'),s.headers.get('User-Agent'),dict(s.headers)))
        if h=='api.github.com':
            if v=='/repos/tizio/app/releases/latest': return s.dai(200,json.dumps({'author':{'tag_name':'no','assets':[]},'body':'finto "assets":[{"name":"trappola"}] \\ {','tag_name':'v1.2','published_at':'2026-12-20T10:00:00Z','assets':assets(['grande.bin','piccolo.elf'])}).encode())
            if v=='/repos/caio/prova/releases/latest' or v=='/repos/niente/qui/releases/latest': return s.dai(404,b'{}')
            if v=='/repos/caio/prova/releases?per_page=1': return s.dai(200,json.dumps([{'tag_name':'beta3','published_at':'2026-12-21T10:00:00Z','assets':assets(['piccolo.elf'])}]).encode())
            if v=='/repos/niente/qui/releases?per_page=1': return s.dai(200,b'[]')
            if v=='/repos/Nakashiko/plancia/releases/latest': return s.dai(STATO.get('nu',200),json.dumps({'tag_name':STATO.get('nuv','v9.1'),'published_at':'2026-12-31T10:00:00Z','body':STATO.get('nun','- Prima \u00e8\n- Seconda'),'assets':[]}).encode())
            if v=='/repos/troppe/volte/releases/latest': return s.dai(403,b'{"message":"API rate limit exceeded"}')
            return s.dai(404,b'{}')
        if h=='github.com':
            m=re.fullmatch('/tizio/app/releases/download/v1.2/(.+)',v); return s.dai(302,b'',Location=f'https://cdn.esempio.it/f/{m[1]}?firma=abc') if m else s.dai(404,b'')
        if v=='/giro': return s.dai(302,b'',Location='/giro')
        if v=='/insicuro': return s.dai(302,b'',Location='http://cdn.esempio.it/f/piccolo.elf')
        if v=='/casa': return s.dai(302,b'',Location='https://192.168.1.1/x')
        if v=='/relativo': return s.dai(301,b'',Location='f/piccolo.elf')
        if v=='/pagina': return s.dai(200,b'<html>ciao</html>',Content_Type='text/html; charset=utf-8')
        if v=='/guasto':
            STATO['guasti']+=1
            if STATO['guasti']<3: return s.dai(500,b'')
            return s.dai(200,b'finalmente')
        if v=='/nome': return s.dai(200,b'x'*10,Content_Disposition="attachment; filename=\"a.zip\"; filename*=UTF-8''citt%C3%A0%2F..%2Fvia.zip")
        if v=='/pezzi':
            s.send_response(200); s.send_header('Transfer-Encoding','chunked'); s.end_headers(); b=F['grande.bin'][:300_000]
            for i in range(0,len(b),7001): c=b[i:i+7001]; s.wfile.write(b'%x;nota=1\r\n'%len(c)+c+b'\r\n')
            s.wfile.write(b'0\r\nCoda: si\r\n\r\n'); s.close_connection=True; return
        if v=='/tronco':
            s.send_response(200); s.send_header('Transfer-Encoding','chunked'); s.end_headers(); s.wfile.write(b'64\r\n'+b'y'*50); s.wfile.flush(); s.connection.close(); s.close_connection=True; return
        m=re.fullmatch(r'/(f|sr)/([^?]+)(\?.*)?',v)
        if not m or m[2] not in F: return s.dai(404,b'')
        b=F[m[2]]; seg='"%s"'%STATO['segno'].get(m[2],'fisso'); r=s.headers.get('Range'); da=0
        if m[1]=='f' and r and s.headers.get('If-Range') in (None,seg): da=int(r[6:-1])
        s.send_response(206 if da else 200); s.send_header('Content-Length',str(len(b)-da)); s.send_header('Content-Type','application/octet-stream')
        if m[1]=='f': s.send_header('ETag',seg)
        if da: s.send_header('Content-Range',f'bytes {da}-{len(b)-1}/{len(b)}')
        s.end_headers(); s.close_connection=True; fine=len(b); c=STATO['cadi'].get(m[2],0)
        if c: STATO['cadi'][m[2]]=c-1; fine=min(len(b),da+2_500_000)
        try:
            for i in range(da,fine,65536):
                s.wfile.write(b[i:min(i+65536,fine)])
                if STATO['lento']: time.sleep(STATO['lento'])
            if fine<len(b): s.connection.close()
        except OSError: pass
class W(http.server.ThreadingHTTPServer): daemon_threads=True; handle_error=lambda *a:None
w=W(('127.0.0.1',0),S); cx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); cx.load_cert_chain(K/'s.pem',K/'s.key'); w.socket=cx.wrap_socket(w.socket,server_side=True,do_handshake_on_connect=False); threading.Thread(target=w.serve_forever,daemon=True).start()
PM=[]; CAT={'sources':[{'id':'default','name':'Uff','url':'https://cat.esempio.it/p.json','payloads':[{'id':'alfa','name':'Alfa','version':'v2'}]}]}
class M(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def fai(s):
        b=s.rfile.read(int(s.headers.get('Content-Length') or 0)); PM.append((s.command,s.path,s.headers.get('X-PLDMGR-Request'),b)); n,o=200,{'ok':True,'version':'v2'}
        if s.path=='/repository_payloads': o=CAT
        if 'id=rotto' in s.path: n,o=400,{'ok':False,'message':'Download failed'}
        o=json.dumps(o).encode(); s.send_response(n); s.send_header('Content-Length',str(len(o))); s.end_headers(); s.wfile.write(o)
    do_GET=do_POST=fai
pm=W(('127.0.0.1',0),M); threading.Thread(target=pm.serve_forever,daemon=True).start()
class P:
    def __init__(s,porta=9341,*a):
        s.porta=porta; s.p=subprocess.Popen([B,'--radice',str(R),'--porta',str(porta),'--devia',f'127.0.0.1:{w.server_port}','--radice-rete',str(K/'ca.pem'),'--pm',str(pm.server_port),*a],stdout=subprocess.PIPE,stderr=subprocess.PIPE); atexit.register(s.p.kill)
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
    def voce(s,i): return next((x for x in s('coda')[1]['coda'] if x['id']==i),None)
    def fine(s,i,t=25,stati=('fatto','rotto')):
        f=time.time()+t
        while time.time()<f:
            x=s.voce(i)
            if not x or x['stato'] in stati: return x
            time.sleep(.05)
        return x
    def metti(s,url,nome,**k): r=s('accoda',url=url,nome=nome,**k); return r[1].get('id') or r
    def chiudi(s): s.http('POST','/api/chiudi',None,{'X-Plancia':'1'}); o,e=s.p.communicate(timeout=30); return s.p.returncode==0 and b'Sanitizer' not in e and b'runtime error' not in e,e.decode()[-1500:]
C='https://cdn.esempio.it'; q=P(); pezzi=lambda:[x for x in (D/'plancia/scarichi').glob('*')] if (D/'plancia/scarichi').exists() else []
r=q('coda'); ok('coda vuota, e finché non si chiede niente non si collega a niente e non scrive niente',r==(200,{'v':0,'serie':'/data/downloads','salvata':True,'coda':[]}) and not LOG and not (D/'plancia/scarichi.txt').exists() and not (D/'downloads').exists(),(r,LOG))
r=q('guarda',url='https://github.com/tizio/app'); ok('una pagina GitHub: versione, data e file veri, con peso e impronta',r[0]==200 and r[1]['ver']=='v1.2' and r[1]['data']=='2026-12-20' and not r[1]['prova'] and [(x['n'],x['b'],x['sha']) for x in r[1]['file']]==[(n,len(F[n]),sha(F[n])) for n in('grande.bin','piccolo.elf')],r); G=r[1]['file']
r=[q('guarda',url='https://github.com/tizio/app'+x)[0] for x in('/','.git','/releases','/releases/latest')]; ok('le altre forme della stessa pagina',r==[200]*4,r)
r=q('guarda',url='https://github.com/caio/prova'); ok('solo versioni di prova: lo dice',r[0]==200 and r[1]['prova'] and r[1]['ver']=='beta3',r)
r=[q('guarda',url=u)[1].get('errore') for u in('https://github.com/niente/qui','https://github.com/troppe/volte',C+'/pagina',C+'/manca','http://cdn.esempio.it/x','ftp://x.it/a','https://192.168.1.1/a','https://localhost/a','https://a.esempio.it:8443/a','https://tizio@a.esempio.it/a','https://altro.sito.it/a',C+'/giro',C+'/insicuro',C+'/casa')]
ok('ogni guaio ha il suo nome',r==['nessuna_versione','troppe_richieste','pagina','non_trovato','insicuro','indirizzo','indirizzo','indirizzo','indirizzo','indirizzo','certificato','rinvii','insicuro','indirizzo'],r)
r=q('guarda',url=C+'/nome'),q('guarda',url=C+'/relativo'); ok('il nome del file non può portare in un\'altra cartella',r[0][1]=={'tipo':'file','n':'città_.._via.zip','b':10,'sito':'cdn.esempio.it','riprende':False} and r[1][1]['n']=='relativo' and r[1][1]['b']==len(F['piccolo.elf']),r)
i=q.metti(G[0]['url'],G[0]['n'],sha=G[0]['sha'],b=G[0]['b']); x=q.fine(i); ok('scarica in /data/downloads, che nasce da sola: identico',x and x['stato']=='fatto' and (D/'downloads/grande.bin').read_bytes()==F['grande.bin'] and (D/'downloads/grande.bin').stat().st_mode&0o777==0o777 and not pezzi(),x)
i=q.metti(G[0]['url'],G[0]['n']); x=q.fine(i); ok('lo stesso di nuovo: gli dà un altro nome, non lo copre',x['stato']=='fatto' and x['n']=='grande 2.bin' and (D/'downloads/grande 2.bin').read_bytes()==F['grande.bin'],x)
LOG.clear(); STATO['cadi']['grande.bin']=2; i=q.metti(C+'/f/grande.bin','cade.bin',via='/data/homebrew',sha=sha(F['grande.bin'])); x=q.fine(i); l=[a[2] for a in LOG if 'grande' in a[1]]; ok('la rete cade due volte: riprende dal byte giusto e il file è identico',x['stato']=='fatto' and l==[None,'bytes=2500000-','bytes=5000000-'] and (D/'homebrew/cade.bin').read_bytes()==F['grande.bin'],(x,l))
LOG.clear(); STATO['cadi']['cambia.bin']=1; i=q.metti(C+'/f/cambia.bin','cambia.bin')
while not (x:=q.voce(i))['errore'] and x['stato']!='fatto': time.sleep(.02)
F['cambia.bin']=os.urandom(4_000_000); STATO['segno']['cambia.bin']='due'; x=q.fine(i); ok('se il file sul sito è cambiato ricomincia, non incolla due metà diverse',x['stato']=='fatto' and (D/'downloads/cambia.bin').read_bytes()==F['cambia.bin'] and LOG[-1][3]=='"uno"',(x,[a[1:4] for a in LOG]))
LOG.clear(); STATO['cadi']['grande.bin']=1; i=q.metti(C+'/sr/grande.bin','senza.bin'); x=q.fine(i); ok('un sito che non sa riprendere: ricomincia da capo',x['stato']=='fatto' and [a[2] for a in LOG]==[None,None] and (D/'downloads/senza.bin').read_bytes()==F['grande.bin'],(x,[a[1:3] for a in LOG]))
i=q.metti(C+'/f/piccolo.elf','bugia.elf',sha='0'*64); x=q.fine(i); ok('impronta sbagliata: il file non arriva, e non ne resta niente',x['stato']=='rotto' and x['errore']=='impronta' and not (D/'downloads/bugia.elf').exists() and not pezzi(),(x,pezzi())); q('togli',id=i)
i=q.metti(C+'/pezzi','pezzi.bin'); x=q.fine(i); ok('lunghezza non dichiarata: arriva intero',x['stato']=='fatto' and x['b']==300_000 and (D/'downloads/pezzi.bin').read_bytes()==F['grande.bin'][:300_000],x)
i=q.metti(C+'/guasto','guasto.txt'); x=q.fine(i); ok('sito guasto per un po\': riprova da solo',x['stato']=='fatto' and (D/'downloads/guasto.txt').read_bytes()==b'finalmente',x)
i=q.metti(C+'/f/vuoto.txt','vuoto.txt'); x=q.fine(i); ok('un file vuoto è un file',x['stato']=='fatto' and (D/'downloads/vuoto.txt').stat().st_size==0,x)
i=q.metti(C+'/tronco','tronco.bin'); time.sleep(1); x=q.voce(i); ok('interrotto a metà senza dirlo: non lo dà per buono',x['stato']!='fatto' and x['errore']=='rete' and not (D/'downloads/tronco.bin').exists(),x); q('togli',id=i)
i=q.metti(C+'/manca','manca.bin'); x=q.fine(i); ok('un file che non c\'è più: lo dice subito',x['stato']=='rotto' and x['errore']=='non_trovato',x); q('togli',id=i)
r=[q('accoda',url=C+'/f/piccolo.elf',nome=n,via=v)[1].get('errore') for n,v in(('a.bin','/system'),('a.bin','/data/pldmgr'),('a.bin','/data/plancia'),('a.bin','/user/app'),('a.bin','/data/nonce'),('a.bin','/data/../system'),('../a.bin','/data'),('a/b','/data'),('','/data'),('a\nb','/data'))]; ok('non scrive dove File non può scrivere',r==['sistema','protetto','protetto','sistema','sparito','percorso','nome','nome','nome','nome'],r)
r=q('accoda',url=C+'/f/piccolo.elf',nome='a.bin',b=10**15)[1]; ok('se non ci sta lo dice prima',r=={'errore':'spazio'},r)
STATO['lento']=.03; LOG.clear(); i=q.metti(C+'/f/grande.bin','pausa.bin',sha=sha(F['grande.bin'])); j=q.metti(C+'/f/piccolo.elf','dopo.elf')
while q.voce(i)['fatti']<2_000_000: time.sleep(.03)
z=q('coda')[1]; r=q('accoda',url=C+'/f/grande.bin',nome='pausa.bin')[1]; ok('uno alla volta, con la velocità; lo stesso due volte no',[y['stato'] for y in z['coda'] if y['id'] in(i,j)]==['prende','aspetta'] and z['v']>=0 and r=={'errore':'gia_in_coda'},(z,r))
q('pausa',id=i); x=q.fine(i,stati=('pausa',)); y=q.fine(j); a=q.voce(i)['fatti']; time.sleep(.5); ok('in pausa si ferma davvero e passa al prossimo',x['stato']=='pausa' and y['stato']=='fatto' and q.voce(i)['fatti']==a and 0<a<9_000_000,(x,y))
q('riprendi',id=i)
while q.voce(i)['fatti']<a+1_500_000: time.sleep(.03)
q.p.send_signal(signal.SIGKILL); q.p.wait(); q.p.stdout.close(); q.p.stderr.close(); n=len(LOG); s=[l for l in (D/'plancia/scarichi.txt').read_text('utf8').splitlines() if i in l]; ok('spento di colpo: la coda è sul disco',len(s)==1 and pezzi() and not (D/'downloads/pausa.bin').exists(),s)
sicuri=int(s[0].split('\t')[3]); STATO['lento']=0; q=P(); x=q.fine(i); l=[a[2] for a in LOG[n:]]; ok('riacceso: riprende da solo da un punto sicuro (non da zero) e il file è identico',x and x['stato']=='fatto' and 0<sicuri==a and l==[f'bytes={sicuri}-'] and (D/'downloads/pausa.bin').read_bytes()==F['grande.bin'] and not pezzi(),(x,l,sicuri))
STATO['lento']=.03; n=len(LOG); i=q.metti(C+'/f/grande.bin','chiuso.bin')
while q.voce(i)['fatti']<2_000_000: time.sleep(.03)
r=q.chiudi(); l=(D/'plancia/scarichi.txt').read_text('utf8'); f=int([a for a in l.splitlines() if i in a][0].split('\t')[3]); STATO['lento']=0; q=P(); x=q.fine(i); ok('chiuso a metà e riaperto: non perde un byte, memoria pulita',r[0] and f>=2_000_000 and LOG[-1][2]==f'bytes={f}-' and (D/'downloads/chiuso.bin').read_bytes()==F['grande.bin'],(r,x,f,LOG[-1][2]))
STATO['lento']=.03; i=q.metti(C+'/f/grande.bin','via.bin')
while q.voce(i)['fatti']<1_000_000: time.sleep(.03)
q('togli',id=i); x=q.fine(i); ok('annullato mentre scende: sparisce, e sul disco non resta niente',x is None and not pezzi() and not (D/'downloads/via.bin').exists(),(x,pezzi())); STATO['lento']=0
i=q.metti(C+'/f/piccolo.elf','prog.elf'); q.fine(i); q('togli',id='finiti'); ok('togli i finiti: la lista si svuota, i file restano',q('coda')[1]['coda']==[] and (D/'downloads/prog.elf').exists() and not (D/'plancia/scarichi.txt').exists(),q('coda'))
# al posto del file d'appoggio c'è una cartella piena: la coda non si può scrivere
X=D/'plancia/scarichi.txt.n'; X.mkdir(); (X/'a').write_text('a'); n=len(LOG); r=q('accoda',url=C+'/f/piccolo.elf',nome='mai.elf'); time.sleep(.4); ok('se la coda non si salva, non dice di aver aggiunto: lo rifiuta e non scarica',r==(409,{'errore':'non_salvata'}) and q('coda')[1]['coda']==[] and len(LOG)==n and not (D/'downloads/mai.elf').exists(),(r,q('coda'),LOG))
(X/'a').unlink(); X.rmdir(); STATO['lento']=.03; i=q.metti(C+'/f/grande.bin','salvo.bin'); prima=(D/'plancia/scarichi.txt').read_text('utf8'); X.mkdir(); (X/'a').write_text('a'); r=q('pausa',id=i); x=q.fine(i,stati=('pausa',)); a=q('coda')[1]['salvata']; intera=(D/'plancia/scarichi.txt').read_text('utf8')
ok('se smette di salvarsi dopo, lo dice e quella di prima resta intera',a is False and x['stato']=='pausa' and i in intera and intera.count('\n')==1,(r,a,x,intera)); (X/'a').unlink(); X.rmdir(); a=q('coda')[1]['salvata']; l=(D/'plancia/scarichi.txt').read_text('utf8').split('\t'); ok('appena si può, si salva da sola',a is True and l[0]==i and l[1]=='3',(a,l)); STATO['lento']=0; q('togli',id=i)
# è uscita una Plancia nuova? Una domanda al giorno, che si può spegnere
def nuova(p,chiave='',**c):
    h=http.client.HTTPConnection('127.0.0.1',p.porta,timeout=30); h.request('POST','/api/nuova',urllib.parse.urlencode(c),{'X-Plancia':'1','X-Chiave':chiave}); r=h.getresponse(); b=r.read(); h.close(); return r.status,json.loads(b)
quante=lambda:sum('Nakashiko/plancia' in a[1] for a in LOG); NF=D/'plancia/nuova'; ok('finché nessuno apre la pagina, non chiede niente a GitHub',quante()==0 and not NF.exists(),LOG)
l=[]; t=[threading.Thread(target=lambda:l.append(nuova(q))) for _ in range(4)]; [a.start() for a in t]; [a.join() for a in t]; ok('versione, giorno e novità; quattro pagine insieme fanno una domanda sola',l==[(200,{'controlla':True,'ver':'v9.1','data':'2026-12-31','note':'- Prima è\n- Seconda'})]*4 and quante()==1,(l,quante()))
q.chiudi(); q=P(); r=nuova(q); ok('riavviata: se lo ricorda e non richiede',r==l[0] and quante()==1,(r,quante()))
def ieri(g=1):
    a,b=NF.read_text('utf8').split('\n',1); c=a.split('\t'); c[1]=str(int(time.time()-g*86400-5)); q.chiudi(); NF.write_text('\t'.join(c)+'\n'+b,'utf8'); return P()
q=ieri(); STATO.update(nuv='v9.2',nun='- '+'parola è '*6000); r=nuova(q); ok('il giorno dopo richiede; novità lunghissime non fanno danni',r[0]==200 and r[1]['ver']=='v9.2' and len(r[1]['note'].encode())<8000 and quante()==2,(r[0],r[1].get('ver'),quante()))
q=ieri(); STATO['nu']=403; r=nuova(q); r=nuova(q); ok('GitHub rifiuta: tiene quello che sapeva e per oggi non insiste',r[1]['ver']=='v9.2' and quante()==3,(r[1]['ver'],quante())); STATO['nu']=200
q=ieri(); STATO['nuv']='v9<b>'; r=nuova(q); ok('una versione scritta male si ignora',r[1]['ver']=='v9.2' and quante()==4,r[1]['ver']); STATO.update(nuv='v9.3',nun='- Ok')
q=ieri(-3); r=nuova(q); ok('se l\'orologio era avanti non resta bloccato',r[1]['ver']=='v9.3' and quante()==5,(r,quante()))
r=nuova(q,controlla='no'); q=ieri(); s=nuova(q); ok('spento: resta spento anche dopo un riavvio, e non chiede più',r[1]['controlla'] is False and s[1]['controlla'] is False and quante()==5,(r,s,quante()))
r=nuova(q,controlla='si'); ok('riacceso: chiede subito',r[1]['controlla'] is True and quante()==6,(r,quante())); r=nuova(q,controlla='boh'); ok('una scelta senza senso si rifiuta',r[0]==400,r)
X2=D/'plancia/nuova.n'; X2.mkdir(); (X2/'a').write_text('a'); r=nuova(q,controlla='no'); s=nuova(q); ok('se la scelta non si salva, lo dice e non cambia',r==(409,{'errore':'non_salvata'}) and s[1]['controlla'] is True,(r,s)); q=ieri(); nuova(q); ok('se non può ricordarsi di aver chiesto, non chiede',quante()==6,quante()); (X2/'a').unlink(); X2.rmdir()
q.chiudi(); NF.write_bytes(b'\xff\x00rotto\t\t\t'); q=P(); r=nuova(q); ok('una nota rovinata non fa danni',r[1]['ver']=='v9.3',r); q.chiudi(); q=P(9341,'--lontano','1'); r=nuova(q),nuova(q,controlla='no'); ok('da fuori senza codice si legge ma non si cambia',r[0][0]==200 and r[1]==(401,{'errore':'chiave'}),r); q.chiudi()
n=quante(); NF.unlink(); q=P(9345,'--devia','127.0.0.1:1'); r=nuova(q),nuova(q); ok('senza Internet: nessun errore, nessuna versione',[a[1]['ver'] for a in r]==['',''] and NF.read_text('utf8').split('\t')[1]=='0',(r,NF.read_text('utf8'))); r=q.chiudi(); ok('memoria pulita, dopo le versioni nuove',r[0],r[1]); q=P()
r=q('catalogo'); ok('il catalogo è quello di Payload Manager',r==(200,CAT),r)
PM.clear(); r=q('installa',prog='alfa',da='https://cat.esempio.it/p.json?a=1&mode=x'); u=urllib.parse.urlparse(PM[0][1]); ok('installa: lo chiede a Payload Manager, con il suo permesso e senza toccare altro',r[1]['ok'] and PM[0][0]=='POST' and PM[0][2]=='1' and urllib.parse.parse_qs(u.query)=={'mode':['replace'],'id':['alfa'],'source_url':['https://cat.esempio.it/p.json?a=1&mode=x']},(r,PM))
r=[q('installa',prog=a,da='https://cat.esempio.it/p.json')[1] for a in('pldmgr','a&b','../x','rotto')]; ok('installa: non aggiorna Payload Manager da sotto i piedi, e riporta i suoi rifiuti',r==[{'errore':'pm_da_solo'},{'errore':'percorso'},{'errore':'percorso'},{'ok':False,'message':'Download failed'}],r)
PM.clear(); (D/'finto.elf').write_bytes(b'ciao'); r=q('in_pm',via='/data/downloads/prog.elf'),q('in_pm',via='/data/finto.elf'),q('in_pm',via='/data/downloads/grande.bin'),q('in_pm',via='/system/x.elf'); ok('consegna un programma a Payload Manager, solo se è un programma',r[0][0]==200 and len(PM)==1 and PM[0][1]=='/manage:upload?mode=replace&filename=prog.elf' and PM[0][3]==F['piccolo.elf'] and [a[1]['errore'] for a in r[1:]]==['non_programma','non_programma','sistema'],(r,[a[:3] for a in PM]))
ok('non dice a nessuno chi sei: solo il nome del programma',len(LOG)>3 and {a[4] for a in LOG}=={'Plancia/'+re.search(r'VERSIONE "([^"]+)"',(pathlib.Path(__file__).resolve().parents[1]/'src/lettore.h').read_text('utf8'))[1]} and all(set(a[5])<={'Host','User-Agent','Accept','Accept-Encoding','Connection','Range','If-Range'} for a in LOG),LOG[-1:])
r=q.chiudi(); ok('memoria pulita',r[0],r[1]); q=P(9342,'--lontano','1','--pm','1'); r=[q(v,url=C+'/f/piccolo.elf',nome='a')[0] for v in('coda','guarda','accoda','pausa','riprendi','togli','catalogo','installa','in_pm')]; ok('da fuori senza il codice della TV: niente',r==[401]*9,r); q.chiudi()
q=P(9343,'--pm','1'); r=q('catalogo'); ok('Payload Manager spento: lo dice',r==(409,{'errore':'pm_spento'}),r); (D/'plancia/scarichi.txt').write_text('rotto\n'+'a'*32+'\t0\t5\t0\t\t\t\t\t/data\t../x\thttps://a.it/b\n'+'\t'*40+'\n'); r=q.chiudi(); q=P(9343); ok('una coda rovinata sul disco non fa danni',q('coda')[1]['coda']==[] and r[0],r); r=q.chiudi(); ok('memoria pulita, alla fine',r[0],r[1])
(D/'plancia/scarichi.txt').write_text('\t'.join(['c'*32,'3','3004','0','','','cdn.esempio.it','','/data/downloads','vecchia coda.elf',C+'/f/piccolo.elf'])+'\n'); q=P(9344); a=q('coda')[1]['coda']; q('riprendi',id='c'*32); x=q.fine('c'*32); r=q.chiudi(); ok('una coda lasciata dalla 0.11 si riprende',len(a)==1 and a[0]['stato']=='pausa' and x['stato']=='fatto' and (D/'downloads/vecchia coda.elf').read_bytes()==F['piccolo.elf'] and r[0],(a,x,r))
print(sum(esiti),'su',len(esiti)); sys.exit(not(len(esiti)>=40 and all(esiti)))
