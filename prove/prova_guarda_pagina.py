"""Cercare, guardare e ordinare per tipo nella finestra File: TV coi tasti della PS5, computer, telefono.
uso: prova_guarda_pagina.py <p.html> <p-tv.html> <api-console.json> [cartella foto]"""
import json,os,pathlib,struct,sys,urllib.parse,zlib
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(pathlib.Path(__file__).parent)); from file_finti import Finti
p1,p2=(pathlib.Path(x).read_text('utf8') for x in sys.argv[1:3]); dati=pathlib.Path(sys.argv[3]).read_text('utf8'); foto=pathlib.Path(sys.argv[4]) if len(sys.argv)>4 else None; esiti=[]; err=[]
def ok(n,v,x=''): esiti.append(bool(v)); print(('ok   ' if v else 'NO   ')+n,'' if v else repr(x)[:900],flush=True)
def png(w,h):
    r=b''.join(b'\0'+b''.join(bytes((40+x*150//w,90+y*120//h,150)) for x in range(w)) for y in range(h)); k=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
    return b'\x89PNG\r\n\x1a\n'+k(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+k(b'IDAT',zlib.compress(r))+k(b'IEND',b'')
FOTO=png(1280,720); RIGHE=''.join(f'riga {i:03} <b>\n' for i in range(30)).encode()
def console(**k):
    F=Finti(**k); F.immagini=[]
    for p,b in(('/data/foto',1),('/data/foto/schermata 2.png',len(FOTO)),('/data/foto/schermata 10.PNG',len(FOTO)),('/data/foto/rotta.png',50),('/data/foto/b.zip',900),('/data/foto/a.txt',len(RIGHE)),('/data/foto/c.txt',20),('/data/foto/z',1),('/data/foto/LEGGIMI',30),('/data/foto/vuoto.txt',3),('/data/foto/binario.txt',30),('/data/foto/dentro',1),('/data/foto/dentro/Città schermata.jpg',len(FOTO)),('/system/schermata.png',100)): F.t[p]=b
    F.dati.update({'/data/foto/a.txt':RIGHE,'/data/foto/vuoto.txt':b'','/data/foto/binario.txt':b'a\0b'}); return F
def rete(F,pag):
    def r(q):
        u=q.request.url
        if u.endswith('/api/file/immagine'):
            v=urllib.parse.parse_qs(q.request.post_data)['via'][0]; F.immagini.append(v)
            if not F.tv and q.request.headers.get('x-chiave')!='a'*32: q.fulfill(status=401,body='{"errore":"chiave"}',content_type='application/json')
            else: q.fulfill(body=b'\x89PNG\r\n\x1a\nrotta' if 'rotta' in v else FOTO,content_type='image/png')
        elif '/api/file/' in u: s,b=F(u.split('/api/file/')[1],q.request.post_data,q.request.headers.get('x-chiave')); q.fulfill(status=s,body=b,content_type='application/json')
        elif u.endswith('/api/console'): q.fulfill(body=dati,content_type='application/json')
        elif u.endswith(':9190/'): q.fulfill(body=pag,content_type='text/html; charset=utf-8',headers={'Content-Security-Policy':"default-src 'none'; img-src 'self' data: https://prosperostore.net; font-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'"})
        else: q.fulfill(status=404,body='')
    return r
with sync_playwright() as p:
    b=p.chromium.launch(channel=os.environ.get('PLANCIA_BROWSER','msedge'),headless=True)
    def apri(F,pag,h='',**k):
        x=b.new_context(reduced_motion='reduce',**k); x.add_init_script("try{if(!sessionStorage.x){sessionStorage.x=1;%s}}catch{}"%h); g=x.new_page(); g.set_default_timeout(3000); g.set_default_navigation_timeout(30000); g.on('pageerror',lambda e:err.append(str(e))); g.route('**/*',rete(F,pag)); return x,g
    def scatta(n):
        if foto: g.screenshot(path=str(foto/f'gua-{n}.png'))
    def premi(k,a=90): g.keyboard.press(k); g.wait_for_timeout(a)
    def croce(a=300): g.mouse.down(); g.mouse.up(); g.wait_for_timeout(a)
    def cerchio(a=400): g.evaluate('history.back()'); g.wait_for_timeout(a)
    Q=lambda s:g.evaluate(s); H=lambda:Q("()=>$('#fh').textContent"); N=lambda:Q("()=>VF.map(x=>x.n)"); A=lambda:Q("()=>{const a=document.activeElement;return a.dataset.i!==undefined?VF[+a.dataset.i].n:a.dataset.p??a.dataset.fa??a.dataset.d??a.textContent}")
    D=lambda:Q("()=>{if($('#velina').hidden)return null;const r=$('#domanda').getBoundingClientRect();return[$('#domanda h2').textContent,$('#dmp').textContent,[...$('#domanda').querySelectorAll('.scelte button')].map(b=>b.textContent),r.top>=0&&r.bottom<=innerHeight+1&&r.left>=0&&r.right<=innerWidth]}")
    INT="()=>[...document.querySelectorAll('.fpiano,.fdett,.flato,.fbarra,.fpiede')].map(e=>e.scrollWidth-e.clientWidth).concat(H.scrollWidth-innerWidth,H.scrollHeight-innerHeight)"
    def su(nome):
        i=Q(f"()=>VF.findIndex(x=>x.n=={json.dumps(nome)})"); assert i>=0,(nome,N()); n=Q("()=>colonne()")
        for _ in range(60):
            c=Q("()=>+(document.activeElement.dataset.i??-1)")
            if c==i: return
            if c<0: premi('ArrowRight'); continue
            premi('ArrowDown' if c//n<i//n else 'ArrowUp' if c//n>i//n else 'ArrowRight' if c<i else 'ArrowLeft',45)
        raise SystemExit('NO   con le frecce non arrivo a '+nome)
    def fino(t,tasti):
        for k in tasti:
            if Q("()=>document.activeElement.textContent")==t: croce(); return
            premi(k,45)
        raise SystemExit(f'NO   non arrivo a {t}: {D()}')
    voce=lambda t:fino(t,['ArrowDown']*16)
    F=console(); x,g=apri(F,p2,"sessionStorage.fv='/data/foto'",viewport={'width':1540,'height':700}); g.goto('about:blank'); g.goto('http://127.0.0.1:9190/#file'); g.mouse.move(770,350); g.wait_for_timeout(900); premi('ArrowRight'); premi('F8')
    premi('F3',250); z=D(); ok('TV: il menu ha cerca e ordina per tipo, e sta nello schermo','Search here' in z[2] and 'Sort by type' in z[2] and z[3],z); voce('Sort by type'); z=N(); ok('per tipo: cartelle, poi ogni specie insieme, coi numeri in ordine',z==['dentro','z','b.zip','LEGGIMI','rotta.png','schermata 2.png','schermata 10.PNG','a.txt','binario.txt','c.txt','vuoto.txt'],z); scatta('tv1tipo')
    su('schermata 2.png'); croce(900); z=D(); i=Q("()=>{const i=$('.quadro img'),r=i?.getBoundingClientRect();return i&&[i.naturalWidth,Math.round(r.width/r.height*100),r.height>400,i.alt]}"); ok('TV: la croce su un\'immagine la mostra intera, con le sue misure',z and z[0]=='schermata 2.png' and '1,280 × 720' in z[1] and z[3] and i==[1280,178,True,'schermata 2.png'],(z,i)); scatta('tv2foto'); cerchio(); ok('il cerchio la chiude e resto sul file',D() is None and A()=='schermata 2.png' and H()=='foto',(D(),A()))
    su('a.txt'); croce(500); z=D(); ok('TV: un testo si legge, senza che l\'HTML dentro valga',z and z[2]==['Close','Continue','Go to the end','Actions'] and z[3] and Q("()=>$('.scrittura').textContent.startsWith('riga 000 <b>')&&!$('.scrittura b')"),z); fino('Continue',['ArrowRight']*4); z=D(); ok('Continua va al tratto dopo, e il fuoco resta lì','From 60 B' in z[1] and 'From the start' in z[2] and Q("()=>document.activeElement.textContent")=='Continue',z); fino('Go to the end',['ArrowRight']*4); z=D(); ok('in fondo Continua sparisce','Continue' not in z[2] and Q("()=>$('.scrittura').textContent.includes('riga 029')"),z); cerchio()
    Q("()=>{RM={file:1,passo:'guarda',vie:['/data/foto/a.txt'],x:VF.find(x=>x.n=='a.txt'),scr:{b:9e4,da:0,fine:9e4,testo:'una riga\\n'.repeat(300)}};domandaF()}"); g.wait_for_timeout(100); z=D(); premi('ArrowDown',120); a=Q("()=>$('.scrittura').scrollTop"); premi('ArrowUp',120); ok('un testo lungo scorre con le frecce, e i pulsanti restano in vista',z[3] and a>100 and Q("()=>$('.scrittura').scrollTop")==0 and Q("()=>$('#domanda [data-d=chiudi]').getBoundingClientRect().bottom<innerHeight"),(z,a)); scatta('tv3testo'); cerchio()
    su('b.zip'); croce(); z=D(); ok('un archivio apre ancora il suo menu, senza Guarda',z[0]=='b.zip' and 'View' not in z[2],z); cerchio(); su('binario.txt'); croce(500); z=D(); ok('un file che non è testo lo dice','no readable text' in z[1],z); cerchio(); su('rotta.png'); croce(700); z=D(); ok('un\'immagine rovinata lo dice','not a picture' in z[1],z); cerchio(); su('vuoto.txt'); croce(500); z=D(); ok('un file vuoto lo dice','empty' in z[1] and z[2]==['Close','Actions'],z); cerchio()
    premi('F3',250); voce('Search here'); z=D(); ok('TV: la ricerca ha la sua tastiera, tutta nello schermo',z[0]=='Search in foto' and 'Subfolders' in z[1] and Q("()=>$$('.tastiera button').length")==42 and z[3],z); scatta('tv4tasti'); Q("()=>{$('[data-d=salva]').focus();scegli()}"); croce(); ok('ricerca vuota: lo dice','part of the name' in Q("()=>$('.sbaglio').textContent") and D(),D())
    for k in 'sche': Q("()=>{$('[data-tasto=%s]').focus({preventScroll:true});scegli()}"%k); croce(50)
    Q("()=>{$('[data-d=salva]').focus();scegli()}"); croce(300); a=(H(),Q("()=>$('#fs').textContent")); g.wait_for_timeout(1500); z=(sorted(N()),Q("()=>[...tessere()].map(t=>t.querySelector('small').textContent)"),Q("()=>$('#fs').textContent"),A()); ok('trova anche nelle sottocartelle e dice dove',a[0]=='Search: sche' and 'checked so far' in a[1] and z[0]==['Città schermata.jpg','schermata 10.PNG','schermata 2.png'] and 'dentro' in z[1] and z[2]=='3 found.' and Q("()=>!!document.activeElement.closest('.tess')"),(a,z)); ok('la finestra resta in ordine',max(Q(INT))<=1,Q(INT)); scatta('tv5trovati')
    ok('in basso: quadrato porta alla cartella','□' in Q("()=>[...$('#ft').querySelectorAll('span')].map(x=>(x.querySelector('svg')?.getAttribute('aria-label')||'')+x.lastChild.textContent).join('|')") and 'Go to folder' in Q("()=>$('#ft').textContent"),Q("()=>$('#ft').textContent")); su('Città schermata.jpg'); premi('F3',250); z=D(); ok('menu di un trovato: guardalo, vai alla cartella, e le azioni di sempre',z[2][:6]==['View','Go to folder','Copy','Move','Rename','Delete'] and 'Select all' not in z[2] and 'New folder' not in z[2],z); premi('F3',250); premi('F2',700); ok('quadrato apre la cartella, proprio su quel file',H()=='dentro' and A()=='Città schermata.jpg' and Q("()=>CE")is None,(H(),A()))
    premi('F3',250); voce('Search here'); ok('la ricerca ricorda le ultime parole',Q("()=>$('#dmn').textContent")=='sche'); Q("()=>{$('[data-d=salva]').focus();scegli()}"); croce(1500); cerchio(700); ok('il cerchio chiude la ricerca e resta nella cartella',H()=='dentro' and Q("()=>CE")is None and N()==['Città schermata.jpg'],(H(),N())); ok('nessun errore sulla TV',not err,err); x.close()
    # computer
    F=console(); x,g=apri(F,p1,"localStorage.lingua='it';sessionStorage.fv='/data'",viewport={'width':1366,'height':768}); g.goto('http://127.0.0.1:9190/#file'); g.wait_for_timeout(800); g.locator('.tess').first.click(); g.keyboard.press('Control+f'); g.wait_for_timeout(150); ok('Ctrl+F apre la ricerca',D()[0]=='Cerca in Disco interno' and Q("()=>document.activeElement.id")=='dmn',D()); g.keyboard.type('citta'); g.keyboard.press('Enter'); g.wait_for_timeout(1500); ok('gli accenti non contano',N()==['Città schermata.jpg'] and Q("()=>$('#fs').textContent")=='1 trovato.',(N(),Q("()=>$('#fs').textContent"))); scatta('p1trovati')
    ok('nei dettagli c\'è dove sta','/data/foto/dentro' in Q("()=>$('#fd').textContent"),Q("()=>$('#fd').textContent")); g.locator('.tess').first.dblclick(); g.wait_for_timeout(700); z=D(); ok('doppio clic mostra l\'immagine',z and Q("()=>$('.quadro img')?.naturalWidth")==1280 and z[2]==['Chiudi','Azioni'] and z[3],z); scatta('p2foto'); g.click('[data-d=azioni]'); g.wait_for_timeout(150); g.click('[data-d=nome]'); g.fill('#dmn','Mare.jpg'); g.keyboard.press('Enter'); g.wait_for_timeout(500); ok('rinominato dai risultati: l\'elenco si aggiorna',N()==['Mare.jpg'] and '/data/foto/dentro/Mare.jpg' in F.t,N())
    g.keyboard.press('Delete'); g.wait_for_timeout(300); g.click('[data-d=conferma]'); g.wait_for_timeout(3800); g.keyboard.press('Escape'); g.wait_for_timeout(200); ok('eliminato dai risultati: sparisce anche da lì',N()==[] and '/data/foto/dentro/Mare.jpg' not in F.t and Q("()=>!!CE"),N()); Q("()=>$('[data-fa=finec]').click()"); g.wait_for_timeout(600); ok('Chiudi ricerca torna alla cartella',H()=='Disco interno' and 'foto' in N(),(H(),N()))
    F.giri_cerca=9; Q("()=>FB.cerca()"); g.fill('#dmn','<img src=x>'); g.keyboard.press('Enter'); g.wait_for_timeout(700); ok('le parole cercate non diventano HTML',Q("()=>!document.querySelector('.fin img[src=x]')") and '<img' in H()); g.click('[data-fa=basta]'); g.wait_for_timeout(900); ok('Ferma la ferma','fermata' in Q("()=>$('#fs').textContent") and F.fermo,Q("()=>$('#fs').textContent")); n=len([1 for v,_ in F.chiesti if v=='cercando']); g.wait_for_timeout(1200); ok('e non chiede più',len([1 for v,_ in F.chiesti if v=='cercando'])==n)
    Q("()=>FB.cerca()"); g.fill('#dmn','a'); g.keyboard.press('Enter'); g.wait_for_timeout(700); g.locator('#fl button',has_text='USB 1').click(); g.wait_for_timeout(700); ok('cambiando cartella la ricerca si ferma sulla PS5',F.fermo and H()=='USB 1' and Q("()=>CE")is None,H()); F.giri_cerca=2
    for i in range(520): F.t[f'/data/foto/tanti {i}.dat']=9
    Q("()=>apriF('')"); g.wait_for_timeout(500); Q("()=>FB.cerca()"); ok('da Dischi cerca ovunque',D()[0]=='Cerca in tutti i dischi',D()); g.fill('#dmn','tanti'); g.keyboard.press('Enter'); g.wait_for_timeout(1600); ok('oltre 500 si ferma e dice cosa fare','primi 500' in Q("()=>$('#fs').textContent") and len(N())==500,Q("()=>$('#fs').textContent")); z=Q("()=>JSON.stringify(PF.posti).length"); ok('i dischi a sinistra restano',z>50 and Q("()=>$$('#fl button').length")>=5); ok('niente anteprime dal sistema',Q("()=>[{c:0,n:'schermata.png',via:'/system/schermata.png'},{c:0,n:'x.txt',via:'/user/home/1000/x.txt'},{c:0,n:'x.txt',via:'/mnt/x.txt'},{c:1,n:'x.txt',via:'/data/x.txt'}].some(vedibile)")is False); x.close()
    # telefono
    F=console(tv=False); x,g=apri(F,p1,"localStorage.lingua='it';localStorage.chiave='%s';sessionStorage.fv='/data/foto'"%('a'*32),viewport={'width':393,'height':852},is_mobile=True,has_touch=True); g.goto('http://127.0.0.1:9190/#file'); g.wait_for_timeout(900); z=Q("()=>[H.scrollWidth-innerWidth,$$('#fa button').map(b=>Math.round(b.getBoundingClientRect().right)),$$('#fa button').map(b=>Math.round(b.getBoundingClientRect().height)),new Set($$('#fa button').map(b=>Math.round(b.getBoundingClientRect().top))).size]"); ok('telefono: la lente sta nella barra, grande abbastanza per il dito, su una riga sola',z[0]==0 and max(z[1])<=393 and min(z[2])>=44 and z[3]==1,z); scatta('t1barra')
    g.locator('.tess',has_text='schermata 2').tap(); g.wait_for_timeout(800); z=D(); ok('un tocco mostra l\'immagine',z and z[3] and Q("()=>$('.quadro img')?.getBoundingClientRect().width")>250,z); scatta('t2foto'); g.tap('[data-d=chiudi]'); g.locator('.tess',has_text='a.txt').tap(); g.wait_for_timeout(400); z=D(); ok('un tocco mostra il testo, tutto dentro lo schermo',z and z[3] and Q("()=>H.scrollWidth-innerWidth")==0,z); scatta('t3testo'); g.tap('[data-d=chiudi]')
    g.tap('.lente'); g.fill('#dmn','schermata'); g.tap('[data-d=salva]'); g.wait_for_timeout(1500); z=N(); ok('telefono: cerca e trova',len(z)==3 and Q("()=>H.scrollWidth-innerWidth")==0,z); scatta('t4trovati'); ok('nessun errore',not err,err); b.close()
print(sum(esiti),'su',len(esiti)); sys.exit(not(all(esiti) and len(esiti)>=42))
