"""La vetrina in cima a Stato: gli ultimi giochi aperti, l'immagine che cambia con la scelta, le frecce, il telefono; e i colori dei quattro tasti.
uso: prova_vetrina_pagina.py <pagina.html> <pagina-tv.html> [cartella foto]"""
import io,json,os,pathlib,sys,time
from PIL import Image
from playwright.sync_api import sync_playwright
P,T=(pathlib.Path(x).read_text('utf8') for x in sys.argv[1:3]); foto=pathlib.Path(sys.argv[3]) if len(sys.argv)>3 else None; esiti=[]; err=[]
def ok(n,v,x=''): esiti.append(bool(v)); print(('ok   ' if v else 'NO   ')+n,'' if v else repr(x)[:900],flush=True)
def png(c,w=96,h=54): o=io.BytesIO(); Image.new('RGB',(w,h),c).save(o,'PNG'); return o.getvalue()
COLORI={1:(200,30,30),2:(30,160,60),3:(40,70,210),4:(220,180,20),5:(150,40,190)}
def T1(i,nome,gb,ultima,sfondo=1,**k): return{'id':f'PPSA{i:05d}','nome':nome,'ver':'01.000.000','interni':gb*10**9,'esterni':0,'icona':1,'sfondo':sfondo,'hb':0,'uri':'','creata':'2026-01-01','esterno':False,'parziale':False,'modo':'p','ultima':ultima,'secondi':3600 if ultima else 0,**k}
TIT=[T1(1,'Rosso',90,'2026-12-20'),T1(2,'Verde',10,'2026-12-28'),T1(3,'Senza sfondo',5,'2026-12-27',0),T1(4,'Mai aperto',200,None),T1(5,'Immagine rotta',7,'2026-12-01')]
AVVIO={'spento':False,'attesa':False,'voci':[{'posto':'uno','nome':'Uno','corre':1,'manca':0},{'posto':'due','nome':'Due','corre':1,'manca':0}]}
def dati(**k): return{'modulo':'0.19','nato':1,'fw':'14.42','fwn':0x14420000,'libero':100*10**9,'totale':600*10**9,'conto':1,'letti':int(time.time()),'db':True,'misura':False,'ftp':True,'elf':True,'riquadro':True,'sm':True,'indirizzo':'192.168.7.20','programmi':[],'errori':[],'avvio':AVVIO,'titoli':TIT,**k}
class S: d=dati(); chiesti=[]; lento=False; fermi=[]
def apri(b,testo,lingua='it',**k):
    x=b.new_context(reduced_motion='reduce',locale='it-IT',**k); x.add_init_script(f"localStorage.lingua='{lingua}'"); g=x.new_page(); g.on('pageerror',lambda e:err.append(str(e)[:300]))
    def r(q):
        u=q.request.url.split('#')[0]; n=u.rsplit('/',1)[1]
        if u.endswith('/api/console'): return q.fulfill(body=json.dumps(S.d),content_type='application/json')
        if u.endswith(':9190/'): return q.fulfill(body=testo,content_type='text/html; charset=utf-8')
        if '/sfondo/' in u:
            S.chiesti.append(n)
            if S.lento: return S.fermi.append((q,n))
            return q.fulfill(status=404,body='') if n=='PPSA00005' else q.fulfill(body=png(COLORI[int(n[-1])]),content_type='image/png')
        if '/mini/' in u or '/icona/' in u: return q.fulfill(body=png(COLORI[int(n[-1])],64,64),content_type='image/png')
        q.fulfill(status=404,body='')
    g.route('**/*',r); g.set_default_timeout(6000); g.goto('http://127.0.0.1:9190/'); g.wait_for_function('()=>D!=VUOTA'); g.wait_for_timeout(500); return x,g
FILA="()=>[...$$('#stato .cop')].map(b=>b.ariaLabel)"; GRANDE="()=>{const i=$('#arte .quad img');return i?i.getAttribute('src'):''}"; QUI="()=>document.activeElement.dataset.i||document.activeElement.className"
def pixel(g):
    g.add_style_tag(content='.quad:after{display:none!important}.piena img{opacity:1!important}#stato .fila,.cima,.indice{opacity:0!important}')
    r=g.evaluate("()=>{const r=$('#arte .quad').getBoundingClientRect();return[r.x+12,r.y+12]}"); im=Image.open(io.BytesIO(g.screenshot())).convert('RGB'); s=im.width/g.evaluate('()=>innerWidth'); return im.getpixel((int(r[0]*s),int(r[1]*s)))
vicino=lambda a,b:all(abs(x-y)<12 for x,y in zip(a,b))
def scatta(g,n):
    if foto: g.screenshot(path=str(foto/f'vetrina-{n}.png'))
with sync_playwright() as p:
    b=p.chromium.launch(channel=os.environ.get('PLANCIA_BROWSER','msedge'),headless=True); tv=dict(viewport={'width':1540,'height':700})
    x,g=apri(b,T,**tv); premi=lambda k,n=1:[(g.keyboard.press(k),g.wait_for_timeout(60)) for _ in range(n)]; g.keyboard.press('Shift')
    z=g.evaluate(FILA); ok('in fila gli ultimi aperti, dal più recente; chi non è mai stato aperto non c\'è',z==['Verde','Senza sfondo','Rosso','Immagine rotta'],z); scatta(g,'1tv')
    z=(g.evaluate(GRANDE),pixel(g),g.evaluate("()=>SC.stato")); ok('si apre sul più recente, con la sua immagine vera e nitida',z[0]=='/sfondo/PPSA00002' and vicino(z[1],COLORI[2]) and z[2]=='g-PPSA00002',z)
    premi('ArrowRight',2); g.wait_for_timeout(500); z=(g.evaluate(GRANDE),pixel(g),g.evaluate("()=>$('#stato .det h2').textContent"),g.evaluate(QUI)); ok('la freccia di lato cambia gioco: immagine, dettagli e fuoco insieme',z[0]=='/sfondo/PPSA00001' and vicino(z[1],COLORI[1]) and z[2:]==('Rosso','g-PPSA00001'),z)
    premi('ArrowLeft'); g.wait_for_timeout(500); z=(g.evaluate(GRANDE),pixel(g)); ok('senza sfondo: la sua icona sul colore della copertina',z[0]=='/icona/PPSA00003' and vicino(z[1],COLORI[3]),z); scatta(g,'2icona')
    premi('ArrowRight',2); g.wait_for_timeout(500); z=(g.evaluate(GRANDE),pixel(g)); ok('sfondo illeggibile: niente buchi, si vede l\'icona',z[0]=='/icona/PPSA00005' and vicino(z[1],COLORI[5]),z)
    # i gruppi sotto sono colonne; tornando su si ritrova il gioco di prima
    premi('ArrowLeft',2); via=[g.evaluate(QUI)]
    for k in('ArrowDown','ArrowRight','ArrowDown','ArrowRight','ArrowLeft','ArrowUp','ArrowUp'): premi(k); via.append(g.evaluate(QUI))
    col=g.evaluate("()=>[...$$('#stato .tregr>div')].map(c=>[...c.querySelectorAll('.voce')].map(v=>v.dataset.i))"); ok('frecce: giù ai gruppi, di lato tra le colonne, su di nuovo al gioco di prima',len(col)==3 and via==['g-PPSA00003',col[0][0],col[1][0],col[1][1],col[2][1],col[1][1],col[1][0],'g-PPSA00003'],(via,col))
    z=g.evaluate("()=>{const e=[...$$('#stato .voce')].map(e=>e.getBoundingClientRect()),f=$('.piede').getBoundingClientRect();return[Math.max(...e.map(r=>r.bottom))<=f.top,H.scrollWidth<=innerWidth]}"); ok('sulla TV si vede tutto senza scorrere',z==[True,True],z)
    g.mouse.move(700,300); g.mouse.click(700,300); g.wait_for_timeout(300); z=g.evaluate("()=>[location.hash,SC.spazio,document.activeElement.dataset.i]"); ok('la croce porta a quel gioco in Spazio, e non rimuove niente',z==['#spazio','PPSA00003','PPSA00003'] and g.evaluate("()=>$('#velina').hidden"),z)
    # uno sfondo che tarda: mai l'immagine di un altro gioco sotto il suo nome
    x.close(); S.lento=True; x,g=apri(b,T,**tv)
    def arriva(): [q.fulfill(body=png(COLORI[int(n[-1])]),content_type='image/png') for q,n in S.fermi]; S.fermi.clear(); g.wait_for_timeout(250)
    z=g.evaluate(GRANDE); ok('appena aperta, se lo sfondo tarda c\'è l\'icona e non un riquadro vuoto',z=='/icona/PPSA00002',z); arriva(); z=g.evaluate(GRANDE); g.keyboard.press('ArrowRight'); g.keyboard.press('ArrowRight'); g.wait_for_timeout(650); k=g.evaluate(GRANDE); arriva(); f=g.evaluate(GRANDE); ok('se lo sfondo tarda si vede la sua icona, poi lo sfondo',z=='/sfondo/PPSA00002' and k=='/icona/PPSA00001' and f=='/sfondo/PPSA00001',(z,k,f)); S.lento=False
    # scorrendo in fretta non si chiedono alla console immagini che nessuno guarda
    x.close(); S.chiesti=[]; x,g=apri(b,T,**tv); premi=lambda k,n=1:[(g.keyboard.press(k),g.wait_for_timeout(60)) for _ in range(n)]; premi('ArrowRight',3); premi('ArrowLeft',3); g.wait_for_timeout(600); z=(list(S.chiesti),g.evaluate(GRANDE)); ok('scorrendo in fretta si carica solo quello su cui ci si ferma',z==(['PPSA00002'],'/sfondo/PPSA00002'),z); g.keyboard.press('ArrowRight'); g.wait_for_timeout(1000); z=sorted(set(S.chiesti)); ok('fermi su un gioco, si prepara lo sfondo di quelli accanto, e non di tutti',z==['PPSA00001','PPSA00002'],z); g.keyboard.press('ArrowLeft'); g.wait_for_timeout(600)
    premi('ArrowRight',2); g.wait_for_timeout(500); n=len(S.chiesti); g.evaluate("()=>{$('#arte .quad img').dataset.segno=1}"); S.d=dati(libero=90*10**9); g.evaluate("()=>{firma='';carica()}"); g.wait_for_timeout(500); z=(len(S.chiesti)==n,g.evaluate("()=>[$('#arte .quad img').dataset.segno,SC.stato,$('#pf').textContent]")); ok('quando i dati si aggiornano la scelta resta e l\'immagine non lampeggia',z[0] and z[1][:2]==['1','g-PPSA00001'] and '90' in z[1][2],z)
    S.d=dati(titoli=[t for t in TIT if t['id']!='PPSA00001']); g.evaluate("()=>{firma='';carica()}"); g.wait_for_timeout(600); z=(g.evaluate(FILA),g.evaluate(GRANDE)); ok('tolto quel gioco, la vetrina passa a un altro che c\'è',len(z[0])==3 and z[1] and '00001' not in z[1],z)
    S.d=dati(titoli=[]); g.evaluate("()=>{firma='';carica()}"); g.wait_for_timeout(400); z=g.evaluate("()=>[$('#arte').hidden,$$('#stato .cop').length,!!$('#stato .voce')]"); ok('senza giochi la vetrina non c\'è, e il resto sì',z==[True,0,True],z); x.close()
    S.d=dati(db=False,titoli=[{**t,'ultima':None,'secondi':0} for t in TIT]); x,g=apri(b,T,**tv); z=g.evaluate(FILA); ok('se la console non dice quando sono stati aperti, valgono i più pesanti',z[:2]==['Mai aperto','Rosso'] and len(z)==5,z)
    # i quattro tasti: colori diversi e quelli giusti, nei due temi
    TASTI="()=>Object.fromEntries(Object.entries(SEGNI).map(([k,s])=>{const d=document.createElement('div');d.innerHTML=s;const v=d.firstChild,c=v.getAttribute('stroke').slice(1);return[k,[0,2,4].map(i=>parseInt(c.slice(i,i+2),16)).concat(v.lastElementChild.tagName)]}))"
    z=g.evaluate(TASTI); f=lambda k:z[k][:3]; ok('croce blu, cerchio rosso, quadrato viola, triangolo verde',f('x')[2]==max(f('x')) and f('o')[0]==max(f('o')) and f('o')[1]<120 and f('q')[2]>200 and f('q')[0]>150 and f('q')[1]<150 and f('t')[1]==max(f('t')),z)
    for v in('stato','spazio','file','scarica'): g.evaluate("v=>vai(v,'','',true)",v); g.wait_for_timeout(200)
    z=g.evaluate("()=>[...$$('#ft svg')].map(s=>[s.classList.contains('tasto'),Math.round(s.getBoundingClientRect().width)])"); ok('in basso i tasti sono disegnati così, grandi abbastanza per la TV',z and all(a and w>=30 for a,w in z),z); x.close()
    # telefono: un tocco cambia gioco, «Dettagli» apre
    S.d=dati(); x,g=apri(b,P,viewport={'width':393,'height':780},device_scale_factor=2,is_mobile=True,has_touch=True); g.tap('[data-i=g-PPSA00001]'); g.wait_for_timeout(500); scatta(g,'3telefono'); z=g.evaluate("()=>[$('#arte .chi h2').textContent,$('#stato').classList.contains('aperto'),H.scrollWidth<=innerWidth,$('#arte .quad img').getAttribute('src')]"); ok('telefono: un tocco mostra il gioco senza lasciare la pagina',z==['Rosso',False,True,'/sfondo/PPSA00001'],z)
    g.tap('#dettG'); g.wait_for_timeout(200); z=g.evaluate("()=>[$('#stato .det').getClientRects().length>0,$('#stato .det h2').textContent,!$('#arte').getClientRects().length]"); g.tap('#stato .torna'); g.wait_for_timeout(150); ok('telefono: «Dettagli» li apre, e si torna indietro',z==[True,'Rosso',True] and g.evaluate("()=>$('#arte').getClientRects().length>0"),z); g.tap('[data-i=console]'); g.wait_for_timeout(200); ok('telefono: le altre voci si aprono come prima',g.evaluate("()=>$('#stato').classList.contains('aperto')&&$('#stato .det h2').textContent=='Console'")); x.close()
    x,g=apri(b,P,'en',viewport={'width':393,'height':780},is_mobile=True,has_touch=True); z=g.evaluate("()=>$('#stato').innerText"); ok('in inglese non resta italiano','Played on' in z and 'Details' in z and not any(w in z for w in('Giocato','Dettagli','Partiti','Cosa','Da fare')),z); x.close(); b.close()
ok('nessun errore',not err,err)
print(sum(esiti),'su',len(esiti)); sys.exit(not(len(esiti)>=23 and all(esiti)))
