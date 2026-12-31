"""Usa la pagina della TV come fa la PS5: 1540x700, L1/R1 = F5/F6, frecce, croce = clic dove sta il puntatore, cerchio = indietro.
uso: prova_tv.py <pagina-tv.html> <risposta di /api/console in un file json> [cartella per le foto]"""
import json,os,pathlib,re,sys,time
sys.path.insert(0,str(pathlib.Path(__file__).parent)); from file_finti import Finti
FILE=Finti(); PIGRA=[1.5]   # secondi di ritardo della console finta
from playwright.sync_api import sync_playwright
pag=pathlib.Path(sys.argv[1]).read_text('utf8'); dati=pathlib.Path(sys.argv[2]).read_text('utf8'); foto=pathlib.Path(sys.argv[3]) if len(sys.argv)>3 else None; esiti=[]; chiesti=[]; fasi=[]; finta={}
dj=json.loads(dati); dj['sm']=True; [t.setdefault('modo','c' if t.get('hb') else 'p') for t in dj['titoli']]; [t.update(icona=1) for t in dj['titoli']]; any(t['uri'] and re.fullmatch(r'\d+(\.\d+){2}',t['ver']) for t in dj['titoli']) or dj['titoli'][0].update(uri='https://x.it/a.json',ver='1.000.000'); dati=json.dumps(dj)
def ok(n,v,x=''): esiti.append(bool(v)); print(('ok   ' if v else 'NO   ')+n,'' if v else x,flush=True)
def rete(r):
    u=r.request.url
    if '/api/file/' in u: z,t=FILE(u.split('/api/file/')[1],r.request.post_data,''); r.fulfill(status=z,body=t,content_type='application/json')
    elif '/api/rimuovi/' in u or u.endswith('/api/rimozione'):
        chiesti.append((r.request.method,u.split('/api/')[1])); n=u.count('/')
        if u.endswith('rimozione'): fasi.append(1); r.fulfill(body=json.dumps({'id':finta['id'],'fase':2 if len(fasi)<2 else 5,'errore':'','liberati':123456789}),content_type='application/json')
        elif n==5: finta['id']=u.rsplit('/',1)[1]; r.fulfill(body=json.dumps({'id':finta['id'],'cartella':True,'salvataggi':0,'codice':'123456'}),content_type='application/json')
        else: r.fulfill(status=202,body='{}',content_type='application/json')
    elif u.endswith('/api/console'): time.sleep(PIGRA[0]); r.fulfill(body=dati,content_type='application/json')
    elif u.rstrip('/').endswith(':9190') or u.endswith(':9190/'): r.fulfill(body=pag,content_type='text/html; charset=utf-8')
    elif any(k in u for k in('/icona/','/mini/','/velo/')): r.fulfill(body=ROSSA,content_type='image/png')
    else: r.fulfill(status=404,body='')
# nella custodia rossa di prova: dove finisce il rosso e quanto è alto a sinistra e a destra
GEOMETRIA="""()=>$$('#spazio .det canvas.tela').map(c=>{const w=c.width,h=c.height,p=c.getContext('2d').getImageData(0,0,w,h).data,al=x=>{let n=0;for(let y=0;y<h;y++){const i=(y*w+x)*4;if(p[i]>150&&p[i+1]<70&&p[i+2]<100&&p[i+3]>200)n++}return n};let a=w,b=0;for(let x=0;x<w;x++)if(al(x)>h*.3){a=Math.min(a,x);b=Math.max(b,x)}return{w,h,a,b,dentro:a>w*.05&&b<w*.975&&b>w*.8,sin:al(a+3),des:al(b-3),stretta:al(b-3)<al(a+3)*.97}})"""
def icona():
    import struct,zlib; k=lambda t,d: struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)); return b'\x89PNG\r\n\x1a\n'+k(b'IHDR',struct.pack('>IIBBBBB',512,512,8,2,0,0,0))+k(b'IDAT',zlib.compress((b'\0'+bytes((200,30,60))*512)*512))+k(b'IEND',b'')
ROSSA=icona()
with sync_playwright() as p:
    b=p.chromium.launch(channel=os.environ.get('PLANCIA_BROWSER','msedge'),headless=True); x=b.new_context(viewport={'width':1540,'height':700},locale='it-IT',reduced_motion='reduce'); g=x.new_page(); err=[]; g.on('pageerror',lambda e:err.append(str(e))); g.route('**/*',rete)
    # console lenta a rispondere: quando i dati arrivano, la prima voce si accende lo stesso
    g.goto('http://127.0.0.1:9190/'); g.wait_for_function('()=>D!=VUOTA',timeout=20000); time.sleep(.9); k=g.evaluate("()=>[$('.scelto')?.matches('#stato .voce.sel'),document.activeElement.matches('.scelto'),$('#tx')?.textContent||'',primoV('stato')?.textContent||'']"); ok('se la console risponde tardi la prima voce si accende lo stesso, e in basso c\'è il suo comando',k[:2]==[True,True] and k[2]==k[3],k); PIGRA[0]=0
    g.goto('about:blank'); g.goto('http://127.0.0.1:9190/'); g.mouse.move(770,350)
    # la prima apertura può essere lenta: si aspetta che i dati siano arrivati, poi si guarda se la voce è scelta
    g.wait_for_function('()=>D!=VUOTA',timeout=20000); time.sleep(1.2); Q=lambda s,*a:g.evaluate(s,*a)
    # vis: la voce accesa si vede davvero, dentro lo schermo e dentro il riquadro che scorre
    S=lambda:Q("""()=>{const e=$('.scelto'),b=e&&e.getBoundingClientRect(),r=e&&(e.closest('.tregr>div,.fila,section:not(#stato) .voci,.det,.fpiano,.flato')||H).getBoundingClientRect();return{v:location.hash.slice(1),s:e&&(e.id||e.getAttribute('aria-label')||e.textContent).trim().slice(0,40),i:e?.dataset.i,vis:!!b&&b.top>=Math.max(0,r.top)-4&&b.bottom<=Math.min(innerHeight,r.bottom)+4,t:$('#ti')?.textContent||'',x:$('#tx')?.textContent||'',over:Math.max(H.scrollWidth-innerWidth,H.scrollHeight-innerHeight)}}""")
    def premi(k,a=.09): g.keyboard.press(k); time.sleep(a)
    def croce(): g.mouse.down(); g.mouse.up(); time.sleep(.2)
    def cerchio(a=.2): Q('()=>history.back()'); time.sleep(a)
    def scatta(n):
        if foto: g.screenshot(path=str(foto/f'tv-{n}.png'))
    s=S(); ok('si apre con una voce già scelta e i tasti scritti in basso',s['s'] and s['vis'] and s['t']=='Close' and g.is_visible('#ft') and g.is_visible('.lr >> nth=0'),s); scatta('1stato')
    r=Q("()=>{const n=$$('.indice>*').map(e=>e.getBoundingClientRect()),q=document.createRange();q.selectNodeContents($('.logo'));const l=q.getBoundingClientRect(),f=$('.stella').getBoundingClientRect(),a=$('#ft').getBoundingClientRect(),b=$('#pf').getBoundingClientRect();return[l.right<n[0].left,n.every((x,i)=>!i||n[i-1].right<=x.left+1),n[n.length-1].right<f.left,a.right<=b.left,b.right<=innerWidth]}"); ok('nome, schede, bandiere e barra in basso non si toccano',all(r),r)
    f=Q("()=>[...document.fonts].filter(f=>f.status=='loaded').map(f=>f.family+f.weight)"); ok('un carattere solo, in tre pesi fissi',sorted(f)==['Mona300','Mona400','Mona600'],f)
    for n,v in enumerate(('spazio','file','scarica','versioni','diagnosi')):
        premi('F6',.25); s=S(); ok(f'R1 apre {v}: niente esce dallo schermo, e il cerchio torna indietro',s['v']==v and s['over']<=0 and s['t']=='Back' and (v=='scarica' or s['s'] and s['vis']),s); scatta(f'{n+2}{v}')
        if v=='spazio':
            g.wait_for_function("()=>$$('#spazio .det canvas.tela').length&&$$('#spazio .det canvas.tela').every(c=>c.dataset.ok)",timeout=8000); r=Q(GEOMETRIA); ok('la copertina sta dentro la custodia, con la prospettiva giusta',r and all(x['dentro'] and x['stretta'] for x in r),r)
    premi('F6'); s=S(); ok('R1 fa il giro',s['v']=='stato' and s['t']=='Close',s)
    premi('F5'); s=S(); ok('L1 torna indietro di una schermata',s['v']=='diagnosi',s)
    def apri(v):
        for _ in range(6):
            if S()['v']==v: return
            premi('F6')
        raise SystemExit('NO   R1 non arriva a '+v)
    # diagnosi: la freccia passa i casi uno per uno e i dettagli seguono
    apri('stato'); apri('diagnosi'); n=Q("()=>CA.length"); o=[]
    for _ in range(n): o.append(Q("()=>[document.activeElement.dataset.i,$('#diagnosi .det .tutta b')?.textContent===document.activeElement.querySelector('b')?.textContent]")); premi('ArrowDown',.05)
    ok('Diagnosi: la freccia passa i casi uno per uno, e sotto c\'è quello scelto',n>1 and o==[[k,True] for k in Q("()=>CA.map(c=>c.k)")],o)
    r=Q("()=>[$$('#diagnosi .voce b').filter(b=>b.scrollWidth>b.clientWidth+1).map(b=>b.textContent),$$('#diagnosi .voce .giorni').map(e=>e.childElementCount)]"); ok('i titoli dei casi sono interi, e ognuno ha i suoi trenta giorni in fila',not r[0] and r[1]==[30]*n,r)
    # versioni: le novità tra la mia versione e l'ultima
    Q(r"""()=>{const t=D.titoli.find(t=>t.uri&&/^\d+(\.\d+){2}$/.test(t.ver));t.creata='2026-09-27';const v=t.ver.split('.').map(Number),f=n=>[v[0],v[1],v[2]+n].map((x,i)=>String(x).padStart(i?3:2,'0')).join('.');
      PUB={[t.id]:{ver:f(5),data:'2026-12-21',note:{da:f(0),tappe:[1,2,3,4,5].map(n=>({ver:f(n),data:'2026-11-2'+n,titolo:{it:'Prova',en:'Test'},it:['a'],en:['a'],url:'https://example.com/'}))}}};conf='fatto';hv='';confronta();SC.versioni=t.id;versioni()}""")
    apri('versioni'); L="()=>$$('#versioni .note>li').map(l=>[l.querySelector('small').textContent.match(/2\\d/)?.[0],l.querySelectorAll('div').length])"; r=Q(L); z=Q("()=>[$('#versioni .det').textContent.includes('built on'),$$('#versioni .note>li>*').filter(e=>e.scrollWidth>e.clientWidth+1).length]")
    ok('le versioni in mezzo ci sono tutte, dalla più nuova, con la data e senza tagli',r==[[str(d),0] for d in(25,24,23,22,21)] and z==[True,0],(r,z)); x1=S()['x']; croce(); r=Q(L); s=S(); ok('la croce fa quello che c\'è scritto in basso: apre le note, e resta sul gioco',x1=='Read all the notes' and [a[1] for a in r]==[1]*5 and s['i']==Q("()=>SC.versioni") and s['x']=='Close the notes',(x1,r,s)); scatta('8note'); croce(); ok('e le richiude',not any(a[1] for a in Q(L)))
    # rimuovere
    apri('spazio'); i=Q("()=>SC.spazio"); ok('in Spazio la croce dice Rimuovi',S()['x']=='Remove' and i in[t['id'] for t in dj['titoli']],S()); croce(); g.wait_for_timeout(300)
    z=Q("()=>[$('#domanda h2')?.textContent,document.activeElement.textContent,document.activeElement.className,$$('#domanda button').length,!!$('#dmc'),$('#domanda').getBoundingClientRect().bottom<=innerHeight]"); ok('Rimuovi chiede conferma e parte da Annulla',z[0] and z[0].startswith('Remove ') and z[1]=='Cancel' and 'scelto' in z[2] and z[3]==2 and not z[4] and z[5] and chiesti==[('POST','rimuovi/'+i)],(z,chiesti)); scatta('9domanda')
    croce(); s=S(); ok('una croce di troppo annulla e non rimuove',Q("()=>$('#velina').hidden") and len(chiesti)==1 and s['v']=='spazio' and s['i']==i,(chiesti,s))
    croce(); g.wait_for_timeout(300); premi('F6'); cerchio(); s=S(); ok('il cerchio chiude la domanda, R1 lì non cambia schermata',Q("()=>$('#velina').hidden") and s['v']=='spazio' and all(x[1].count('/')<2 for x in chiesti),(s,chiesti))
    croce(); g.wait_for_timeout(300); premi('ArrowRight'); a=Q("()=>document.activeElement.textContent"); croce(); g.wait_for_timeout(400); m=Q("()=>[$('#domanda h2').textContent,$$('#domanda button').length]"); premi('ArrowDown'); cerchio(); f=Q("()=>$('#velina').hidden"); g.wait_for_timeout(2400); z=Q("()=>[$('#domanda h2').textContent,$('#dmp').textContent,document.activeElement.textContent]")
    ok('Rimuovi con la freccia a destra: lavora, non si chiude a metà, poi dice lo spazio vero',a=='Remove' and m[0].startswith('Removing') and m[1]==0 and not f and z[0].endswith('was removed') and '0.1 GB' in z[1] and z[2]=='Close' and ('POST',f'rimuovi/{i}/123456') in chiesti,(a,m,f,z,chiesti)); croce(); ok('dopo si torna a Spazio',Q("()=>$('#velina').hidden&&!$('main').inert") and S()['v']=='spazio')
    # quadrato: più titoli insieme
    premi('F2'); premi('ArrowDown'); premi('F2'); z=Q("()=>[SCELTI.size,$$('#spazio .voce[aria-pressed=true]').length,$('#somma p').textContent]"); ok('quadrato sceglie più titoli, e il totale si vede',z[:2]==[2,2] and '2 selected' in z[2] and g.is_visible('#uno'),z); scatta('10scelti'); cerchio(); ok('il cerchio toglie la scelta, senza uscire',Q("()=>SCELTI.size")==0 and S()['v']=='spazio',S())
    # ogni schermata: in giù fino in fondo e di nuovo in cima, senza mai perdere di vista la voce accesa
    for v in('versioni','spazio','diagnosi'):
        apri(v); Q("()=>{const v=qualeV();SC[v]=VO[v][0].k;disegna(v);casaV();evidenzia()}"); k=Q("()=>VO[qualeV()].map(x=>x.k)"); visti=[S()['i']]; cieche=[]
        for _ in range(len(k)+3):
            if visti[-1]==k[-1]: break
            premi('ArrowDown',.03); s=S(); visti.append(s['i'])
            if not s['vis']: cieche.append(s)
        ok(f'{v}: la freccia giù passa tutte le {len(k)} voci, sempre in vista',visti==k and not cieche,(visti[-3:],k[-3:],cieche[:2])); m=0
        while S()['i'] and m<len(k)+6: premi('ArrowUp',.03); m+=1
        s=S(); ok(f'{v}: e la freccia su torna in cima, fino al menu',s['s'] and s['vis'] and not s['i'],s)
    # stato: le copertine in fila, poi un gruppo per colonna. Tante cose da fare e tanti programmi, così le colonne non ci stanno e devono scorrere
    apri('stato'); Q("()=>{const f=daFare;daFare=()=>{f();for(let i=0;i<9;i++)compiti.push({k:'x'+i,t:'Prova '+i,p:'',b:'Ok',fai(){}})};stato();SC.stato=VO.stato[0].k;disegna('stato');casaV();evidenzia()}"); fila,col=Q("()=>[[...$$('#stato .cop')].map(e=>e.dataset.i),[...$$('#stato .tregr>div')].map(c=>[...c.querySelectorAll('.voce')].map(e=>e.dataset.i))]"); visti=[]; cieche=[]
    def segna():
        s=S(); visti.append(s['i']); s['vis'] or cieche.append(s)
    segna()
    for _ in fila[1:]: premi('ArrowRight',.03); segna()
    premi('ArrowDown',.03)
    for i,c in enumerate(col):
        segna()
        for _ in c[1:]: premi('ArrowDown',.03); segna()
        for _ in c[1:]: premi('ArrowUp',.03)
        if i<len(col)-1: premi('ArrowRight',.03)
    k=Q("()=>VO.stato.map(x=>x.k)"); ok(f'stato: con le frecce si passano tutte le {len(k)} voci, sempre in vista',len(fila)>2 and len(col)==3 and len(col[0])>8 and visti==k and not cieche,(visti,k,cieche[:2])); premi('ArrowUp',.03); u=S()['i']; premi('ArrowUp',.03); s=S(); ok('stato: e la freccia su torna alle copertine, poi al menu',u==fila[-1] and s['s'] and s['vis'] and not s['i'],(u,s)); Q("()=>{stato()}")
    # quello che non sta nello schermo si raggiunge: freccia a destra, poi giù
    corti=[]; quanti=0; FONDO="()=>{const d=$(`#${qualeV()} .det`);return d.scrollTop+d.clientHeight>=d.scrollHeight-6}"
    for v in('stato','versioni','diagnosi'):
        apri(v)
        for k in Q("()=>VO[qualeV()].map(x=>x.k)"):
            if not Q("k=>{const v=qualeV(),d=$(`#${v} .det`);scegliV(v,k,1);casaV();evidenzia();veglia();return d.scrollHeight>d.clientHeight+8}",k): continue
            quanti+=1; premi('ArrowRight',.04)
            for _ in range(16):
                if Q(FONDO): break
                premi('ArrowDown',.04)
            if not Q(FONDO): corti.append((v,k))
            cerchio(.12)
            if S()['i']!=k: corti.append((v,k,'il cerchio non torna alla voce',S()['i']))
    ok(f'i dettagli più lunghi dello schermo ({quanti}) si leggono fino in fondo, e il cerchio torna alla voce',quanti and not corti,corti[:5])
    apri('versioni'); cerchio(); s=S(); ok('il cerchio torna a Stato, poi la legenda dice Close',s['v']=='stato' and s['t']=='Close',s); i=Q('()=>history.state'); ok('da Stato il cerchio chiude davvero (niente voci di troppo)',i is None,i)
    premi('F6'); Q("()=>$('#d3').focus()"); croce(); s=S(); p1=Q("()=>$('#d3').selectedIndex"); premi('ArrowDown'); p2=Q("()=>$('#d3').selectedIndex"); y=S()['x']; croce(); ok('un menu si cambia con croce e frecce',s['x']=='Confirm' and p2!=p1 and y=='Confirm' and S()['x']=='Change',(s,p1,p2,y,S()))
    c=lambda:Q("()=>getComputedStyle($('main')).cursor"); prima=c(); g.mouse.move(700,300); g.mouse.move(600,250); time.sleep(.2); ok('con le frecce il puntatore sparisce, con la levetta torna',prima=='none' and c()!='none' and not S()['s'],(prima,c()))
    premi('ArrowDown'); ok('tornando alle frecce si riaccende la scelta',S()['s'] and c()=='none',S())
    ok('nessun errore',not err,err)
    e1=Q("()=>[H.lang,$('#pf').textContent,$('[data-l=en]').ariaPressed]"); ok('parte in inglese anche col browser in italiano',e1[0]=='en' and 'GB free' in e1[1] and e1[2]=='true',e1)
    Q("()=>$('[data-l=it]').focus()"); croce(); e2=Q("()=>[H.lang,$('#pf').textContent,$('[data-l=it]').ariaPressed,localStorage.lingua]"); ok('la bandiera italiana cambia lingua e se la ricorda',e2[0]=='it' and 'GB liberi' in e2[1] and e2[2:]==['true','it'],e2); b.close()
print(sum(esiti),'su',len(esiti)); sys.exit(not(all(esiti) and len(esiti)>=40))
