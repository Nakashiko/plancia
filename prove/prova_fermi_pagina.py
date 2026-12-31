"""Spazio: giochi fermi, scelta di piu' titoli, rimozione uno alla volta; e il codice QR sulla TV, riletto dai pixel. uso: <pagina.html> <pagina-tv.html> [cartella foto]"""
import datetime,io,json,os,pathlib,sys,time
from PIL import Image
from playwright.sync_api import sync_playwright
p1,p2=(pathlib.Path(x).read_text('utf8') for x in sys.argv[1:3]); foto=pathlib.Path(sys.argv[3]) if len(sys.argv)>3 else None; esiti=[]; err=[]
def ok(n,v,x=''): esiti.append(bool(v)); print(('ok   ' if v else 'NO   ')+n,'' if v else x,flush=True)
OGGI=datetime.datetime(2026,12,29,12); fa=lambda n:(OGGI-datetime.timedelta(days=n)).strftime('%Y-%m-%d')
def T(i,nome,mb,ultima=None,secondi=None,modo='p',**k): return{'id':f'PPSA{i:05d}','nome':nome,'ver':'01.000.000','interni':None if mb is None else mb*10**6,'esterni':0,'icona':0,'sfondo':0,'hb':0,'uri':'','creata':'2026-01-01','esterno':False,'parziale':False,**({'modo':modo} if modo else {}),**({'ultima':ultima} if ultima else {}),**({'secondi':secondi} if secondi else {}),**k}
def dati(**k): return{'modulo':'0.14','fw':'14.42','libero':100*10**9,'totale':600*10**9,'letti':int(OGGI.timestamp()),'db':True,'misura':False,'ftp':True,'elf':True,'riquadro':True,'sm':True,'indirizzo':'192.168.7.20','programmi':[],'errori':[],'avvio':None,'titoli':[T(1,'Ieri',90_000,fa(1),36000),T(2,'Ventinove',50_000,fa(29),7200),T(3,'Trenta',40_040,fa(30),7200),T(4,'Cento',30_040,fa(100),3600),T(5,'Duecento',20_040,fa(200),600),T(6,'Mai aperto',10_040),T(7,'Di sistema',5_000,fa(300),modo=None)],**k}
class S: d=dati(); rim=[]; ora=None; male=None
def pagina(b,testo,**k):
    x=b.new_context(reduced_motion='reduce',**{'locale':'it-IT','timezone_id':'Europe/Rome',**k}); g=x.new_page(); g.on('pageerror',lambda e:err.append(str(e)[:300]))
    def r(q):
        u=q.request.url; j=lambda s,o:q.fulfill(status=s,body=json.dumps(o),content_type='application/json')
        if u.endswith('/api/console'): j(200,S.d)
        elif '/api/rimuovi/' in u:
            v=u.split('/api/rimuovi/')[1].split('/')
            if len(v)==1: S.rim.append(('chiede',v[0])); j(200,{'id':v[0],'salvataggi':0,'codice':'123456'})
            else: S.rim.append(('conferma',v[0])); S.ora=v[0]; j(202,{})
        elif u.endswith('/api/rimozione'):
            no=S.male==S.ora
            if not no: S.d={**S.d,'titoli':[t for t in S.d['titoli'] if t['id']!=S.ora]}
            j(200,{'id':S.ora,'fase':6 if no else 5,'errore':'game_active' if no else '','liberati':10**9})
        elif u.split('#')[0].endswith(':9190/'): q.fulfill(body=testo,content_type='text/html; charset=utf-8')
        else: q.fulfill(status=404,body='')
    g.route('**/*',r); g.set_default_timeout(6000); g.goto('http://127.0.0.1:9190/#spazio',timeout=30000); g.wait_for_function("()=>D!=VUOTA&&$$('#spazio .voce').length>0"); g.wait_for_timeout(250); return x,g
nomi=lambda g:g.evaluate("()=>$$('#spazio .voce b').map(h=>h.textContent)")
def tocca(g,i): g.click(f'#spazio .voce[data-i=PPSA{i:05}]')
somma=lambda g:g.evaluate("()=>$('#somma').hidden?'':$('#somma').textContent")
def scatta(g,n):
    if foto: g.screenshot(path=str(foto/f'fermi-{n}.png'))
# --- lettore QR scritto a parte: dai pixel ai byte, con il controllo Reed-Solomon
def leggi_qr(png):
    im=Image.open(io.BytesIO(png)).convert('L'); W,Hh=im.size; im=im.crop((W*6//100,Hh*6//100,W*94//100,Hh*94//100)); W,Hh=im.size; px=im.load(); nero=lambda x,y:px[min(W-1,int(x)),min(Hh-1,int(y))]<128
    X=[x for x in range(W) for y in range(0,Hh,2) if nero(x,y)]; Y=[y for y in range(Hh) for x in range(0,W,2) if nero(x,y)]; x0,x1,y0,y1=min(X),max(X)+1,min(Y),max(Y)+1
    n=0; y=y0+(y1-y0)/29*.5; l=x0
    while nero(l,y): l+=1
    lato=(l-x0)/7; N=round((x1-x0)/lato); u=(x1-x0)/N; v=(y1-y0)/N; M=[[nero(x0+(c+.5)*u,y0+(r+.5)*v) for c in range(N)] for r in range(N)]
    a=[M[8][c] for c in(0,1,2,3,4,5,7,8)]+[M[r][8] for r in(7,5,4,3,2,1,0)]; b=[M[N-1-i][8] for i in range(7)]+[M[8][N-8+i] for i in range(8)]; assert a==b,'le due copie del formato non coincidono'
    f=int(''.join('1' if x else '0' for x in a),2)^0b101010000010010; g=f
    for i in range(14,9,-1):
        if g>>i&1: g^=0b10100110111<<(i-10)
    assert g==0,'formato rovinato'; livello,masc=f>>13,f>>10&7; assert (N,livello)==(29,0),(N,livello)
    MA=[lambda i,j:(i+j)%2,lambda i,j:i%2,lambda i,j:j%3,lambda i,j:(i+j)%3,lambda i,j:(i//2+j//3)%2,lambda i,j:i*j%2+i*j%3,lambda i,j:(i*j%2+i*j%3)%2,lambda i,j:((i+j)%2+i*j%3)%2][masc]
    fisso=lambda r,c:(r<9 and c<9)or(r<9 and c>=N-8)or(r>=N-8 and c<9)or r==6 or c==6 or(20<=r<=24 and 20<=c<=24)
    bit=[]; c=N-1; su=True
    while c>0:
        if c==6: c-=1
        for r in(range(N-1,-1,-1) if su else range(N)):
            for k in(c,c-1):
                if not fisso(r,k): bit.append(M[r][k]^(MA(r,k)==0))
        su=not su; c-=2
    B=[int(''.join('1' if x else '0' for x in bit[i*8:i*8+8]),2) for i in range(70)]
    def per(a,b):
        r=0
        while b:
            if b&1: r^=a
            a<<=1
            if a&256: a^=0x11d
            b>>=1
        return r
    al=1
    for _ in range(26):
        s=0
        for x in B: s=per(s,al)^x
        assert s==0,'controllo Reed-Solomon sbagliato'; al=per(al,2)
    z=''.join(f'{x:08b}' for x in B[:44]); assert z[:4]=='0100'; n=int(z[4:12],2); return bytes(int(z[12+8*i:20+8*i],2) for i in range(n)).decode()
with sync_playwright() as p:
    b=p.chromium.launch(channel=os.environ.get('PLANCIA_BROWSER','msedge'),headless=True); x,g=pagina(b,p1,viewport={'width':1280,'height':900}); g.click('[data-l=it]')
    A={}
    for v in('','30','60','90','180','mai'): g.select_option('#fermi',v); A[v]=nomi(g)
    ok('i gruppi: 29 giorni resta fuori, 30 entra, mai avviato sta da solo',len(A[''])==7 and A['30']==['Trenta','Cento','Duecento','Di sistema'] and A['60']==A['90']==['Cento','Duecento','Di sistema'] and A['180']==['Duecento','Di sistema'] and A['mai']==['Mai aperto'],A)
    t=g.evaluate("()=>$('#quanti').textContent"); ok('mai avviato: dice di controllare prima','nessuna partita' in t and 'Un titolo' in t,t)
    prima=S.d; S.d=dati(); S.d['titoli'][1]['ultima']=fa(31); g.evaluate("()=>{firma='';return carica()}"); g.select_option('#fermi','30'); ok('se cambia la data dell\'ultima partita il gioco entra nel gruppo','Ventinove' in nomi(g),nomi(g)); S.d=prima; g.evaluate("()=>{firma='';return carica()}")
    v=g.evaluate("()=>new Set($$('#spazio .voce small').map(e=>Math.round(e.getBoundingClientRect().right))).size"); ok('i pesi sono in colonna, anche senza pulsanti',v==1,v)
    ok('niente scelto: nessun totale, nessun pulsante',somma(g)=='' and not g.is_visible('#uno'))
    g.select_option('#fermi','90'); g.click('#tutti'); s=somma(g); ok('scegli tutti: solo quelli che si possono togliere, somma esatta (30,04+20,04=50,1)','Ne hai scelti 2' in s and '50,1 GB' in s and '150,1 GB liberi' in s,s); scatta(g,'pc')
    g.select_option('#fermi',''); tocca(g,3); s=somma(g); ok('la scelta resta cambiando elenco, e si aggiunge','Ne hai scelti 3' in s and '90,1 GB' in s and '190,1 GB' in s,s)
    ok('la riga dice che è scelta',g.evaluate("()=>[3,1].map(n=>$(`#spazio .voce[data-i=PPSA0000${n}]`).ariaPressed)")==['true',None])
    g.evaluate("()=>{firma='';return carica()}"); ok('una nuova lettura della console non la perde','90,1 GB' in somma(g),somma(g))
    tocca(g,3); ok('si toglie allo stesso modo','Ne hai scelti 2' in somma(g),somma(g))
    # rimozione in fila
    S.rim=[]; g.click('#uno'); g.wait_for_selector('[data-d="1"]'); d=g.evaluate("()=>$('#domanda').textContent"); ok('chiede per il primo, col suo nome e «1 di 2»','Rimuovere Cento?' in d and '1 di 2' in d and S.rim==[('chiede','PPSA00004')],(d,S.rim)); scatta(g,'domanda')
    g.click('[data-d="1"]'); g.wait_for_selector('[data-d="2"]',timeout=8000); ok('tolto il primo, non tocca il secondo da solo',S.rim==[('chiede','PPSA00004'),('conferma','PPSA00004')],S.rim); scatta(g,'avanti')
    g.click('[data-d="2"]'); g.wait_for_selector('[data-d="1"]'); d=g.evaluate("()=>$('#domanda').textContent"); ok('per il secondo chiede di nuovo','Rimuovere Duecento?' in d and '2 di 2' in d and S.rim[-1]==('chiede','PPSA00005'),(d,S.rim))
    g.click('[data-d="0"]'); g.wait_for_timeout(1500); ok('Annulla: il secondo resta, e resta scelto',S.rim[-1]==('chiede','PPSA00005') and not g.is_visible('#domanda') and 'Duecento' in nomi(g) and 'Cento' not in nomi(g) and 'Ne hai scelto uno' in somma(g),(S.rim,nomi(g),somma(g)))
    tocca(g,3); S.male='PPSA00003'; S.rim=[]; g.click('#uno'); g.click('[data-d="1"]'); g.wait_for_selector('[data-d="2"]',timeout=8000); d=g.evaluate("()=>$('#domanda').textContent"); ok('se uno non si riesce a togliere lo dice e si può andare avanti','non è stato rimosso' in d,d); g.click('[data-d="0"]'); g.wait_for_timeout(300); ok('chiudere ferma la fila',S.rim==[('chiede','PPSA00003'),('conferma','PPSA00003')],S.rim); S.male=None
    S.rim=[]; g.click('#nessuno'); tocca(g,1); g.click('#spazio .det [data-fai=via]'); g.wait_for_selector('[data-d="1"]'); d=g.evaluate("()=>$('#domanda').textContent"); ok('il «Rimuovi» di sempre resta uguale, senza fila','1 di' not in d and 'Rimuovere Ieri?' in d,d); g.click('[data-d="0"]')
    g.click('#piu'); tocca(g,1); a=somma(g); g.click('#nessuno'); ok('Togli la scelta: tutto pulito','uno' in a and somma(g)=='' and g.evaluate("()=>$$('#spazio [aria-pressed=true]').length")==0,a)
    S.d=dati(sm=False); g.evaluate("()=>carica()"); ok('senza ShadowMount niente da scegliere',not g.is_visible('#piu') and g.evaluate("()=>!$('#spazio .det [data-fai=via]')&&/ShadowMount/.test($('#spazio .det').textContent)") and len(nomi(g))==7)
    S.d=dati(db=False); [t.pop('ultima',0) for t in S.d['titoli']]; g.evaluate("()=>carica()"); g.select_option('#fermi','mai'); v=g.evaluate("()=>$('#spazio .voci').textContent"); ok('partite non leggibili: non li chiama «mai avviati»','Non sono riuscito a leggere' in v,v)
    S.d=dati(); S.d['titoli'][3]['interni']=None; g.evaluate("()=>carica()"); g.select_option('#fermi','90'); g.click('#tutti'); ok('un peso non ancora misurato: «almeno»','almeno 20 GB' in somma(g),somma(g)); g.click('#nessuno')
    S.d=dati(); g.evaluate("()=>carica()"); g.click('[data-l=en]'); g.select_option('#fermi','90'); g.click('#tutti'); s=somma(g); v=g.evaluate("()=>$('#ff').innerText+$('#somma').innerText+$('#quanti').innerText"); ok('in inglese non resta niente in italiano','2 selected' in s and '50.1 GB' in s and not any(w in v+s for w in('fermo','Scegli','Togli','liberano','Mostrami')),(s,v)); ok('sul computer il QR non c\'è',not g.evaluate("()=>{vai('stato');return VO.stato.some(x=>x.k=='telefono')||!!$('#qr')}")); x.close()
    S.d=dati(); x,g=pagina(b,p1,viewport={'width':393,'height':852},device_scale_factor=2,has_touch=True,is_mobile=True); g.select_option('#fermi','30'); g.click('#tutti'); g.wait_for_timeout(200); v=g.evaluate("()=>{const q=$('#somma').getBoundingClientRect(),n=$('.indice').getBoundingClientRect(),f=[...$$('#spazio .voce'),...$$('#somma .bt')].map(e=>e.getBoundingClientRect());return[H.scrollWidth-innerWidth,Math.max(...f.map(r=>r.right))<=innerWidth,Math.min(...f.map(r=>r.height))>=44,q.bottom<=n.top||n.bottom<=q.top]}"); ok('telefono: tutto nello schermo, pulsanti grandi, il totale non finisce sotto il menu',v==[0,True,True,True],v); v=g.evaluate("()=>{const e=$('#fermi'),c=document.createElement('canvas').getContext('2d'),s=getComputedStyle(e);c.font=`${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;return $$('#fermi option').map(o=>[o.text,Math.round(c.measureText(o.text).width*1.08),e.clientWidth]).filter(x=>x[1]>innerWidth-44)}"); ok('telefono: le frasi del filtro ci stanno intere',not v,v); scatta(g,'telefono'); x.close()
    S.d=dati(); x,g=pagina(b,p2,viewport={'width':1540,'height':700},locale='en-US'); q=lambda:g.evaluate("()=>{const e=document.activeElement;return[e.id||e.dataset.i||e.className,scrollY]}"); visti=[]
    for _ in range(60):
        g.keyboard.press('ArrowDown'); g.wait_for_timeout(40); visti.append(q()[0])
        if visti[-1]==g.evaluate("()=>VO.spazio.at(-1).k"): break
    ok('TV: la freccia giù passa dal filtro e dall\'elenco e arriva in fondo',visti==g.evaluate("()=>VO.spazio.map(x=>x.k)")[-len(visti):] and len(visti)>=6 and (g.evaluate("()=>{SC.spazio=VO.spazio[0].k;disegna('spazio');casaV()}"),g.keyboard.press('ArrowUp'),q()[0])[2]=='fermi',visti)
    g.evaluate("()=>$('#spazio .voce[data-i=PPSA00004]').focus()"); g.keyboard.press('F2'); g.wait_for_timeout(200); ok('TV: il quadrato sceglie',"One selected" in somma(g),(somma(g),q())); scatta(g,'tv')
    fuori=[]
    for _ in range(25):
        g.keyboard.press('ArrowDown'); g.wait_for_timeout(40); fuori.append(q()[0])
        if fuori[-1] in('uno','nessuno'): break
    ok('TV: con la freccia si arriva a «Remove it»',fuori[-1] in('uno','nessuno'),fuori)
    g.evaluate("()=>vai('stato','telefono')"); g.wait_for_timeout(300); scatta(g,'qr'); png=g.locator('#qr').screenshot(); 
    try: u=leggi_qr(png)
    except AssertionError as e: u='illeggibile: '+str(e)
    ok('TV: il QR riletto dai pixel dà l\'indirizzo della console',u=='http://192.168.7.20:9190/',u); letti=[]
    for ip in('10.0.0.1','255.255.255.255','172.16.254.3'):
        S.d=dati(indirizzo=ip); g.evaluate("()=>carica()"); g.wait_for_timeout(100)
        try: letti.append(leggi_qr(g.locator('#qr').screenshot())==f'http://{ip}:9190/')
        except AssertionError as e: letti.append(str(e))
    ok('TV: e anche con altri indirizzi',letti==[True]*3,letti); S.d=dati(indirizzo=''); g.evaluate("()=>carica()"); ok('TV: senza indirizzo niente QR',g.evaluate("()=>!VO.stato.some(x=>x.k=='telefono')&&!$('#qr')")); x.close()
    # lo spazio riservato: conta nel peso, ha la sua riga e non viene promesso come liberato
    S.d=dati(); S.d['titoli'].append(T(77,'Con riserva',19_000,fa(1),60,'c',hb=1,ris=18_800*10**6)); x,g=pagina(b,p1,viewport={'width':1366,'height':800}); g.click('[data-l=it]'); g.evaluate("()=>vai('spazio')"); g.evaluate("()=>scegliV('spazio','PPSA00077')"); g.wait_for_timeout(200); scatta(g,'riserva')
    v=g.evaluate("()=>{const d=$('#spazio .det');return[d.querySelector('dl').innerText.replace(/\\s+/g,' '),/tiene da parte/.test(d.innerText),/stesso pacchetto/.test(d.innerText)]}"); ok('riservati: la riga c\'è, le parti tornano ed è spiegata',v[0].startswith('Occupa 19 GB App 0,2 GB Riservati 18,8 GB') and v[1:]==[True,False],v)
    g.click('#spazio .det .male'); g.wait_for_selector('#dmc,[data-d="1"]'); v=g.evaluate("()=>$('#dmp').innerText"); scatta(g,'riserva-domanda'); ok('riservati: la domanda promette solo i file dell\'app','file: 0,2 GB' in v and '18,8 GB riservati' in v and 'possono restare' in v,v); g.click('[data-d="0"]')
    g.click('#piu'); g.evaluate("()=>prendiV('PPSA00077')"); v=g.evaluate("()=>$('#somma p').textContent"); ok('riservati: il conto dice «almeno»','almeno 0,2 GB' in v and 'ad almeno 100,2 GB' in v,v); x.close()
    # la stella su GitHub: in ogni schermata, si apre solo se la si tocca; sulla TV un codice, altrove la pagina
    R='https://github.com/Nakashiko/plancia'; PP='https://paypal.me/nakashiko'; S.d=dati(); x,g=pagina(b,p2,viewport={'width':1540,'height':700}); g.evaluate("()=>vai('stato','','',true)"); g.wait_for_timeout(200); chiusa=g.evaluate("()=>$('#velina').hidden"); viste=[]
    for v in('stato','spazio','file','scarica','versioni','diagnosi'):
        g.evaluate("v=>vai(v,'','',true)",v); g.wait_for_timeout(250)
        for _ in range(9):
            if g.evaluate("()=>document.activeElement.matches('.stella.scelto')"): break
            g.keyboard.press('ArrowUp'); g.wait_for_timeout(40)
        else: viste.append((v,g.evaluate("()=>document.activeElement.outerHTML.slice(0,80)")))
    ok('TV: con la freccia su si arriva alla stella da ogni schermata',chiusa and not viste,viste); g.evaluate("()=>vai('stato','','',true)"); g.wait_for_timeout(200)
    for _ in range(3): g.keyboard.press('ArrowUp'); g.wait_for_timeout(40)
    scatta(g,'stella-tv'); g.mouse.move(700,300); g.mouse.click(700,300); g.wait_for_timeout(300); scatta(g,'stella-tv-qr')
    try: u=leggi_qr(g.locator('#domanda .qr').screenshot(timeout=2000))
    except Exception as e: u='illeggibile: '+str(e)[:80]
    v=g.evaluate("()=>{const c=$('#domanda'),r=c.getBoundingClientRect();return[r.top>=0&&r.bottom<=innerHeight,c.scrollHeight<=c.clientHeight+1,document.activeElement.textContent]}"); ok('TV: la croce apre il QR, che riletto dai pixel porta alla repo e sta nello schermo',u==R and v==[True,True,'Close'],(u,v))
    g.evaluate("()=>history.back()"); g.wait_for_timeout(300); v=g.evaluate("()=>[$('#velina').hidden,document.activeElement.matches('.stella'),location.hash]"); ok('TV: il cerchio chiude e torna sulla stella',v==[True,True,'#stato'],v)
    g.keyboard.press('ArrowRight'); g.wait_for_timeout(80); scatta(g,'dona-tv'); q=g.evaluate("()=>document.activeElement.matches('.dona.scelto')"); g.mouse.click(700,300); g.wait_for_timeout(300); scatta(g,'dona-tv-qr')
    try: u=leggi_qr(g.locator('#domanda .qr').screenshot(timeout=2000))
    except Exception as e: u='illeggibile: '+str(e)[:80]
    v=g.evaluate("()=>{const c=$('#domanda'),r=c.getBoundingClientRect();return[r.top>=0&&r.bottom<=innerHeight,c.scrollHeight<=c.clientHeight+1]}"); ok("TV: accanto c'è Dona, e il suo QR porta a PayPal",q and u==PP and v==[True,True],(q,u,v)); g.evaluate("()=>history.back()"); g.wait_for_timeout(300); v=g.evaluate("()=>[$('#velina').hidden,document.activeElement.matches('.dona')]"); ok('TV: il cerchio chiude e torna su Dona',v==[True,True],v); x.close()
    for nome,k in(('telefono-piccolo',dict(viewport={'width':360,'height':700},device_scale_factor=2,has_touch=True,is_mobile=True)),('telefono',dict(viewport={'width':375,'height':780},device_scale_factor=2,has_touch=True,is_mobile=True)),('tavoletta',dict(viewport={'width':830,'height':700})),('schermo-stretto',dict(viewport={'width':1101,'height':700})),('computer',dict(viewport={'width':1366,'height':800}))):
        x,g=pagina(b,p1,**k); g.evaluate("()=>{window.aperti=[];window.open=(...a)=>{aperti.push(a)};vai('stato')}"); esito=[]
        for l in('it','en'):
            if nome.startswith('telefono') and not g.is_visible('.stella'): g.click('#ingr')
            g.click(f'[data-l={l}]'); g.wait_for_timeout(120); scatta(g,f'stella-{nome}-{l}'); esito.append(g.evaluate("()=>{const e=[...$$($('.aperte')?'.aperte button':'.logo,.fine button')].filter(e=>e.getClientRects().length).map(e=>e.getBoundingClientRect()),n=[...$$('.indice button')].map(e=>e.getBoundingClientRect()),s=$('.stella').getBoundingClientRect();return[e.every((r,i)=>r.right<=innerWidth&&(!i||e[i-1].right<=r.left+1||e[i-1].bottom<=r.top+1)),n.every(r=>r.bottom<=s.top||r.top>=s.bottom||r.right<=s.left),H.scrollWidth<=innerWidth,$('.stella').innerText.trim()]}"))
        g.click('.stella'); v=g.evaluate("()=>[aperti,$('#velina').hidden]"); att=['Stella','Star'] if nome=='tavoletta' else ['Stella su GitHub','Star on GitHub']
        ok(nome+': la stella ci sta, è tradotta e apre la pagina una volta sola',[e[:3] for e in esito]==[[True]*3]*2 and [e[3] for e in esito]==att and v==[[[R,'_blank','noopener']],True],(esito,v))
        g.click('.dona'); v=g.evaluate("()=>[aperti[1],$('.dona').innerText.trim()||$('.dona').ariaLabel,$('#velina').hidden,$('.dona').getBoundingClientRect().height>=40]"); ok(nome+': Dona apre PayPal, solo se la si tocca',v==[[PP,'_blank','noopener'],'Donate',True,True],v); x.close()
    b.close()
ok('nessun errore',not err,err)
print(sum(esiti),'su',len(esiti)); sys.exit(not(len(esiti)>=39 and all(esiti)))
