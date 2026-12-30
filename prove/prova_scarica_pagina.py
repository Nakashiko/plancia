"""La schermata Scarica in un browser vero, con un modulo finto. uso: prova_scarica_pagina.py <p.html> <p-tv.html> <api-console.json> [cartella foto]"""
import http.server,json,os,pathlib,sys,threading,time,urllib.parse
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(pathlib.Path(__file__).parent)); from file_finti import Finti
p1,p2=(pathlib.Path(x).read_bytes() for x in sys.argv[1:3]); dati=json.loads(pathlib.Path(sys.argv[3]).read_text('utf8')); foto=pathlib.Path(sys.argv[4]) if len(sys.argv)>4 else None; esiti=[]; err=[]
dati['titoli']+=[{**dati['titoli'][0],'id':i,'nome':n,'en':n,'ver':v,'modo':'c','hb':1} for i,n,v in(('PPSA90001','Aggiornami','1.00'),('PPSA90002','Già a posto','1.00'),('PPSA90003','Doppio Due','1.00'))]
dati['programmi']=[{'file':'alfa_v1.0.elf','nome':'Alfa','id':'alfa','segno':'','ver':'v1.0','da':'r','letta':'c'},{'file':'beta_v2.elf','nome':'Beta','id':'beta','segno':'','ver':'v2.0','da':'r','letta':'c'},{'file':'mano.elf','nome':'Mano','id':'','segno':'mano','ver':'0.9','da':'l','letta':'f'}]
def ok(n,v,x=''): esiti.append(bool(v)); print(('ok   ' if v else 'NO   ')+n,'' if v else repr(x)[:900],flush=True)
G=1<<30; CAT={'sources':[{'id':'d','name':'U','url':'https://cat.esempio.it/p.json','payloads':[{'id':'alfa','name':'Alfa','version':'v1.1','description':'Does <b>alpha</b> things','source':'https://github.com/a/alfa/releases'},{'id':'beta','name':'Beta','version':'v2.0','description':'Beta','source':'https://github.com/a/beta'},{'id':'gamma','name':'Gamma','version':'v3','description':'Gamma','source':'javascript:alert(1)'},{'id':'rotto','name':'Rotto','version':'v1','description':'x','source':''},{'id':'pldmgr','name':'PM','version':'v9','description':'','source':''}]}]}
def app(cod,n,c='utilities',**k): return {'id':cod,'t':cod[:9],'n':n,'c':c,'d':'Does things','a':'Tizio','v':'v2.0','r':'2026-12-01T00:00:00Z','s':'stays','cv':'1.00','b':12_000_000,'p':10,'z':1,**k}
PNG='https://prosperostore.net/api/v1/icons/'
NEG={'app':[app('PPSA90001','Aggiornami','emulators',cv='1.2.3',i=PNG+'PPSA90001-256.png?v=ab'),app('PPSA90002','Già a posto','video',cv='1.00'),app('PPSA90003','Doppio Uno'),app('PPSA90003-altro','Doppio Due','music',t='PPSA90003',s='leaves'),app('PPSA90004','Zeta <b>popolare</b>','pc-ports',p=9000,i='https://altro.sito.it/x.png'),app('PPSA90005','Vecchio formato',z=0)]+[app(f'PPSA8{i:04}',f'App numero {i:03}',p=5) for i in range(120)]}
class M(Finti):
    def __init__(s,tv=False,**k): super().__init__(tv); s.coda=[]; s.v=3.4e6; s.pm=True; s.neg=None; s.lento=0; s.n=0; s.__dict__.update(k); s.coda=k.get('coda0',[]); s.aperta=1
    def fai(s,verbo,q,v,chiave):
        if verbo not in('coda','guarda','accoda','pausa','riprendi','togli','catalogo','installa','in_pm','negozio','scheda','app'): return super().fai(verbo,q,v,chiave)
        if not s.tv and chiave!='a'*32: return 401,{'errore':'chiave'}
        if s.lento and verbo in('guarda','installa'): time.sleep(s.lento)
        if verbo=='negozio' and getattr(s,'tardi',0): time.sleep(s.tardi)
        if verbo=='coda': return s.c()
        if verbo=='guarda':
            u=q['url']
            if 'github.com/a/tanti' in u: return 200,{'tipo':'progetto','repo':'a/tanti','ver':'v1.2','data':'2026-12-20','prova':True,'file':[{'n':f'file-{i}<i>.zip','b':10**i,'url':f'https://github.com/a/tanti/{i}','sha':'a'*64} for i in range(1,10)]}
            if 'github.com/a/vuoto' in u: return 200,{'tipo':'progetto','repo':'a/vuoto','ver':'v1','data':'','prova':False,'file':[]}
            if 'github.com' in u: return 200,{'tipo':'progetto','repo':'a/mano','ver':'v1.0','data':'2026-12-20','prova':False,'file':[{'n':'mano.elf','b':5_000_000,'url':u+'/x','sha':'b'*64}]}
            return (200,{'tipo':'file','n':'gioco.zip','b':-1,'sito':'cdn.esempio.it','riprende':True}) if 'buono' in u else (409,{'errore':'pagina'})
        if verbo=='accoda':
            s.n+=1; i='%032x'%s.n; s.coda.append({'id':i,'stato':'aspetta' if s.coda else 'prende','b':int(q.get('b') or -1),'fatti':0,'firma':bool(q.get('sha')),'errore':'','n':q['nome'],'via':q['via'],'sito':'x'}); return 200,{'id':i}
        if verbo=='catalogo': return (200,CAT) if s.pm else (409,{'errore':'pm_spento'})
        if verbo=='negozio': return (200,s.neg) if s.neg else (409,{'errore':'rete'})
        if verbo=='scheda': return (200,{'id':q['app'],'source_repo':'https://github.com/t/app','release_notes':'- Nuovo <i>menu</i>\n- Riga due'}) if q['app']!='PPSA90002' else (409,{'errore':'firma'})
        if verbo=='app':
            if q['app']=='PPSA90001' and s.aperta: s.aperta=0; return 409,{'errore':'app_aperta'}
            s.n+=1; i='%032x'%s.n; s.coda.append({'id':i,'app':q['app'],'stato':'prende','b':12_000_000,'fatti':3_000_000,'firma':True,'errore':'','n':next(x['n'] for x in s.neg['app'] if x['id']==q['app']),'via':'/data/homebrew','sito':'github.com'}); return 200,{'id':i}
        if verbo=='installa': return (200,{'ok':False,'message':'Download <failed>'}) if q['prog']=='rotto' else (200,{'ok':True,'version':'v1.1'})
        if verbo=='in_pm': return 200,{'fatto':True}
        x=next((x for x in s.coda if x['id']==q['id']),None)
        if not x: return 410,{'errore':'sparito'}
        if verbo=='togli': s.coda.remove(x)
        else: x['stato']={'pausa':'pausa','riprendi':'prende'}[verbo]; x['errore']=''
        return s.c()
    def c(s): return 200,{'v':s.v,'serie':'/data/downloads','coda':s.coda}
F=None
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def dai(s,st,b,t='application/json'): s.send_response(st); s.send_header('Content-Type',t); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        v=s.path.split('?')[0]
        if v=='/': return s.dai(200,p2 if 'PlayStation' in s.headers['User-Agent'] else p1,'text/html; charset=utf-8')
        s.dai(200,json.dumps(dati).encode()) if v=='/api/console' else s.dai(404,b'')
    def do_POST(s):
        c=s.rfile.read(int(s.headers.get('Content-Length') or 0)).decode()
        if s.path.startswith('/api/file/'): st,b=F(s.path.rsplit('/',1)[1],c,s.headers.get('X-Chiave')); return s.dai(st,b.encode())
        s.dai(200,b'{}')
class Srv(http.server.ThreadingHTTPServer): daemon_threads=True; handle_error=lambda *a:None
srv=Srv(('127.0.0.1',0),H); threading.Thread(target=srv.serve_forever,daemon=True).start(); U=f'http://127.0.0.1:{srv.server_port}/'
K="localStorage.chiave='a'.repeat(32);"; IT="localStorage.lingua='it';"
def fonte(r):
    n=len(json.loads(r.request.post_data).get('programmi',[])); o=[]
    for x in json.loads(r.request.post_data).get('programmi',[]):
        i=x[0]; o.append({'nome':x[0].title(),'icona':'','fonte':f'https://github.com/a/{i.lower()}/releases','autore':{'ver':{'alfa':'v1.1','beta':'v2.0'}.get(i,'v1.0'),'data':'2026-12-20'}})
    r.fulfill(status=200,content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body=json.dumps(o if n else {}))
with sync_playwright() as p:
    b=p.chromium.launch(channel=os.environ.get('PLANCIA_BROWSER','msedge'),headless=True)
    def apri(f,h='',ancora='#scarica',**k):
        global F; F=f; x=b.new_context(reduced_motion='reduce',**k); x.add_init_script("try{if(!sessionStorage.x){sessionStorage.x=1;%s}}catch{}"%h); x.route('http://versioni.prova:9191/**',fonte); g=x.new_page(); g.set_default_timeout(3000); g.set_default_navigation_timeout(30000); g.on('pageerror',lambda e:err.append(str(e))); g.goto(U+ancora); g.wait_for_timeout(900); return x,g
    def scatta(n,**k):
        if foto: g.screenshot(path=str(foto/f'dl-{n}.png'),**k)
    Q=lambda s:g.evaluate(s); D=lambda:Q("()=>$('#velina').hidden?null:[$('#domanda h2').textContent,$('#dmp').textContent,[...$('#domanda').querySelectorAll('.scelte button')].map(b=>b.textContent)]"); largo=lambda:Q("()=>document.documentElement.scrollWidth<=innerWidth"); coda=lambda:Q("()=>$$('#sql .riga').map(r=>[r.querySelector('h3').textContent,r.querySelector('.dida').textContent,[...r.querySelectorAll('button')].map(b=>b.textContent)])"); attivo=lambda:Q("()=>document.activeElement.dataset.az||document.activeElement.id||document.activeElement.textContent")
    def fin(f,s=6):
        t=time.time()+s
        while time.time()<t:
            if (z:=f()): return z
            g.wait_for_timeout(50)
        return z
    # la pagina nuova: un elenco solo (coda in cima, poi il catalogo) e accanto i dettagli della voce scelta
    CODA="""()=>(VO.scarica||[]).filter(x=>x.k.startsWith('q-')).map(x=>{const d=document.createElement('div');d.innerHTML=x.det();return[d.querySelector('h2').textContent,d.querySelector('p').textContent,[...d.querySelectorAll('button')].map(b=>b.textContent)]})"""
    RIGHE="""()=>{let g='';const r=[];for(const e of $('#scarica .voci').children){if(e.matches('h2'))g=e.textContent;else if(e.matches('.voce[data-i^="c-"]'))r.push([e.querySelector('b').textContent,e.querySelector('small').textContent,g])}return r}"""
    coda=lambda:Q(CODA); righe=lambda:Q(RIGHE); det=lambda:Q("()=>$('#scarica .det').innerText"); tel=dict(viewport={'width':402,'height':874},device_scale_factor=2,has_touch=True,is_mobile=True); tvv=dict(viewport={'width':1540,'height':700},user_agent='Mozilla/5.0 (PlayStation; PlayStation 5/14.42) AppleWebKit/605.1.15')
    def apriV(k): g.click(f'#scarica .voce[data-i="{k}"]'); g.wait_for_timeout(60)
    def apriQ(n): apriV('q-'+F.coda[n]['id'])
    attivo=lambda:Q("()=>{const a=document.activeElement;return a.dataset.az||a.id||a.dataset.i||a.textContent}")
    def parte_computer():
        global x,g
        x,g=apri(M(),K+IT,viewport={'width':1366,'height':768})
        ok('la scheda c\'è, fra File e Versioni',Q("()=>$$('.indice button').map(b=>b.textContent)")==['Stato','Spazio','File','Scarica','Versioni','Diagnosi'] and Q("()=>$('.indice [aria-current]').textContent")=='Scarica' and Q("()=>$('#sh').textContent")=='Scarica' and coda()==[],Q("()=>$('.indice').textContent"))
        c=righe(); ok('catalogo: prima gli aggiornamenti, con la mia versione e la loro',c==[['Alfa','1.0 → 1.1','Da aggiornare'],['Gamma','3','Da installare'],['Rotto','1','Da installare'],['Beta','2.0','Già installati']],c); scatta('1vuota')
        apriV('c-alfa'); a=Q("()=>$('#scarica .det p').textContent"); u=[]
        for k in('alfa','gamma','rotto','beta'): apriV('c-'+k); u+=Q("()=>$$('#scarica .det a').map(a=>a.href)")
        ok('descrizioni e indirizzi del catalogo sono solo testo',a=='Does <b>alpha</b> things' and u and all(i.startswith('https://') for i in u),(a,u))
        g.fill('#sl','https://esempio.it/una-pagina'); g.keyboard.press('Enter'); z=fin(lambda:(d:=D()) and 'riuscito' in d[0] and d); ok('una pagina invece di un file: lo spiega',z and 'pagina GitHub' in z[1],z); g.click('[data-d=chiudi]'); ok('e l\'indirizzo resta lì da correggere',Q("()=>$('#sl').value")=='https://esempio.it/una-pagina')
        g.fill('#sl','https://github.com/a/tanti'); g.click('#scb'); z=fin(lambda:(d:=D()) and 'tanti' in d[0] and d); ok('un progetto: versione, data, autore, e tutti i file',z and z[0]=='tanti 1.2' and '20 dicembre 2026' in z[1] and 'versione di prova' in z[1] and Q("()=>$$('[data-g]').length")==9 and 'file-1<i>.zip' in Q("()=>$('.trova').textContent"),z); scatta('2progetto')
        ok('dove metterlo: i dischi su cui si scrive',Q("()=>[...$('#dms').options].map(o=>o.value)")==['/data/downloads','/mnt/usb0'],Q("()=>$('#dms').innerHTML")); g.select_option('#dms','/mnt/usb0'); g.click('[data-g="1"]'); g.click('[data-g="3"]'); g.wait_for_timeout(300); q=[q for v,q in F.chiesti if v=='accoda']; ok('se ne prendono quanti se ne vuole, nel posto scelto e con la loro impronta',[(a['nome'],a['via'],len(a['sha'])) for a in q]==[('file-2<i>.zip','/mnt/usb0',64),('file-4<i>.zip','/mnt/usb0',64)] and Q("()=>$$('[data-g]:disabled').length")==2 and D()[2]==['Fatto'],(q,D())); g.click('[data-d=chiudi]')
        F.coda[0].update(b=100_000_000,fatti=43_500_000); fin(lambda:'43%' in Q("()=>$('#sh').textContent")); apriQ(0); z=coda(); ok('la coda sta in cima: quanto, a che velocità, quanto manca',Q("()=>$('#sh').textContent")=='Scarico 43%' and Q("()=>VO.scarica[0].k.startsWith('q-')&&$('#scarica .voci h2').textContent")=='La coda' and Q("()=>$$('#scarica .voce small').slice(0,2).map(e=>e.textContent)")==['43%','In attesa'] and z[0][1]=='43,5 MB su 100 MB, 3,4 MB/s, manca meno di un minuto.' and z[1][1]=='Aspetta il suo turno.' and Q("()=>$('#scarica .det [role=progressbar]').ariaValueNow")=='43',(z,Q("()=>$('#scarica .voci').innerText"))); scatta('3coda')
        g.focus('[data-az^="pausa:"]'); g.keyboard.press('Enter'); fin(lambda:'In pausa' in coda()[0][1]); g.wait_for_timeout(150); ok('pausa, e il pulsante resta sotto le dita',coda()[0][2]==['Riprendi','Annulla'] and attivo().startswith('riprendi:'),(coda(),attivo())); g.keyboard.press('Enter'); fin(lambda:'su 100' in coda()[0][1] and 'pausa' not in coda()[0][1]); F.coda[0]['stato']='controlla'; fin(lambda:'identico' in coda()[0][1]); ok('mentre controlla lo dice','Controllo che sia identico' in coda()[0][1],coda())
        F.coda[0].update(stato='fatto',fatti=100_000_000); F.coda[1].update(stato='aspetta',errore='rete',fatti=5000); fin(lambda:'È in' in coda()[0][1]); z=coda(); ok('finito: dov\'è, e che è quello vero; caduto: che riprova da solo','È in /mnt/usb0, 100 MB. È identico' in z[0][1] and z[0][2]==['Apri la cartella','Togli dall\'elenco'] and 'interrotto. Riprovo da solo' in z[1][1],z)
        F.coda[1].update(stato='rotto',errore='impronta'); fin(lambda:'buttato' in coda()[1][1]); ok('se non è il file giusto lo dice, e si può riprovare',coda()[1][2]==['Riprova','Annulla'] and Q("()=>$$('#scarica .voce small')[1].className")=='male',coda()); apriQ(1); g.click('#scarica .det [data-az^="togli:"]'); fin(lambda:len(coda())==1); ok('annullato: sparisce',len(coda())==1)
        F.t['/mnt/usb0/file-2<i>.zip']=100; apriQ(0); g.click('#scarica .det [data-az^="cartella:"]'); g.wait_for_timeout(900); ok('apre la cartella in File, sul file arrivato',Q("()=>[$('#file').hidden,FV,VF[CI]?.n]")==[False,'/mnt/usb0','file-2<i>.zip'],Q("()=>[FV,VF[CI]?.n]")); g.click('[data-fa=menu]'); ok('da File si parte per scaricare qui','Scarica qui da un collegamento' in Q("()=>$('#domanda').textContent")); g.click('[data-d=link]'); g.wait_for_timeout(300)
        g.fill('#sl','https://cdn.esempio.it/buono'); g.keyboard.press('Enter'); z=fin(lambda:(d:=D()) and 'gioco' in d[0] and d); ok('un file solo: nome, sito, e la cartella da cui sei partito',z and z[0]=='gioco.zip' and 'cdn.esempio.it' in z[1] and Q("()=>$('#dms').value")=='/mnt/usb0' and z[2]==['Annulla','Scarica'],z); scatta('4uno'); g.click('#domanda [data-g="0"]'); fin(lambda:len(coda())==2); g.wait_for_timeout(200); ok('in coda, già scelto, e il campo è pulito',D() is None and Q("()=>$('#sl').value")=='' and coda()[1][0]=='gioco.zip' and 'gioco.zip' in det(),(D(),coda(),det()))
        F.lento=.5; apriV('c-alfa'); g.click('[data-az="installa:alfa"]'); z=fin(D); w=fin(lambda:(d:=D()) and 'pronto' in d[0] and d); ok('aggiorna un programma: lo fa Payload Manager, e dice cosa resta da fare',z and z[0]=='Installo Alfa' and w and 'La 1.1 è in Payload Manager' in w[1] and [q for v,q in F.chiesti if v=='installa']==[{'prog':'alfa','da':'https://cat.esempio.it/p.json'}],(z,w)); scatta('5pronto'); g.click('[data-d=chiudi]'); F.lento=0
        apriV('c-rotto'); g.click('[data-az="installa:rotto"]'); z=fin(lambda:(d:=D()) and 'riuscito' in d[0] and d); ok('se non ci riesce riporta quello che dice, come testo',z and '«Download <failed>»' in z[1] and 'rimasta com\'era' in z[1],z); g.click('[data-d=chiudi]')
        g.select_option('#scf','av'); ok('filtro',[a[0] for a in righe()]==['Alfa']); g.click('[data-l=en]'); g.wait_for_timeout(200); z=Q("()=>$('#scarica').innerText+$('.indice').innerText"); ok('in inglese non resta italiano','Download' in z and 'Update available' in z and not any(w in z for w in('Scaric','coda','Mostra','Apri','Togli',' su ','Annulla','aggiornare')),z); g.click('[data-l=it]'); g.select_option('#scf','')
        # Versioni: il pulsante che porta all'aggiornamento
        g.click('[data-v=versioni]'); g.wait_for_timeout(500); z=Q("()=>VO.versioni.filter(x=>x.k.startsWith('p-')).map(x=>{const d=document.createElement('div');d.innerHTML=x.det();return[x.t,x.g,d.querySelector('[data-az]')?.dataset.az||'']})"); ok('Versioni: chi è da aggiornare ha il suo pulsante',sorted(z)==[['Alfa','Da aggiornare','aggiorna:alfa|https://github.com/a/alfa'],['Beta','Aggiornati',''],['Mano','Da aggiornare','github:https://github.com/a/mano']],z)
        g.click('#versioni .voce[data-i^="p-"]:has-text("Mano")'); g.click('[data-az^="github:"]'); z=fin(lambda:(d:=D()) and 'mano' in d[0] and d); ok('caricato a mano: prende il file dalla pagina dell\'autore',z and z[0]=='mano.elf' and 'Versione 1.0' in z[1],z); g.click('#domanda [data-g="0"]'); fin(lambda:not Q("()=>$('#scarica').hidden")); F.coda[-1].update(stato='fatto',fatti=5_000_000); fin(lambda:'Payload Manager' in str(coda()[-1][2])); apriQ(-1); g.click('#scarica .det [data-az^="inpm:"]'); z=fin(lambda:(d:=D()) and 'pronto' in d[0] and d); ok('e da qui entra in Payload Manager',z and [q for v,q in F.chiesti if v=='in_pm']==[{'via':'/data/downloads/mano.elf'}],(z,F.chiesti[-3:])); x.close()
        x,g=apri(M(pm=False),K+IT,viewport={'width':1366,'height':768}); ok('Payload Manager spento: lo dice, e i collegamenti funzionano lo stesso','non risponde' in Q("()=>$('#scd').textContent") and Q("()=>!!$('#sl')&&$('#scm').hidden"),Q("()=>$('#scd').textContent")); x.close()
    def parte_app():
        global x,g
        x,g=apri(M(neg=NEG),K+IT,viewport={'width':1366,'height':768}); fin(lambda:len(righe())==40); z=righe()
        ok('un elenco solo: prima gli aggiornamenti di app e programmi, poi le più scaricate',z[:3]==[['Aggiornami','1.00 → 1.2.3','Da aggiornare'],['Alfa','1.0 → 1.1','Da aggiornare'],['Zeta <b>popolare</b>','1.00','Da installare']],z[:5]); scatta('11app')
        ok('le icone solo dal catalogo, e se mancano ci sono le iniziali',Q("()=>$$('#scarica .voce img').every(i=>i.src.startsWith('https://prosperostore.net/'))") and Q("()=>$$('#scarica .voce[data-i^=\"c-\"]').every(d=>d.querySelector('img,.ico'))"),Q("()=>$('#scarica .voce').outerHTML")); g.click('#scarica .voci>[data-az="altri:"]'); ok('gli altri un po\' per volta, e si continua da lì',len(righe())==80 and Q("()=>document.activeElement===$$('#scarica .voce[data-i^=\"c-\"]')[40]"),(len(righe()),attivo()))
        g.select_option('#scg','music'); ok('per categoria',[[a[0],a[2]] for a in righe()]==[['Doppio Due','Già installati']],righe()); g.select_option('#scg','utilities'); g.fill('#scq','doppio'); z=righe(); apriV('c-PPSA90003'); fin(lambda:'Nuovo' in det()); ok('due app con lo stesso codice: la mia è quella col mio nome, e per l\'altra lo spiega senza pulsante',[[a[0],a[2]] for a in z]==[['Doppio Uno','Da installare']] and 'stesso codice di Doppio Due' in det() and not Q("()=>$('#scarica .det [data-az]')"),(z,det()))
        g.select_option('#scg',''); g.fill('#scq','già'); g.fill('#scq','GIA posto'); ok('la ricerca non bada ad accenti e maiuscole, e il campo resta attivo',[a[0] for a in righe()]==['Già a posto'] and Q("()=>document.activeElement.id")=='scq',righe()); apriV('c-PPSA90002'); fin(lambda:'firma' in det()); ok('se le novità non sono firmate lo dice','non porta la firma' in det(),det()); g.fill('#scq','formato'); apriV('c-PPSA90005'); ok('un formato che non so installare: niente pulsante',not Q("()=>$('#scarica .det [data-az]')") and 'non so installare' in det(),det()); g.fill('#scq','introvabile'); ok('niente trovato','Niente in questo elenco' in Q("()=>$('#scarica .voci').textContent"))
        g.fill('#scq','aggiornami'); apriV('c-PPSA90001'); fin(lambda:'Riga due' in det()); z=det().replace('1º','1'); ok('la scheda: categoria, peso, autore, novità come testo e pagina dell\'autore',all(w in z for w in('Emulatori','12 MB','Tizio','la chiama 2.0','1 dicembre 2026','- Nuovo <i>menu</i>','1.2.3')) and Q("()=>$('#scarica .det a').href")=='https://github.com/t/app',z); scatta('12scheda')
        g.click('[data-az="app:PPSA90001"]'); z=fin(D); ok('prima di sostituire quella che hai lo chiede, e non è ancora partito niente',z and z[0]=='Aggiornare Aggiornami?' and '1.2.3' in z[1] and z[2]==['Annulla','Aggiorna'] and not [1 for v,_ in F.chiesti if v=='app'],z); g.click('#domanda .scelte button >> nth=0'); g.wait_for_timeout(200); ok('Annulla: non cambia niente',D() is None and not [1 for v,_ in F.chiesti if v=='app']); si=lambda:(g.click('[data-az="app:PPSA90001"]'),fin(D),g.click('#domanda .scelte button >> nth=1'))
        si(); z=fin(lambda:(d:=D()) and 'riuscito' in d[0] and d); ok('app aperta: dice di chiuderla',z and 'Chiudila sulla PS5' in z[1],z); g.click('[data-d=chiudi]')
        si(); fin(lambda:len(F.coda)==1 and Q("()=>VO.scarica[0].k.startsWith('q-')")); g.wait_for_timeout(300); ok('installa: va in coda, e la coda si vede anche se stavi cercando',D() is None and coda() and coda()[0][0]=='Aggiornami' and Q("()=>SC.scarica.startsWith('q-')&&$('#scarica .voce.sel').getBoundingClientRect().top>0") and Q("()=>$('#scq').value")=='',(D(),coda(),attivo())); F.coda[0].update(stato='monta',b=30_000_000,fatti=15_000_000); fin(lambda:'50%' in Q("()=>$('#sh').textContent")); ok('mentre la estrae lo dice',Q("()=>$('#sh').textContent")=='Installo 50%' and coda()[0][1]=='La preparo per i giochi: 15 MB su 30 MB.',(Q("()=>$('#sh').textContent"),coda())); scatta('13monta'); F.coda[0].update(stato='fatto'); fin(lambda:'Installata' in coda()[0][1]); ok('finita: dov\'è, e niente pulsanti inutili',coda()[0][1]=='Installata: è tra i tuoi giochi.' and coda()[0][2]==['Togli dall\'elenco'],coda())
        apriV('c-PPSA90001'); g.click('[data-l=en]'); g.wait_for_timeout(200); z=Q("()=>$('#scarica').innerText"); ok('in inglese anche le app','Update available' in z and 'all categories' in Q("()=>$('#scg').textContent") and not any(w in z for w in('Installat','Emulatori','Mostr','la chiama','Pagina','Di Tizio','tutte','Peso')) and Q("()=>$('#scq').placeholder")=='anything',z); x.close()
    def parte_telefono():
        global x,g
        x,g=apri(M(),IT,**tel); ok('telefono nuovo: prima il codice, e non mostra altro',not g.is_visible('#scarica .elenco') and Q("()=>!$('#sl')") and 'appare sulla TV' in Q("()=>$('#ss').textContent"),Q("()=>$('#scarica').innerText")); scatta('6codice'); g.click('[data-az="chiave:"]'); g.fill('#dmc','123456'); g.click('[data-d=entra]'); fin(lambda:Q("()=>!!$('#sl')")); g.wait_for_timeout(500); ok('col codice si apre lì, senza saltare su File',Q("()=>[$('#scarica').hidden,!!$('#sl')]")==[False,True] and g.is_visible('#scarica .elenco'))
        F.coda=[{'id':'1'*32,'stato':'prende','b':3*G,'fatti':G,'firma':True,'errore':'','n':'un-nome-di-file-molto-lungo-che-non-ha-spazi-e-deve-andare-a-capo_v1.2.3.ffpkg','via':'/data/downloads','sito':'x'}]; Q('()=>{leggiS()}'); fin(lambda:len(coda())==1); a=largo() and Q("()=>$$('.indice button').every(b=>b.scrollWidth<=b.clientWidth&&b.getBoundingClientRect().right<=innerWidth)"); apriQ(0); ok('telefono: niente esce dallo schermo, le schede ci stanno tutte, e la voce toccata si apre',a and largo() and g.is_visible('#scarica .det [data-az^="pausa:"]') and not g.is_visible('#scarica .voci'),Q("()=>$$('.indice button').map(b=>[b.scrollWidth,b.clientWidth])")); scatta('7telefono'); g.click('#scarica .torna'); ok('Indietro torna all\'elenco',g.is_visible('#scarica .voci'))
        g.fill('#sl','https://github.com/a/tanti'); g.click('#scb'); fin(lambda:(d:=D()) and 'tanti' in d[0]); ok('telefono: l\'elenco dei file sta nella finestra',Q("()=>{const b=$('#domanda').getBoundingClientRect();return b.left>=0&&b.right<=innerWidth}")); scatta('8telefono'); x.close()
        x,g=apri(M(),K,viewport={'width':375,'height':700},has_touch=True,is_mobile=True); ok('telefono piccolo, in inglese: le schede ci stanno',largo() and Q("()=>$$('.indice button').every(b=>b.scrollWidth<=b.clientWidth&&b.getBoundingClientRect().right<=innerWidth)"),Q("()=>$$('.indice button').map(b=>[b.textContent,b.scrollWidth,b.clientWidth,b.getBoundingClientRect().right])")); x.close()
        x,g=apri(M(neg=NEG,pm=False),K+IT,**tel); fin(lambda:len(righe())==40); g.fill('#scq','aggiornami'); apriV('c-PPSA90001'); fin(lambda:'Riga due' in det()); ok('telefono, senza Payload Manager: le app ci sono e niente esce dallo schermo',largo() and 'non risponde' in Q("()=>$('#scd').textContent")); scatta('14telefono'); x.close()
    def parte_tv():
        global x,g
        x,g=apri(M(tv=True,neg=NEG,tardi=1.2),IT,'#file',**tvv); g.keyboard.press('F6'); fin(lambda:len(righe())==40); g.wait_for_timeout(300); z=Q("()=>[document.activeElement.matches('.voce.sel'),$('#tx')?.textContent||'']"); ok('TV: il catalogo arriva dopo, e la prima voce è già scelta con la croce scritta in basso',z[0] and z[1],z); Q("()=>{SC.scarica=VO.scarica[0].k;disegna('scarica');casaV();scegli()}"); visti=[attivo()]
        for _ in range(8): g.keyboard.press('ArrowDown'); g.wait_for_timeout(60); visti.append(attivo())
        ok('TV: con le frecce si scorrono le app',visti[0]=='c-PPSA90001' and all(a.startswith('c-') for a in visti) and len(set(visti))==9,visti); Q("()=>{$('#scf').focus();scegli()}"); g.keyboard.press('ArrowRight'); g.wait_for_timeout(150); a=attivo(); g.keyboard.press('ArrowRight'); g.wait_for_timeout(150); ok('TV: categoria e ricerca si raggiungono di lato',(a,attivo())==('scg','scq'),(a,attivo())); scatta('15tv')
        g.keyboard.press('F1'); g.wait_for_timeout(250); z=D(); ok('TV: il triangolo apre la ricerca con la tastiera a schermo',z and Q("()=>$$('.tastiera button').length")>30,z)
        for t in'zeta': Q(f"()=>{{$('[data-tasto={t}]').focus({{preventScroll:true}});scegli()}}"); g.mouse.click(5,5); g.wait_for_timeout(50)
        Q("()=>{$('[data-d=salva]').focus();scegli()}"); g.mouse.click(5,5); g.wait_for_timeout(300); ok('TV: e la ricerca trova',D() is None and [a[0] for a in righe()]==['Zeta <b>popolare</b>'],(D(),righe()[:3])); x.close()
        due=[{'id':str(i)*32,'stato':'prende' if i==1 else 'aspetta','b':100_000_000,'fatti':30_000_000 if i==1 else 0,'firma':False,'errore':'','n':f'gioco-{i}.zip','via':'/data/downloads','sito':'x'} for i in(1,2)]
        x,g=apri(M(tv=True,coda0=due),IT,**tvv); fin(lambda:len(coda())==2 and len(righe())==4); g.keyboard.press('F5'); g.keyboard.press('F6'); g.wait_for_timeout(300); visti=[attivo()]
        for _ in range(5): g.keyboard.press('ArrowDown'); g.wait_for_timeout(60); visti.append(attivo())
        k=Q("()=>VO.scarica.map(x=>x.k)"); ok('TV: con le frecce si passa dalla coda al catalogo',k[:2]==['q-'+'1'*32,'q-'+'2'*32] and set(visti)==set(k),(visti,k)); scatta('10tv')
        Q("()=>{SC.scarica='c-alfa';disegna('scarica');casaV();scegli()}"); g.keyboard.press('ArrowRight'); g.wait_for_timeout(200); a=attivo(); g.mouse.click(5,5); z=fin(lambda:(d:=D()) and 'pronto' in d[0] and d); ok('TV: a destra c\'è il pulsante, e con la croce aggiorna',a=='installa:alfa' and z,(a,D())); g.mouse.click(5,5); g.wait_for_timeout(300); ok('TV: chiusa la finestra si torna alla voce',D() is None and attivo() in('c-alfa','installa:alfa'),attivo())
        g.keyboard.press('F6'); g.wait_for_timeout(250); a=Q("()=>location.hash"); g.keyboard.press('F5'); g.keyboard.press('F5'); g.wait_for_timeout(300); ok('TV: L1 e R1 passano anche di qui',a=='#versioni' and Q("()=>location.hash")=='#file',(a,Q("()=>location.hash"))); F.coda=[]; g.keyboard.press('F6'); fin(lambda:not coda() and '192' in Q("()=>$('#ss').textContent")); ok('TV: niente campo da scrivere, dice dove aprirla',Q("()=>!$('#sl')") and 'apri 192.168.1.50:' in Q("()=>$('#ss').textContent"),Q("()=>$('#ss').textContent")); x.close()
    x=g=None; parti={'computer':parte_computer,'app':parte_app,'telefono':parte_telefono,'tv':parte_tv}; chi=os.environ.get('PARTE'); [f() for n,f in parti.items() if chi in(None,'',n)]; b.close()
ok('nessun errore nella pagina',not err,err); print(sum(esiti),'su',len(esiti)); sys.exit(not all(esiti))
