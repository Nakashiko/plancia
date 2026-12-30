"""Diagnosi: chi si e' chiuso e quando, e il rapporto senza dati personali. uso: prova_crash_pagina.py <p.html> <p-tv.html> [cartella foto]"""
import datetime,json,os,pathlib,re,sys
from playwright.sync_api import sync_playwright
P,PT=(pathlib.Path(a).read_text('utf8') for a in sys.argv[1:3]); foto=pathlib.Path(sys.argv[3]) if len(sys.argv)>3 else None; esiti=[]; err=[]
def ok(n,v,x=''): esiti.append(bool(v)); print(('ok   ' if v else 'NO   ')+n,'' if v else repr(x)[:900],flush=True)
Z=datetime.timezone.utc; ORA=int(datetime.datetime(2026,12,20,12,0,tzinfo=Z).timestamp()); g_fa=lambda n,s=0:ORA-n*86400-s
E=lambda c,t,i='',fw='14.42',**k:{'c':c,'id':i,'t':t,'fw':fw,**k}; G='CE-108255-1'; S='CE-108262-9'
T=lambda i,n,**k:{'id':i,'nome':n,'ver':'01.020.000','interni':10**9,'esterni':0,'icona':0,'sfondo':0,'hb':0,'uri':'','creata':'','esterno':0,'parziale':0,'secondi':-1,'ultima':'',**k}
ERR=[E(G,g_fa(1),'PPSA00001'),E(G,g_fa(1,300),'PPSA00001'),E(G,g_fa(1,7200),'PPSA00001'),E(G,g_fa(40),'PPSA00001',fw='13.00'),       # tre volte: i primi due sono lo stesso momento
 E(S,g_fa(2)),E('CE-112988-9',g_fa(3)),E('NW-102261-2',g_fa(3)),E('NW-102261-2',g_fa(4)),E('CE-100096-6',g_fa(90)),
 E(G,g_fa(5),'PPSA00009',n='<img src=x onerror=window.rotto=1>'),E(G,g_fa(400),'CUSA00007',fw='12.02',n='Vecchio Gioco'),E(G,g_fa(6),'NPXS40000'),E(G,g_fa(7)),
 *[E(G,g_fa(10+i),'PLZZ00001') for i in range(23)],E(S,g_fa(1000),fw='7.61')]
ERR.sort(key=lambda e:-e['t'])
PR=[{'file':'zftpd.elf','nome':'zftpd','id':'zftpd','segno':'','ver':'1.8','da':'r','corre':1,'letta':'c'},{'file':'mario-rossi.elf','nome':'mario-rossi','id':'','segno':'','ver':'','da':'l','corre':1,'letta':''},{'file':'kstuff.elf','nome':'kstuff','id':'','segno':'','ver':'','da':'l','corre':1,'letta':''},{'file':'plancia.elf','nome':'plancia','id':'','segno':'plancia','ver':'0.15','da':'l','corre':1,'letta':'f'},{'file':'fermo.elf','nome':'Fermo','id':'fermo','segno':'','ver':'2','da':'r','corre':0,'letta':'c'}]
def dati(**k): return{'modulo':'0.16','fw':'14.42','fwn':0x14420000,'libero':100*10**9,'totale':600*10**9,'letti':ORA,'db':True,'misura':False,'ftp':True,'elf':True,'riquadro':True,'sm':True,'indirizzo':'192.168.7.20','programmi':PR,'errori':ERR,
 'avvio':{'spento':0,'attesa':0,'voci':[{'posto':'zftpd','nome':'zftpd','corre':1,'manca':0},{'posto':'mario-rossi','nome':'mario-rossi','corre':1,'manca':0}]},'titoli':[T('PPSA00001','Gioco Segreto'),T('PLZZ00001','App Fatta In Casa',hb=1)],**k}
class St: d=dati()
def pagina(b,testo,lingua='it',**k):
    x=b.new_context(reduced_motion='reduce',accept_downloads=True,**{'locale':'it-IT','timezone_id':'Europe/Rome','viewport':{'width':1280,'height':900},**k}); x.add_init_script(f"localStorage.lingua='{lingua}'"); g=x.new_page(); g.on('pageerror',lambda e:err.append(str(e)[:300]))
    def r(q):
        u=q.request.url
        if u.endswith('/api/console'): q.fulfill(body=json.dumps(St.d),content_type='application/json')
        elif u.split('#')[0].endswith(':9190/'): q.fulfill(body=testo,content_type='text/html; charset=utf-8')
        else: q.fulfill(status=404,body='')
    g.route('**/*',r); g.set_default_timeout(6000); g.goto('http://127.0.0.1:9190/#diagnosi',timeout=30000); g.wait_for_function("()=>D!=VUOTA"); g.wait_for_timeout(300); return x,g
RIGHE='''()=>$$('#diagnosi .voce[data-i^="r-"]').map(d=>[d.querySelector('b').textContent,d.querySelector('small').textContent,d.querySelectorAll('.linea i').length])'''
DET="()=>$('#diagnosi .det').innerText"
def scegli(g,k): g.evaluate("k=>scegliV('diagnosi',(VO.diagnosi.find(x=>x.k==k)||VO.diagnosi.find(x=>x.k.startsWith('r-')&&x.t.includes(k))).k)",k)
rap=lambda g:(scegli(g,'rapporto'),g.evaluate("()=>$('#rapt').textContent"))[1]
def scatta(g,n):
    if foto: foto.mkdir(exist_ok=True); g.screenshot(path=str(foto/f'crash-{n}.png'))
with sync_playwright() as p:
    b=p.chromium.launch(channel=os.environ.get('PLANCIA_BROWSER','msedge'),headless=True); x,g=pagina(b,P)
    r=g.evaluate(RIGHE); m={a:(v,n) for a,v,n in r}
    ok('una riga per ogni gioco che si è chiuso, più il sistema',len(r)==7 and set(m)=={'Gioco Segreto','Software di sistema','<img src=x onerror=window.rotto=1>','App di sistema','Titolo non indicato','App Fatta In Casa','Vecchio Gioco'},r)
    ok('chiusure a meno di dieci minuti: una volta sola',m['Gioco Segreto']==('3',3),m['Gioco Segreto']); ok('una sola volta si scrive al singolare',m['Vecchio Gioco']==('1',1) and (scegli(g,'Vecchio'),'1 volta' in g.evaluate(DET))[1],g.evaluate(DET))
    ok('il conto va oltre gli ultimi 30 giorni',m['Software di sistema']==('2',2) and m['App Fatta In Casa'][0]=='23',m); ok('in cima il più recente',[a for a,_,_ in r][:2]==['Gioco Segreto','Software di sistema'],r)
    ok('un nome preso dal registro resta testo',g.evaluate("()=>window.rotto===undefined&&!$('#diagnosi img')")); ok('dice da quando parte il registro',str((datetime.datetime.fromtimestamp(g_fa(1000),Z)).year) in g.evaluate("()=>$('#diagnosi .voci').innerText"),g.evaluate("()=>$('#diagnosi .voci').innerText"))
    pos=g.evaluate("()=>$$('#diagnosi .linea').map(l=>[...l.querySelectorAll('i')].map(i=>parseFloat(i.style.left)))"); ok('i segni stanno sulla linea, dal più recente',all(0<=v<=100 for l in pos for v in l) and all(l==sorted(l,reverse=True) for l in pos),pos)
    s=pos[[a for a,_,_ in r].index('Software di sistema')]; ok('il segno cade nel punto giusto',s[1]==0 and abs(s[0]-(1-2*86400/(ORA-g_fa(1000)))*100)<.02,s)
    an=g.evaluate("()=>[$$('.capo.anni .q span').map(a=>[a.textContent,a.style.left]),[...$('#diagnosi .linea').querySelectorAll('u')].map(a=>a.style.left)]"); ok('gli anni in alto combaciano con le tacche',[a[0] for a in an[0]]==['2025','2026'] and [a[1] for a in an[0]]==an[1],an)
    q=g.evaluate("()=>{const a=$('.capo.anni .q').getBoundingClientRect(),b=$('#diagnosi .linea').getBoundingClientRect();return[a.left-b.left,a.width-b.width]}"); ok('la scala è allineata alle righe',all(abs(v)<1 for v in q),q)
    g.locator('#diagnosi .voce[data-i="r-PPSA00001"]').click(); d=g.evaluate(DET); ok('la riga scelta dà data, ora e firmware',d.count('firmware')==3 and 'firmware 13.00' in d and re.search(r'19 dicembre 2026.*13:00',d) and 'versione 1.20' in d,d)
    scegli(g,'Vecchio'); d=g.evaluate(DET); ok('dice se non è più installato','Non è più tra i titoli installati' in d,d)
    scegli(g,'App Fatta'); d=g.evaluate("()=>$('#diagnosi .det').querySelectorAll('li').length"); ok('elenco lungo tagliato, con il resto contato',d==21 and 'e altre 3' in g.evaluate(DET),d)
    scegli(g,'r-PPSA00001'); g.evaluate("()=>casaV('diagnosi')"); St.d=dati(errori=[E(G,ORA-60,'PPSA00001'),*ERR]); g.evaluate("()=>carica()"); g.wait_for_timeout(300); ok('una chiusura nuova aggiorna il conto e la riga resta scelta',g.evaluate("()=>[SC.diagnosi,$('#diagnosi .voce.sel small').textContent,document.activeElement===$('#diagnosi .voce.sel')]")==['r-PPSA00001','4',True],g.evaluate(RIGHE)[:1])
    St.d=dati(); g.evaluate("()=>carica()"); g.wait_for_timeout(300); scatta(g,'pc')
    # --- l'errore di sistema: la PS5 lo scrive anche mentre si accende, quindi niente «si è chiuso», niente allarme e niente consiglio che ne aggiunge un altro
    St.d=dati(errori=sorted([E(S,g_fa(n)) for n in(0,1,2,3)]+[E(G,g_fa(1),'PPSA00001')],key=lambda e:-e['t'])); g.evaluate("()=>carica()"); g.wait_for_timeout(300); k=g.evaluate("()=>{const c=CA.find(c=>c.k=='sistema');return[c.t,c.e[0],seguire().some(c=>c.k=='sistema'),seguire().length]}")
    ok('errore di sistema: si chiama errore, non chiusura',k[0]=='Errore del software di sistema',k); ok('ripetuto quattro volte non diventa un caso da seguire, un gioco sì',k[1:]==['',False,1],k)
    scegli(g,'sistema'); d=g.evaluate(DET); ok('spiega che può arrivare dall\'accensione e non dice di spegnere','anche mentre si accende' in d and 'Spegni la console' not in d and 'si è chiuso' not in d,d); scatta(g,'sistema')
    ok('il titolo dell\'elenco parla di chiusure e di errori','Chiusure ed errori, dal' in g.evaluate("()=>$('#diagnosi .voci').textContent")); St.d=dati(); g.evaluate("()=>carica()"); g.wait_for_timeout(300)
    # --- il rapporto
    t=rap(g); fuori=['Segreto','Vecchio','Fatta In Casa','PPSA0','CUSA0','PLZZ','NPXS','onerror','mario','192.168','CE-112988-9']; ok('il rapporto non contiene nomi, codici dei giochi, file, indirizzi o negozio',not [f for f in fuori if f in t],[f for f in fuori if f in t]); ok('nel rapporto non c\'è nessun orario',not re.search(r'\d{1,2}:\d\d',t),t)
    ok('ci sono firmware, spazio e versione',all(k in t for k in('Plancia 0.16','Firmware 14.42','100 GB su 600')),t[:200]); ok('programmi: i conosciuti per nome, quello a mano solo contato',re.search(r'^Programmi in funzione: zftpd 1\.8, kstuff, uno caricato a mano$',t,re.M) and re.search(r'^Avvio automatico: zftpd in funzione, uno caricato a mano$',t,re.M),t[:400]); ok('un programma fermo non risulta in funzione','Fermo' not in t)
    ok('i giochi sono numerati, col tipo',re.search(r'^Gioco 1 \(PS5, installato\)$',t,re.M) and re.search(r'^Gioco \d \(homebrew, installato\)$',t,re.M) and re.search(r'^Gioco \d \(PS4, non più installato\)$',t,re.M),t); ok('lo stesso giorno sta su una riga','19 dicembre 2026, firmware 14.42  x2' in t,t)
    ok('altri codici: solo gli ultimi 30 giorni, contati','NW-102261-2  x2' in t and 'CE-100096-6' not in t,t[-200:])
    g.locator('#rnomi').select_option('1'); t2=rap(g); ok('coi nomi, solo se lo scegli','Gioco Segreto PPSA00001 (PS5, installato, 1.20)' in t2 and 'Vecchio Gioco CUSA00007' in t2 and 'mario' not in t2,t2); g.locator('#rnomi').select_option(''); g.wait_for_timeout(100); ok('e si torna indietro',rap(g)==t)
    with g.expect_download() as w: g.locator('#rfile').click()
    f=pathlib.Path(w.value.path()).read_bytes().decode('utf-8-sig'); ok('il file è uguale a quello che si legge',f==t and w.value.suggested_filename=='plancia-rapporto.txt',(w.value.suggested_filename,f[:80]))
    g.evaluate("()=>{window.preso='';Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>{preso=t}},configurable:true})}"); g.locator('#rcopia').click(); g.wait_for_timeout(100); ok('la copia è uguale e lo dice',g.evaluate("()=>[preso==$('#rapt').textContent,$('#rcopia').textContent]")==[True,'Copiato']); g.wait_for_timeout(2700); ok('poi il tasto torna al suo nome',g.evaluate("()=>$('#rcopia').textContent")=='Copia il testo'); g.locator('#diagnosi .voce >> nth=0').click(); g.locator('#rap').click(); g.wait_for_timeout(100); ok('il rapporto del singolo caso si copia ancora',g.evaluate("()=>[preso==CA.find(c=>c.k==SC.diagnosi).p,$('#rap').textContent]")==[True,'Copiato'])
    g.wait_for_timeout(2700); ok('e anche questo torna al suo nome',g.evaluate("()=>$('#rap').textContent")=='Copia il rapporto')
    g.evaluate("()=>$('[data-l=en]').click()"); g.wait_for_timeout(200); t=rap(g); ok('in inglese non resta italiano',g.evaluate("()=>$('#rcopia').textContent")=='Copy the text' and 'A report to ask for help' in g.evaluate(DET) and 'Crashes and errors, since' in g.evaluate("()=>$('#diagnosi .voci').textContent") and 'Game 1 (PS5, installed)' in t and not re.search(r'Gioco|installato|funzione|mano|Registro',t) and (scegli(g,'r-PPSA00001'),'3 times' in g.evaluate(DET))[1],t[:500]); x.close()
    # --- registro assente, vuoto, senza chiusure
    St.d=dati(errori=None); x,g=pagina(b,P); ok('registro non leggibile: niente elenco e niente rapporto',g.evaluate("()=>!VO.diagnosi.some(x=>x.k=='rapporto'||x.k.startsWith('r-'))&&/non mi ha fatto leggere/.test($('#diagnosi .voci').textContent)")); x.close()
    St.d=dati(errori=[]); x,g=pagina(b,P); ok('registro vuoto: lo dice, e il rapporto regge','Nessun errore' in g.evaluate("()=>$('#diagnosi .voci').textContent") and 'Registro: vuoto' in rap(g) and 'Nessuna' in rap(g),rap(g)); x.close()
    St.d=dati(errori=[E('NW-102261-2',g_fa(1))]); x,g=pagina(b,P); ok('nessuna chiusura: lo dice','nessun gioco si è chiuso' in g.evaluate("()=>$('#diagnosi .voci').textContent") and g.evaluate(RIGHE)==[]); x.close(); St.d=dati()
    # --- telefono e TV
    x,g=pagina(b,P,viewport={'width':375,'height':812},is_mobile=True,has_touch=True); z=g.evaluate("()=>[$('#diagnosi .linea').getBoundingClientRect().width>250,$$('#diagnosi .voce small').every(n=>n.getClientRects().length>0),$$('#diagnosi .voce').every(s=>s.scrollWidth<=s.clientWidth+3)]"); g.locator('#diagnosi .voce[data-i="r-PPSA00001"]').tap(); g.wait_for_timeout(150); z+=g.evaluate("()=>[document.documentElement.scrollWidth<=innerWidth,$('#diagnosi').classList.contains('aperto'),$('.torna').offsetParent!==undefined,/firmware 13.00/.test($('#diagnosi .det').innerText)]"); g.locator('#diagnosi .torna').tap(); z.append(g.evaluate("()=>!$('#diagnosi').classList.contains('aperto')")); ok('sul telefono ci sta tutto e si apre col dito',all(z),z); scatta(g,'telefono'); x.close()
    x,g=pagina(b,PT,viewport={'width':1540,'height':700}); scegli(g,'rapporto')
    z=g.evaluate("()=>[!$('#rcopia'),!$('#rapt'),$('#diagnosi .det').textContent]"); ok('sulla TV il rapporto rimanda al telefono',z[:2]==[True,True] and '192.168.7.20:9190' in z[2],z)
    visti=[]; g.evaluate("()=>{SC.diagnosi=VO.diagnosi[0].k;disegna('diagnosi');casaV()}")
    for _ in range(60):
        g.keyboard.press('ArrowDown'); g.wait_for_timeout(25); n=g.evaluate("()=>document.activeElement.dataset.i?.startsWith('r-')?document.activeElement.querySelector('b').textContent:''")
        if n and n not in visti: visti.append(n)
        if len(visti)==7: break
    ok('con le frecce si arriva a ogni riga',len(visti)==7,visti); ok('e sotto ci sono le sue date',g.evaluate("()=>$('#diagnosi .det').innerText.includes(document.activeElement.querySelector('b').textContent)&&$$('#diagnosi .det .date li').length>0"))
    for _ in range(25): g.keyboard.press('ArrowDown'); g.wait_for_timeout(40)
    z=g.evaluate("()=>{const q=$('#diagnosi .voce.sel').getBoundingClientRect();return[q.top,q.bottom,innerHeight]}"); ok('e si scende fino in fondo',g.evaluate("()=>SC.diagnosi")=='rapporto' and 0<z[0] and z[1]<=z[2],z); scatta(g,'tv'); x.close(); b.close()
ok('nessun errore nella pagina',not err,err); print(f'{sum(esiti)} su {len(esiti)}'); sys.exit(sum(esiti)!=len(esiti))
