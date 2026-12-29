"""Usa la pagina della TV come fa la PS5: 1540x700, L1/R1 = F5/F6, frecce, croce = clic dove sta il puntatore, cerchio = indietro.
uso: prova_tv.py <pagina-tv.html> <risposta di /api/console in un file json> [cartella per le foto]"""
import json,os,pathlib,re,sys,time
sys.path.insert(0,str(pathlib.Path(__file__).parent)); from file_finti import Finti
FILE=Finti()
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
    elif u.endswith('/api/console'): r.fulfill(body=dati,content_type='application/json')
    elif u.rstrip('/').endswith(':9190') or u.endswith(':9190/'): r.fulfill(body=pag,content_type='text/html; charset=utf-8')
    elif any(k in u for k in('/icona/','/mini/','/velo/')): r.fulfill(body=ROSSA,content_type='image/png')
    else: r.fulfill(status=404,body='')
# nella custodia rossa di prova: dove finisce il rosso e quanto è alto a sinistra e a destra
GEOMETRIA="""()=>$$('.pezzo canvas.tela').map(c=>{const w=c.width,h=c.height,p=c.getContext('2d').getImageData(0,0,w,h).data,al=x=>{let n=0;for(let y=0;y<h;y++){const i=(y*w+x)*4;if(p[i]>150&&p[i+1]<70&&p[i+2]<100&&p[i+3]>200)n++}return n};let a=w,b=0;for(let x=0;x<w;x++)if(al(x)>h*.3){a=Math.min(a,x);b=Math.max(b,x)}return{w,h,a,b,dentro:a>w*.05&&b<w*.975&&b>w*.8,sin:al(a+3),des:al(b-3),stretta:al(b-3)<al(a+3)*.97}})"""
def icona():
    import struct,zlib; k=lambda t,d: struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)); return b'\x89PNG\r\n\x1a\n'+k(b'IHDR',struct.pack('>IIBBBBB',512,512,8,2,0,0,0))+k(b'IDAT',zlib.compress((b'\0'+bytes((200,30,60))*512)*512))+k(b'IEND',b'')
ROSSA=icona()
with sync_playwright() as p:
    b=p.chromium.launch(channel=os.environ.get('PLANCIA_BROWSER','msedge'),headless=True); x=b.new_context(viewport={'width':1540,'height':700},locale='it-IT',reduced_motion='reduce'); g=x.new_page(); err=[]; g.on('pageerror',lambda e:err.append(str(e))); g.route('**/*',rete)
    g.goto('about:blank'); g.goto('http://127.0.0.1:9190/'); g.mouse.move(770,350); time.sleep(1.2)
    S=lambda:g.evaluate("""()=>{const e=$('.scelto'),b=e&&e.getBoundingClientRect();return{v:location.hash.slice(1),y:Math.round(scrollY),s:e&&(e.id||e.getAttribute('aria-label')||e.textContent).trim().slice(0,40),k:e&&e.className,vis:!!b&&b.top>=0&&b.bottom<=innerHeight+4,t:$('#ti').textContent,x:$('#tx').textContent,fine:scrollY+innerHeight>=H.scrollHeight-3,over:H.scrollWidth-innerWidth}}""")
    def premi(k,a=.12): g.keyboard.press(k); time.sleep(a)
    def croce(): g.mouse.down(); g.mouse.up(); time.sleep(.2)
    def cerchio(): g.evaluate('history.back()'); time.sleep(.2)
    def scatta(n):
        if foto: g.screenshot(path=str(foto/f'tv-{n}.png'))
    s=S(); ok('si apre con una voce già scelta e la legenda visibile',s['s'] and s['vis'] and s['t']=='Close' and g.is_visible('.tasti') and g.is_visible('.lr'),s); scatta('1stato')
    r=g.evaluate("()=>{const q=x=>$(x).getBoundingClientRect(),n=q('.indice'),t=q('.tasti'),l=q('.lingue'),b=q('.blob'),c=q('[data-v][aria-current]');return[n.right<t.left,t.right<l.left,Math.abs(b.left-c.left)<1.5,Math.abs(b.width-c.width)<1.5]}"); ok('menu, legenda e lingua non si toccano, capsula centrata',all(r),r)
    f=g.evaluate("()=>[...document.fonts].filter(f=>f.status=='loaded').map(f=>f.family+f.weight)"); ok('caratteri fissi caricati',{'Hubot120700','Mona400'}<=set(f),f)
    premi('F6'); s=S(); ok('R1 apre Spazio dall\'inizio, con una voce scelta che si vede',s['v']=='spazio' and s['y']==0 and s['vis'] and s['t']=='Back',s); scatta('2spazio')
    g.wait_for_function("()=>$$('canvas.tela').length&&$$('.pezzo canvas.tela').every(c=>c.dataset.ok)",timeout=8000)
    r=g.evaluate(GEOMETRIA); ok('le copertine stanno dentro la custodia, con la prospettiva giusta',r and all(x['dentro'] and x['stretta'] for x in r),r); scatta('2custodie')
    r=g.evaluate("()=>$$('main *, .cima *, .indice, .tasti').filter(e=>getComputedStyle(e).filter!='none'||(e.matches('.scena')&&getComputedStyle(e).position=='sticky')).map(e=>e.className)"); ok('niente sfocature né scene ferme sulla TV',not r,r[:5])
    premi('F6'); s=S(); ok('R1 apre File dall\'inizio',s['v']=='file' and s['y']==0,s)
    premi('F6'); s=S(); ok('R1 apre Scarica dall\'inizio',s['v']=='scarica' and s['y']==0 and s['t']=='Back',s)
    premi('F6'); s=S(); ok('R1 apre Versioni dall\'inizio',s['v']=='versioni' and s['y']==0,s); scatta('3versioni')
    premi('F6'); s=S(); ok('R1 apre Diagnosi dall\'inizio, col titolo in vista',s['v']=='diagnosi' and s['y']==0 and s['vis'] and g.evaluate("()=>{const q=$('#dt').getBoundingClientRect();return q.top>80&&q.bottom<innerHeight}"),s); scatta('3diagnosi')
    premi('F6'); s=S(); ok('R1 fa il giro',s['v']=='stato' and s['t']=='Close',s)
    premi('F5'); s=S(); ok('L1 torna indietro di una schermata',s['v']=='diagnosi',s)
    def apri(v):
        for _ in range(6):
            if S()['v']==v: return
            premi('F6')
        raise SystemExit('NO   R1 non arriva a '+v)
    apri('diagnosi'); o=[]
    for _ in range(9): o.append(g.evaluate("()=>$$('.fasc').indexOf(document.activeElement)")); premi('ArrowRight',.05)
    q=g.evaluate("()=>$$('.fasc').length"); ok('la freccia passa i fascicoli uno per uno',o[:q]==list(range(q)),o)
    r=g.evaluate("()=>{const f=$$('.fasc').map(e=>e.getBoundingClientRect()),t=$$('.fasc b').filter(b=>b.getBoundingClientRect().bottom>b.nextElementSibling.getBoundingClientRect().top+3||b.scrollWidth>b.clientWidth+1).map(b=>b.textContent);return[Math.max(...f.map(b=>b.top))-Math.min(...f.map(b=>b.top))<60,Math.max(...f.map(b=>b.bottom))<innerHeight+6,t]}"); ok('i fascicoli sono in fila, tutti nello schermo e coi titoli interi',r[0] and r[1] and not r[2],r)
    apri('stato'); apri('diagnosi'); k=g.evaluate("()=>[$$('.fasc').length,CA.length]"); premi('ArrowRight'); t=g.evaluate("()=>document.activeElement.querySelector('b').textContent"); croce(); s=S(); z=g.evaluate("()=>[$('#caso h2').textContent,$('#caso').getBoundingClientRect().top]")
    ok('un fascicolo si apre con la croce e mostra il suo caso',k[0]==k[1]>1 and z==[t,z[1]] and 0<z[1]<350 and s['t']=='Back',(k,t,z,s)); scatta('6caso'); cerchio(); s=S(); ok('il cerchio torna ai fascicoli',s['v']=='diagnosi' and s['y']<350 and s['vis'] and s['k'] and 'fasc' in s['k'],s)
    g.evaluate(r"""()=>{const t=D.titoli.find(t=>t.uri&&/^\d+(\.\d+){2}$/.test(t.ver));if(!t)return;t.creata='2026-09-27';const v=t.ver.split('.').map(Number),f=n=>[v[0],v[1],v[2]+n].map((x,i)=>String(x).padStart(i?3:2,'0')).join('.');
      PUB={[t.id]:{ver:f(5),data:'2026-12-21',note:{da:f(0),tappe:[1,2,3,4,5].map(n=>({ver:f(n),data:'2026-11-2'+n,titolo:{it:'Prova',en:'Test'},it:['a'],en:['a'],url:'https://example.com/'}))}}};conf='fatto';hv='';confronta();versioni()}""")
    apri('versioni'); g.evaluate("()=>scrollTo(0,0)"); time.sleep(.4)
    r=g.evaluate("()=>{const e=[...$$('#pista .cart')],b=e.map(x=>x.getBoundingClientRect());return[e.length,e.filter((x,i)=>b[i+1]&&b[i].right>b[i+1].left+2).map(x=>x.textContent),e.filter(x=>x.scrollWidth>x.clientWidth+1).map(x=>x.textContent),e[0]?.textContent]}")
    ok('le date della striscia ci sono e non si coprono',r[0]>=4 and not r[1] and not r[2] and 'built on' in r[3],r); print('etichette',r); scatta('7date')
    apri('spazio'); g.evaluate("()=>scrollTo(0,0)"); i=g.evaluate("()=>{const b=$('#presa button');b.focus({preventScroll:true});return G[sel][0]}"); g.keyboard.press('ArrowLeft'); g.evaluate("()=>{$('#presa button').focus({preventScroll:true});scegli()}"); croce(); g.wait_for_timeout(300)
    z=g.evaluate("()=>[$('#domanda h2')?.textContent,document.activeElement.textContent,document.activeElement.className,$$('#domanda button').length,!!$('#dmc'),$('#domanda').getBoundingClientRect().bottom<=innerHeight]"); ok('Rimuovi chiede conferma e parte da Annulla',z[0].startswith('Remove ') and z[1]=='Cancel' and 'scelto' in z[2] and z[3]==2 and not z[4] and z[5] and chiesti==[('POST','rimuovi/'+i)],(z,chiesti)); scatta('8domanda')
    croce(); s=S(); ok('una croce di troppo annulla e non rimuove',g.evaluate("()=>$('#velina').hidden") and len(chiesti)==1 and s['v']=='spazio',(chiesti,s))
    g.evaluate("()=>{$('#presa button').focus({preventScroll:true});scegli()}"); croce(); g.wait_for_timeout(300); premi('F6'); cerchio(); s=S(); ok('il cerchio chiude la domanda, R1 lì non cambia schermata',g.evaluate("()=>$('#velina').hidden") and s['v']=='spazio' and all(x[1].count('/')<2 for x in chiesti),(s,chiesti))
    g.evaluate("()=>{$('#presa button').focus({preventScroll:true});scegli()}"); croce(); g.wait_for_timeout(300); premi('ArrowRight'); a=g.evaluate("()=>document.activeElement.textContent"); croce(); g.wait_for_timeout(400); m=g.evaluate("()=>[$('#domanda h2').textContent,$$('#domanda button').length]"); premi('ArrowDown'); cerchio(); f=g.evaluate("()=>$('#velina').hidden"); g.wait_for_timeout(2400); z=g.evaluate("()=>[$('#domanda h2').textContent,$('#dmp').textContent,document.activeElement.textContent]")
    ok('Rimuovi con la freccia a destra: lavora, non si chiude a metà, poi dice lo spazio vero',a=='Remove' and m[0].startswith('Removing') and m[1]==0 and not f and z[0].endswith('was removed') and '0.1 GB' in z[1] and z[2]=='Close' and ('POST',f'rimuovi/{i}/123456') in chiesti,(a,m,f,z,chiesti)); scatta('9fatto'); croce(); ok('dopo si torna a Spazio',g.evaluate("()=>$('#velina').hidden&&!$('main').inert"))
    for v in('versioni','spazio','file','stato','diagnosi'):
        apri(v)
        n=0; cieche=0; ys=[S()['y']]
        while not S()['fine'] and n<70: premi('ArrowDown',.05); n+=1; z=S(); ys.append(z['y']); cieche+=bool(z['s'] and not z['vis'])
        time.sleep(.2); s=S(); salti=max([b-a for a,b in zip(ys,ys[1:])] or [0]); ok(f'{v}: con la freccia giù si arriva in fondo ({n} pressioni), senza salti',s['fine'] and salti<700 and s['over']<=0,(s,salti)); scatta(f'4fondo-{v}')
        m=0
        while S()['y']>0 and m<70: premi('ArrowUp',.05); m+=1
        ok(f'{v}: con la freccia su si torna in cima',S()['y']==0,S())
    apri('versioni')
    for _ in range(12):
        if g.evaluate("()=>document.activeElement.tagName")=='SUMMARY': break
        premi('ArrowDown')
    croce(); a=g.evaluate("()=>$$('details[open]').length"); s=S(); z=g.evaluate("()=>{const d=$('details[open]'),n=d.querySelector('h3').textContent;return[$('#vt').textContent.includes(n),$('#cust').dataset.id==d.id.slice(2)||!$('#cust').innerHTML,scrollY,$('#va .bt').dataset.apri==d.id.slice(2)]}"); ok('la croce porta in alto il gioco scelto e la pagina riparte da lì',a==1 and z[0] and z[1] and z[2]==0 and z[3] and (s['vis'] or g.evaluate("()=>document.activeElement.id")=='vt'),(a,z,s)); scatta('5aperta')
    if not s['vis']: premi('ArrowDown'); s=S(); ok('la prima freccia giù mostra il pulsante dei dettagli',s['vis'] and g.evaluate("()=>document.activeElement.matches('#va .bt')"),s)
    croce(); s=S(); ok('«dettagli» porta alla sua voce, già aperta',s['y']>0 and g.evaluate("()=>document.activeElement.parentElement.open"),s)
    g.evaluate("()=>{const x=$('#pver summary');x&&x.click()}"); time.sleep(.3); z=g.evaluate("()=>!$('#pver summary')||[$('#vt').textContent.includes(P[0].p.nome)||$('#vt').innerHTML.includes(P[0].nome),scrollY,!!$('#cust .grande')]"); ok('anche un\'app va in alto, con la sua icona',z is True or z==[True,0,True],z); scatta('5app')
    g.evaluate("()=>{$$('details[open]').slice(1).forEach(d=>d.open=false);$('details[open] summary').focus()}")
    cerchio(); a=g.evaluate("()=>$$('details[open]').length"); s=S(); ok('il cerchio la chiude e resta in Versioni',a==0 and s['v']=='versioni',(a,s))
    cerchio(); s=S(); ok('il cerchio torna a Stato, poi la legenda dice Close',s['v']=='stato' and s['t']=='Close',s)
    i=g.evaluate('history.state'); ok('da Stato il cerchio chiude davvero (niente voci di troppo)',i is None,i)
    premi('F6'); g.evaluate("()=>$('#d3').focus()"); croce(); s=S(); p1=g.evaluate("()=>$('#d3').selectedIndex"); premi('ArrowDown'); p2=g.evaluate("()=>$('#d3').selectedIndex"); y=S()['x']; croce(); ok('un menu si cambia con croce e frecce',s['x']=='Confirm' and p2!=p1 and y=='Confirm' and S()['x']=='Open',(s,p1,p2,y))
    c=lambda:g.evaluate("()=>getComputedStyle($('main')).cursor"); prima=c(); g.mouse.move(700,300); g.mouse.move(600,250); time.sleep(.2); ok('con le frecce il puntatore sparisce, con la levetta torna',prima=='none' and c()!='none' and not S()['s'],(prima,c()))
    premi('ArrowDown'); ok('tornando alle frecce si riaccende la scelta',S()['s'] and c()=='none',S())
    ok('nessun errore',not err,err)
    while g.evaluate("()=>scrollY")>0: premi('ArrowUp',.05)
    e1=g.evaluate("()=>[H.lang,$('#tx').textContent,$('[data-l=en]').ariaPressed]"); ok('parte in inglese anche col browser in italiano',e1==['en','Open','true'],e1)
    g.evaluate("()=>$('[data-l=it]').focus()"); croce(); e2=g.evaluate("()=>[H.lang,$('#tx').textContent,$('[data-l=it]').ariaPressed,localStorage.lingua]"); ok('la bandiera italiana cambia lingua e se la ricorda',e2==['it','Apri','true','it'],e2); b.close()
print(sum(esiti),'su',len(esiti)); sys.exit(not(all(esiti) and len(esiti)>=44))
