"""Servizio versioni di Plancia: dato il file versione indicato da un gioco, risponde con l'ultima pubblicata da Sony.
Parla solo con sgst.prod.dl.playstation.net e accetta solo il certificato di Sony salvato qui accanto. Non registra chi chiede né cosa: l'indirizzo di chi chiama resta in memoria un minuto, solo per contare le richieste.
uso: python fonte.py [indirizzo] [porta]      POST /versioni {"giochi":[{"id":"PPSA00000","uri":"https://..."}]}
                                              POST /programmi {"programmi":[["breeze","Breeze"], ...]}: i nomi di ognuno; risponde nello stesso ordine
Per i programmi guarda il catalogo pubblico di Payload Manager e le pagine GitHub degli autori che conosce, e nessun altro indirizzo."""
import email.utils,http.server,json,pathlib,re,ssl,sys,threading,time,urllib.error,urllib.parse,urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
CTX=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); CTX.set_ciphers('DEFAULT@SECLEVEL=0'); CTX.verify_flags&=~ssl.VERIFY_X509_STRICT; CTX.load_verify_locations(pathlib.Path(__file__).with_name('sony-radice.pem'))
URI=re.compile(r'https://sgst\.prod\.dl\.playstation\.net/sgst/prod/00/np/([A-Z]{4}\d{5})_00/[0-9a-f-]{36}-version\.xml'); ID=re.compile(r'[A-Z]{4}\d{5}')
CASSETTO={}; CHIAVE=threading.Lock(); SQUADRA=ThreadPoolExecutor(6); BUONO,ROTTO=6*3600,300
class Fermo(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k): return None
APRI=urllib.request.build_opener(urllib.request.ProxyHandler({}),Fermo,urllib.request.HTTPSHandler(context=CTX))
def leggi(b,cod,data=''):
    if b'<!DOCTYPE' in b or b'<!ENTITY' in b: raise ValueError('xml inatteso')
    r=ET.fromstring(b)
    if r.get('nptitleid')!=cod+'_00': raise ValueError('risposta di un altro gioco')
    for a in r.findall('app_tag'):
        for p in a.findall('package'):
            v=p.get('content_ver','')
            if p.get('selective')=='true' or p.find('distro_entitlement') is not None or p.find('distro_predownload') is not None or not re.fullmatch(r'\d\d\.\d{3}\.\d{3}',v): continue   # prove riservate e pre-download: non ancora uscite
            f=p.get('system_ver','')
            return {'ver':v,'data':data,'fw':int(f) if f.isdigit() and int(f)<2**32 else 0}
    return {'errore':'nessuna versione pubblica'}
def una(cod,uri):
    ora=time.time()
    with CHIAVE:
        x=CASSETTO.get(uri)
        if x and ora<x[0]: return x[1]
    try:
        with APRI.open(urllib.request.Request(uri,headers={'User-Agent':'Mozilla/5.0'}),timeout=10) as r: b=r.read(1_000_001); quando=r.headers.get('Last-Modified')
        if len(b)>1_000_000: raise ValueError('troppo grande')
        # il giorno in cui Sony ha pubblicato il file; il nome "_Import..." dice solo quando il pacchetto è stato caricato, anche settimane prima
        e=leggi(b,cod,email.utils.parsedate_to_datetime(quando).strftime('%Y-%m-%d') if quando else ''); t=BUONO
    except Exception as k: e,t={'errore':type(k).__name__},ROTTO
    with CHIAVE:
        if len(CASSETTO)>20000: CASSETTO.clear()
        CASSETTO[uri]=(ora+t,e)
    return e
NOTE=pathlib.Path(__file__).with_name('note.json'); VER=re.compile(r'\d\d\.\d{3}\.\d{3}'); LETTE=[None,{}]
def controlla(n):
    for cod,g in n.items():
        assert ID.fullmatch(cod) and VER.fullmatch(g['da']); prima=g['da']
        for t in g['tappe']:
            assert VER.fullmatch(t['ver']) and t['ver']>prima and re.fullmatch(r'20\d\d-\d\d-\d\d',t['data']) and t['fonte'],(cod,t['ver']); prima=t['ver']
            assert all(u.startswith('https://') for u in (t['url'],t.get('via','https://'))) and all(t[l] and t['titolo'][l] and all(isinstance(x,str) for x in t[l]) for l in ('it','en')) and len(t['it'])==len(t['en']),(cod,t['ver'])
    return n
def note(cod,ultima):
    """Le tappe conosciute fino all'ultima pubblicata; il file si rilegge quando cambia, e se è sbagliato resta quello di prima."""
    try:
        q=NOTE.stat().st_mtime_ns
        if q!=LETTE[0]: LETTE[0]=q; LETTE[1]=controlla(json.loads(NOTE.read_text('utf-8')))
    except Exception as k: print('note.json non valido:',repr(k),flush=True)
    g=LETTE[1].get(cod); return {'note':{'da':g['da'],'tappe':[t for t in g['tappe'] if t['ver']<=ultima]}} if g else {}
GIT=urllib.request.build_opener(urllib.request.ProxyHandler({}),Fermo); CATALOGO='https://itsplk.github.io/ps5-payloads-mirror/payloads_v2.json'; REPO=re.compile(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.{1,2}(?:/|$))[A-Za-z0-9_.-]{1,100}')
AUTORI=pathlib.Path(__file__).with_name('programmi.json'); ICONE=AUTORI.with_name('icone.json')   # le icone delle repo che non sono nel catalogo, ridotte a 128 punti
DISEGNO=re.compile(r'data:image/(?:png|jpeg|webp|svg\+xml);base64,[A-Za-z0-9+/=]{20,60000}')
def leggi_icone(b): return {k:v for k,v in json.loads(b)['icons'].items() if isinstance(v,str) and DISEGNO.fullmatch(v)}
piatto=lambda s: re.sub(r'[^a-z0-9]','',s.lower())
def cassetto(k,fa):
    ora=time.time()
    with CHIAVE:
        x=CASSETTO.get(k)
        if x and ora<x[0]: return x[1]
    try: e,t=fa(),BUONO
    except Exception as z: e,t=(x[1] if x else None),ROTTO   # se la fonte cade per un po' resta l'ultima risposta buona
    with CHIAVE: CASSETTO[k]=(ora+t,e)
    return e
def prendi(u,n):
    with GIT.open(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=10) as r: b=r.read(n+1)
    if len(b)>n: raise ValueError('troppo grande')
    return b
def leggi_catalogo(b):
    o={}
    for x in json.loads(b)['payloads']:
        if not all(isinstance(x.get(k),str) for k in ('id','name','version','source')): continue
        m=re.fullmatch(r'https://github\.com/('+REPO.pattern+r')/releases/?',x['source']); d=x.get('last_update','')
        v={'nome':x['name'][:80],'ver':x['version'][:40],'data':d if isinstance(d,str) and re.fullmatch(r'20\d\d-\d\d-\d\d',d) else '','repo':m[1] if m else '','icona':x.get('icon_key') if isinstance(x.get('icon_key'),str) else ''}
        for n in (x['name'],x['id']): o[piatto(n)]=v
    return o
def dal_tag(t):
    m=re.search(r'(?:^|[^A-Za-z0-9.])[vV]?(\d+(?:\.\d+)+[A-Za-z0-9.-]*)$|^[vV]?(\d+[A-Za-z0-9.-]*)$',t); return (m[1] or m[2]) if m else ''
def autore(repo,spostata=False):
    """L'ultima versione stabile: il rinvio di /releases/latest dà il nome, il feed la data."""
    try: GIT.open(urllib.request.Request(f'https://github.com/{repo}/releases/latest',headers={'User-Agent':'Mozilla/5.0'}),timeout=10).close(); raise ValueError('nessuna versione stabile')
    except urllib.error.HTTPError as e:
        l=e.headers.get('Location') or ''
        m=re.fullmatch(r'https://github\.com/('+REPO.pattern+r')/releases/latest',l)
        if e.code in (301,302) and m and not spostata: return autore(m[1],True)   # la repo ha cambiato nome
        if e.code not in (301,302) or '/releases/tag/' not in l: raise ValueError('nessuna versione stabile')
    tag=l.split('/releases/tag/')[1]; v=dal_tag(urllib.parse.unquote(tag))
    if not v: raise ValueError('versione non leggibile')
    m=re.search(r'<updated>(20\d\d-\d\d-\d\d)T[^<]*</updated>\s*<link [^>]*href="[^"]*/releases/tag/'+re.escape(tag)+'"',prendi(f'https://github.com/{repo}/releases.atom',3_000_000).decode('utf-8','replace'))
    return {'ver':v[:40],'data':m[1] if m else ''}
def programma(nomi):
    cat=cassetto('catalogo',lambda:leggi_catalogo(prendi(CATALOGO,4_000_000))) or {}; miei=json.loads(AUTORI.read_text('utf-8')); r=''; c=None
    for n in map(piatto,nomi):
        if not n: continue
        c=c or cat.get(n); r=r or miei.get(n,'')
    r=r or (c or {}).get('repo','')
    if not r and not c: return {'errore':'sconosciuto'}
    a=cassetto('git '+r,lambda:autore(r)) if r else None; o={'fonte':f'https://github.com/{r}/releases' if r else '','nome':c['nome'] if c else r.split('/')[1]}
    if c: o['catalogo']={'ver':c['ver'],'data':c['data']}
    if a: o['autore']=a
    i=json.loads(ICONE.read_text('utf-8')).get(r)
    if not i and c and c['icona']: i=(cassetto('icone',lambda:leggi_icone(prendi(CATALOGO.rsplit('/',1)[0]+'/icons.json',4_000_000))) or {}).get(c['icona'])
    if i: o['icona']=i
    return o if a or c else {'errore':'la pagina dell\'autore non risponde','fonte':o['fonte']}
AL_MINUTO,INSIEME,A_TESTA,GIOCHI=30,48,6,300; CONTO={}; APERTE={}; PORTA_CHIUSA=threading.Lock()
def troppe(ip):
    ora=time.monotonic()
    with PORTA_CHIUSA:
        if len(CONTO)>5000:
            for k in [k for k,(i,_) in CONTO.items() if ora-i>60]: del CONTO[k]
        i,n=CONTO.get(ip,(ora,0))
        if ora-i>60: i,n=ora,0
        CONTO[ip]=(i,n+1); return n>=AL_MINUTO
class Server(http.server.ThreadingHTTPServer):
    daemon_threads=True; request_queue_size=64
    def handle_error(self,*a): pass
    def process_request(self,r,da):
        with PORTA_CHIUSA:
            n=APERTE.get(da[0],0); pieno=n>=A_TESTA or sum(APERTE.values())>=INSIEME
            if not pieno: APERTE[da[0]]=n+1
        if pieno: self.shutdown_request(r)
        else:
            try: super().process_request(r,da)
            except RuntimeError: self.libera(da[0]); self.shutdown_request(r)
    def libera(self,ip):
        with PORTA_CHIUSA:
            n=APERTE.get(ip,1)-1
            if n>0: APERTE[ip]=n
            else: APERTE.pop(ip,None)
    def process_request_thread(self,r,da):
        try: super().process_request_thread(r,da)
        finally: self.libera(da[0])
class S(http.server.BaseHTTPRequestHandler):
    timeout=10
    def log_message(self,*a): pass
    def rispondi(self,n,o):
        b=json.dumps(o).encode(); self.send_response(n); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(b))); self.send_header('Access-Control-Allow-Origin','*'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        if self.path not in ('/versioni','/programmi'): return self.rispondi(404,{'errore':'non trovato'})
        if troppe(self.client_address[0]): return self.rispondi(429,{'errore':'troppe richieste, riprova tra un minuto'})
        try:
            n=int(self.headers.get('Content-Length',0)); assert 0<n<=100_000
            g=json.loads(self.rfile.read(n))
            if self.path=='/programmi':
                g=g['programmi']; assert isinstance(g,list) and len(g)<=200 and all(isinstance(x,list) and len(x)<=4 and all(isinstance(y,str) and len(y)<=100 for y in x) for x in g)
                return self.rispondi(200,list(SQUADRA.map(programma,g)))
            g=g['giochi']; assert isinstance(g,list) and len(g)<=GIOCHI
            ok={}
            for x in g:
                i,u=x['id'],x['uri']; assert isinstance(i,str) and isinstance(u,str)
                m=URI.fullmatch(u)
                if ID.fullmatch(i) and m: ok[i]=(m[1],u)
        except Exception: return self.rispondi(400,{'errore':'richiesta non valida'})
        r=dict(SQUADRA.map(lambda k:(k,una(*ok[k])),ok)); self.rispondi(200,{k:{**v,**note(k,v['ver'])} if 'ver' in v else v for k,v in r.items()})
if __name__=='__main__':
    a=sys.argv[1] if len(sys.argv)>1 else '127.0.0.1'; p=int(sys.argv[2]) if len(sys.argv)>2 else 9191
    s=Server((a,p),S); print('servizio versioni su',a,p,flush=True); s.serve_forever()
