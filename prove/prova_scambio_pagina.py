"""Invio e scarico dalla pagina, in un browser vero e con un server finto che fa cadere la rete. uso: prova_scambio_pagina.py <p.html> <p-tv.html> <api-console.json> [cartella foto]"""
import http.server,json,os,pathlib,re,socket,sys,tempfile,threading,time,urllib.parse
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(pathlib.Path(__file__).parent)); from file_finti import Finti
p1,p2=(pathlib.Path(x).read_bytes() for x in sys.argv[1:3]); dati=pathlib.Path(sys.argv[3]).read_bytes(); foto=pathlib.Path(sys.argv[4]) if len(sys.argv)>4 else None; esiti=[]; err=[]
def ok(n,v,x=''): esiti.append(bool(v)); print(('ok   ' if v else 'NO   ')+n,'' if v else repr(x)[:900],flush=True)
class S: F=None; cadute=0; muto=0; lento=0; pezzi=0
class H(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(s,*a): pass
    def dai(s,st,b,t='application/json',h={}):
        s.send_response(st); s.send_header('Content-Type',t); s.send_header('Content-Length',str(len(b))); s.send_header('Connection','close'); [s.send_header(*x) for x in h.items()]; s.end_headers(); s.wfile.write(b); s.close_connection=True
    def do_GET(s):
        v=s.path.split('?')[0]
        if v=='/': return s.dai(200,p2 if 'PlayStation' in s.headers['User-Agent'] else p1,'text/html; charset=utf-8')
        if v=='/api/console': return s.dai(200,dati)
        if v.startswith('/scarica/') and v[9:] in S.F.bigl: n,b=S.F.bigl[v[9:]]; return s.dai(200,b,'application/octet-stream',{'Content-Disposition':'attachment; filename="'+re.sub(r'[^ -~]|["\\\\]','_',n)+'"; filename*=UTF-8\'\''+urllib.parse.quote(n,safe='')})
        s.dai(404,b'')
    def do_POST(s):
        n=int(s.headers.get('Content-Length') or 0); verbo=s.path.rsplit('/',1)[1]
        if time.time()<S.muto: s.connection.shutdown(socket.SHUT_RDWR); s.close_connection=True; return
        if verbo!='pezzo': st,b=S.F(verbo,s.rfile.read(n).decode(),s.headers.get('X-Chiave')); return s.dai(st,b.encode())
        i=S.F.inv; S.pezzi+=1
        if not i or i['id']!=s.headers['X-Invio']: s.rfile.read(n); return s.dai(410,b'{}')
        a=i['f'][i['ora']]; da=int(s.headers['X-Da'])
        if da!=len(a): s.rfile.read(n); return s.dai(409,b'{}')
        k=0
        while k<n:
            if S.cadute and k>=n//2: S.cadute-=1; s.connection.shutdown(socket.SHUT_RDWR); s.close_connection=True; return
            b=s.rfile.read(min(1<<18,n-k)); k+=len(b); a+=b
            if not b or S.F.inv is not i: return
            if S.lento: time.sleep(S.lento)
        s.dai(200,json.dumps({'da':len(a)}).encode())
class Srv(http.server.ThreadingHTTPServer): daemon_threads=True; handle_error=lambda *a:None
srv=Srv(('127.0.0.1',0),H); threading.Thread(target=srv.serve_forever,daemon=True).start(); U=f'http://127.0.0.1:{srv.server_port}/'
T=tempfile.TemporaryDirectory(ignore_cleanup_errors=True); C=pathlib.Path(T.name); caso=os.urandom(9_000_000)
def fai(n,b): p=C/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(b); return str(p)
f1,f2,f3=fai('foto è.jpg',caso),fai('note.txt',b'ciao'),fai('zero.bin',b''); fai('Gioco/a/uno.bin',caso[:70000]); fai('Gioco/due.txt',b'22')
with sync_playwright() as p:
    b=p.chromium.launch(channel=os.environ.get('PLANCIA_BROWSER','msedge'),headless=True)
    def apri(F,h='',**k):
        S.F=F; x=b.new_context(reduced_motion='reduce',accept_downloads=True,**k); x.add_init_script("try{if(!sessionStorage.x){sessionStorage.x=1;%s}}catch{}"%h); g=x.new_page(); g.set_default_timeout(6000); g.set_default_navigation_timeout(30000); g.on('pageerror',lambda e:err.append(str(e))); g.goto(U+'#file'); g.wait_for_timeout(900); return x,g
    def scatta(n):
        if foto: g.screenshot(path=str(foto/f'sc-{n}.png'))
    Q=lambda s:g.evaluate(s); D=lambda:Q("()=>$('#velina').hidden?null:[$('#domanda h2').textContent,$('#dmp').textContent,[...$('#domanda').querySelectorAll('.scelte button')].map(b=>b.textContent)]")
    def aspetta(t,s=9):
        f=time.time()+s
        while time.time()<f:
            z=D()
            if z and t in z[0]: return z
            g.wait_for_timeout(60)
        return z
    F=Finti(); x,g=apri(F,"localStorage.lingua='it';sessionStorage.fv='/data/downloads'",viewport={'width':1366,'height':768})
    ok('sul computer c\'è Invia file, in una cartella dove si può scrivere',Q("()=>$$('#fa button').map(b=>b.ariaLabel||b.textContent)")==['Cerca','Invia file','Nuova cartella','Menu'],Q("()=>$('#fa').textContent")); scatta('1barra')
    S.lento=.05; g.set_input_files('#fi',[f1,f2,f3]); g.wait_for_timeout(900); z=D(); ok('mentre invia: quale file, quanto, e i pulsanti',z and z[0]=='Invio 3 elementi' and '1 di 3: foto è.jpg' in z[1] and 'su 9 MB' in z[1] and z[2]==['Nascondi','Ferma'] and Q("()=>document.activeElement.dataset.d")=='nascondi',z); scatta('2invio')
    g.click('[data-d=nascondi]'); g.wait_for_timeout(200); ok('si nasconde e si ritrova dalla barra',D() is None and Q("()=>/^Invio \\d+%$/.test($('#fa').textContent)&&$('.corre b').offsetWidth>0"),Q("()=>$('#fa').textContent")); g.click('[data-fa=invio]'); z=aspetta('inviati'); ok('arrivati tutti, uguali byte per byte',z and z[0]=='3 elementi: inviati' and F.dati.get('/data/downloads/foto è.jpg')==caso and F.dati.get('/data/downloads/note.txt')==b'ciao' and F.dati.get('/data/downloads/zero.bin')==b'',z); scatta('3fatto'); g.click('[data-d=chiudi]'); g.wait_for_timeout(500); ok('la cartella è già aggiornata, sul file arrivato',Q("()=>VF.some(x=>x.n=='zero.bin')&&CF.endsWith('foto è.jpg')"),Q("()=>CF"))
    g.set_input_files('#fi',[f2]); z=aspetta('già'); ok('c\'è già: chiede',z and z[2]==['Annulla','Tieni tutto'] and 'note.txt' in z[1],z); g.click('[data-d=doppio]'); z=aspetta('sulla PS5'); ok('tenuti entrambi',z and '/data/downloads/note 2.txt' in F.t and F.dati['/data/downloads/note.txt']==b'ciao',z); g.click('[data-d=chiudi]')
    S.lento=0; S.cadute=3; f4=fai('caduta.bin',caso[::-1]); g.set_input_files('#fi',[f4]); z=aspetta('sulla PS5',15); ok('la rete cade tre volte: riprende e il file è identico',z and S.cadute==0 and F.dati.get('/data/downloads/caduta.bin')==caso[::-1],(z,S.cadute)); g.click('[data-d=chiudi]')
    S.lento=.06; f5=fai('spenta.bin',caso); g.set_input_files('#fi',[f5]); g.wait_for_timeout(500); S.cadute=1; g.wait_for_timeout(700); S.muto=time.time()+4; g.wait_for_timeout(2200); z=D(); ok('la PS5 non risponde: lo dice e aspetta',z and 'non risponde' in z[1],z); scatta('4muta'); z=aspetta('sulla PS5',14); ok('quando torna finisce da sola',z and F.dati.get('/data/downloads/spenta.bin')==caso,z); g.click('[data-d=chiudi]')
    f6=fai('ferma.bin',caso); g.set_input_files('#fi',[f6]); g.wait_for_timeout(500); g.click('[data-d=smetti]'); z=aspetta('fermato'); ok('Ferma: si ferma e di là non resta niente',z and F.inv is None and '/data/downloads/ferma.bin' not in F.t and Q("()=>IN===null"),(z,F.inv and F.inv['id'])); g.click('[data-d=chiudi]')
    S.lento=0; g.set_input_files('#fic',str(C/'Gioco')); z=aspetta('sulla PS5'); ok('una cartella intera',z and 'Gioco' in z[0] and F.dati.get('/data/downloads/Gioco/a/uno.bin')==caso[:70000] and F.dati.get('/data/downloads/Gioco/due.txt')==b'22',(z,list(F.dati))); g.click('[data-d=chiudi]')
    (C/'Trascina/vuota').mkdir(parents=True); fai('Trascina/dentro/x.txt',b'xx'); c=x.new_cdp_session(g); d={'items':[],'files':[str(C/'Trascina'),fai('sciolto.txt',b's')],'dragOperationsMask':1}
    for t in('dragEnter','dragOver'): c.send('Input.dispatchDragEvent',{'type':t,'x':600,'y':400,'data':d})
    g.wait_for_timeout(80); a=Q("()=>$('.fin').classList.contains('sopra2')"); scatta('5trascino'); c.send('Input.dispatchDragEvent',{'type':'drop','x':600,'y':400,'data':d}); z=aspetta('inviati'); ok('trascinando: file e cartelle, anche vuote',a and z and F.t.get('/data/downloads/Trascina/vuota')==1 and F.dati.get('/data/downloads/Trascina/dentro/x.txt')==b'xx' and F.dati.get('/data/downloads/sciolto.txt')==b's',(a,z,list(F.t)[-5:])); g.click('[data-d=chiudi]'); g.wait_for_timeout(500)
    g.locator('.tess',has_text='foto è.jpg').click(button='right'); 
    with g.expect_download() as w: g.click('[data-d=scarica]')
    z=aspetta('scarico'); ok('scarica un file: uguale, col suo nome',w.value.suggested_filename=='foto è.jpg' and pathlib.Path(w.value.path()).read_bytes()==caso and z and '9 MB' in z[1] and 'zip' not in z[1],(w.value.suggested_filename,z)); scatta('6scarico'); g.click('[data-d=chiudi]')
    g.locator('.tess').nth(0).click(); g.locator('.tess').nth(1).click(modifiers=['Control']); g.click('[data-fb]')
    with g.expect_download() as w: g.click('[data-d=scarica]')
    z=aspetta('scarico'); ok('più voci: un solo zip, e lo dice',w.value.suggested_filename=='downloads.zip' and z and 'zip' in z[1],z); g.click('[data-d=chiudi]'); g.keyboard.press('Escape')
    g.locator('#fl button',has_text='/system').click(); g.wait_for_timeout(500); g.locator('.tess').first.click(button='right'); z=D(); ok('nel sistema né invio né scarico',z and not {'Scarica','Invia file qui'}&set(z[2]) and not Q("()=>!!$('[data-fa=manda]')"),z); g.keyboard.press('Escape'); ok('nessun errore sul computer',not err,err); x.close()
    F=Finti(tv=False); x,g=apri(F,"localStorage.chiave='%s';sessionStorage.fv='/data/downloads'"%('a'*32),viewport={'width':393,'height':852},is_mobile=True,has_touch=True)
    z=Q("()=>[$$('#fa button').map(b=>b.ariaLabel||b.textContent),H.scrollWidth-innerWidth]"); ok('sul telefono, in inglese, tutto nello schermo',z==[['Search','Select','Upload files','Menu'],0],z); r=Q("()=>new Set($$('#fa button').map(b=>b.offsetTop)).size"); ok('i pulsanti del telefono su una riga sola',r==1,r); scatta('t1'); g.tap('[data-fa=menu]'); z=D(); ok('dal telefono non propone le cartelle',z and 'Upload files here' in z[2] and 'Upload a folder here' not in z[2],z); g.tap('[data-d=nuova]'); g.tap('[data-d=chiudi]')
    S.lento=.4; g.set_input_files('#fi',[f1]); g.wait_for_timeout(700); z=D(); r=Q("()=>(r=>[r.left>=0,r.right<=innerWidth,r.bottom<=innerHeight])($('#domanda').getBoundingClientRect())"); ok('la finestra dell\'invio sta nel telefono',z and z[0]=='Uploading foto è.jpg' and all(r),(z,r)); scatta('t2'); via=F.inv is not None; g.goto('about:blank'); t0=time.time()
    while F.inv is not None and time.time()-t0<5: g.wait_for_timeout(50)
    ok('se chiudo la pagina l\'invio si annulla da solo',via and F.inv is None and '/data/downloads/foto è.jpg' not in F.t,(via,F.inv is None)); print('annullato dopo',round(time.time()-t0,2),'s'); x.close()
    F=Finti(tv=False); x,g=apri(F,"sessionStorage.fv='/data/downloads'",viewport={'width':393,'height':852}); ok('senza codice niente invio',not Q("()=>!!$('[data-fa=manda]')")); x.close()
    F=Finti(); x,g=apri(F,"sessionStorage.fv='/data/downloads'",viewport={'width':1540,'height':700},user_agent='Mozilla/5.0 (PlayStation; PlayStation 5/14.42)'); ok('sulla TV invio e scarico non ci sono',Q("()=>TV&&!$('#fi')&&$$('#fa button').map(b=>b.ariaLabel||b.textContent).join()")=='Search,New folder',Q("()=>$('#fa').textContent")); ok('nessun errore',not err,err); b.close()
print(sum(esiti),'su',len(esiti)); sys.exit(not(all(esiti) and len(esiti)>=25))
